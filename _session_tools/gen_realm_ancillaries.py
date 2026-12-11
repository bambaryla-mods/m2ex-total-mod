"""Phase D data: realm_rank_1..7, cw_crown_*, region_<id> ancillaries (+ text), and the king_* triggers commented out.
Edits data/export_descr_ancillaries.txt and data/text/export_ancillaries.txt (UTF-16 LE, BOM, CRLF).
Idempotent (marker blocks are replaced; Trigger king_* lines are only prefixed once).
usage: python gen_realm_ancillaries.py [--apply]     (dry run by default)
"""
import os, re, shutil, sys

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDA = os.path.join(MOD, "data", "export_descr_ancillaries.txt")
TXT = os.path.join(MOD, "data", "text", "export_ancillaries.txt")
DATA = os.path.join(MOD, "script", "ss63", "realm_data.nut")
IMG = os.path.join(MOD, "data", "ui", "ancillaries")
BACKUP = os.path.join(MOD, "data", "_backup_realms_2026-11-10")
OLD = ("king_", "dearmad_")  # the per-city ancillary families that the region titles replace
BEGIN, END = ";--- SS63 REALMS BEGIN", ";--- SS63 REALMS END"
TBEGIN, TEND = "¬--- SS63 REALMS BEGIN", "¬--- SS63 REALMS END"
APPLY = "--apply" in sys.argv
SEP = ";------------------------------------------"

RANK_EFFECTS = [
    [("Authority", 1)],
    [("Authority", 1), ("Influence", 1)],
    [("Authority", 2), ("Influence", 1)],
    [("Authority", 2), ("Influence", 1), ("Law", 1)],
    [("Authority", 3), ("Influence", 2), ("Law", 1)],
    [("Authority", 3), ("Influence", 2), ("Law", 2)],
    [("Authority", 4), ("Influence", 3), ("Law", 2)],
]
RANK_NAMES = ["Baronial Seal", "Ducal Coronet", "Grand Ducal Coronet", "Royal Crown", "High Crown",
              "Imperial Regalia", "Regalia of the Eneidain"]
CW_IDS = ["cw_crown_duke", "cw_crown_grandduke", "cw_crown_king", "cw_crown_union", "cw_crown_union2",
          "cw_crown_grand", "cw_crown_intermare"]
CW_NAMES = ["Ducal Hat of Poland", "Grand Ducal Hat", "Crown of the Kingdom of Poland", "Crown of the Union",
            "Crown of the Three Nations", "Crown of the Grand Commonwealth", "Crown of the Intermarium"]
# dominion crowns (docs/features/2026-12-02-realm-dominions-design.md): ranks above the Nadkrol, chosen by
# realm_titles.nut / dominions.nut. Emitted at the END of the block, after the region titles, so adding them shifted
# no held ancillary's saved index (2026-12-03).
DOMINION_CROWNS = [
    ("cw_crown_dominus", "Dominion Seal", "The regalia of the Commonwealth's ruler, sealed with the arms of the lands he holds beyond the Intermarium.",
     [("Authority", 4), ("Influence", 3), ("Law", 2)]),
    ("cw_crown_caesar", "Caesar's Laurel", "The regalia of the Commonwealth's ruler, crowned over a whole continent.",
     [("Authority", 5), ("Influence", 4), ("Law", 3)]),
    ("cw_crown_imperator", "Imperial Diadem", "The regalia of the Commonwealth's ruler, Imperator over many continents.",
     [("Authority", 6), ("Influence", 4), ("Law", 3)]),
    ("cw_crown_augustus", "Augustan Regalia", "The regalia of the Commonwealth's ruler, Augustus of all but one of the continents.",
     [("Authority", 7), ("Influence", 5), ("Law", 4)]),
    ("cw_crown_mundi", "Regalia of the World", "The regalia of the Commonwealth's ruler, Augustus Mundi, lord of every land under the sky.",
     [("Authority", 8), ("Influence", 6), ("Law", 5)]),
]


def dominion_ancs():
    return [(n, disp, desc, "realm_rank", "crown_poland.tga", effs) for n, disp, desc, effs in DOMINION_CROWNS]


ENAME = {"TroopMorale": "Morale", "HitPoints": "Hitpoints", "MovementPoints": "Movement"}


def effects_text(effs):
    out = []
    for n, v in effs:
        sign = "+" if v >= 0 else ""
        if n == "Law":
            out.append(f"{sign}{v} to law (improves public order)")
        elif n == "TaxCollection":
            out.append(f"Tax Collection {sign}{v}%")
        elif n == "Loyalty":
            out.append(f"{sign}{v} to loyalty")
        elif n == "LocalPopularity":
            out.append(f"{sign}{v} to popularity (improves public order)")
        elif n in ("TroopMorale", "Piety", "Trading", "Chivalry", "Command", "Defence", "HitPoints", "MovementPoints"):
            out.append(f"{sign}{v} {ENAME.get(n, n)}")
        else:
            out.append(f"{sign}{v} {n}")
    return ", ".join(out)


def ident(s):
    return re.sub(r"[^A-Za-z0-9_]", "_", s)


def parse_data():
    src = open(DATA, encoding="utf-8").read()
    provs = {}
    for m in re.finditer(r'"([^"]+)"\s*:\s*\{\s*settlement\s*=\s*"([^"]*)"', src):
        provs[m.group(1)] = m.group(2)
    regions = []
    for m in re.finditer(r'\{\s*id\s*=\s*"([^"]+)",\s*name\s*=\s*"([^"]*)",\s*capital\s*=\s*"([^"]+)",\s*provinces\s*=\s*\[([^\]]*)\]', src):
        regions.append((m.group(1), m.group(2), m.group(3), re.findall(r'"([^"]+)"', m.group(4))))
    return provs, regions


_DISP = None


def pretty(settlement):
    """the settlement's display name from the names file (fallback: the key without underscores / digits)"""
    global _DISP
    if _DISP is None:
        t = open(os.path.join(MOD, "data", "text", "imperial_campaign_regions_and_settlement_names.txt"), "rb").read().decode("utf-16")
        _DISP = dict(re.findall(r"(?m)^\{([^}]+)\}([^\r\n]*)", t))
    return _DISP.get(settlement) or re.sub(r"\d+$", "", settlement.replace("_", " "))


def parse_ancillaries(lines):
    """-> (blocks name -> {effects,image,keys}, problems)"""
    blocks, problems, cur = {}, [], None
    for ln in lines:
        s = ln.rstrip("\r\n")
        if s.startswith("Ancillary "):
            name = s.split()[1]
            if name in blocks:
                problems.append("duplicate " + name)
            cur = blocks[name] = {"effects": [], "image": None, "keys": set()}
        elif s.startswith("Trigger "):
            cur = None
        elif cur is not None and s.startswith(" "):
            p = s.split()
            if not p:
                continue
            cur["keys"].add(p[0])
            if p[0] == "Effect":
                cur["effects"].append((p[1], int(p[2])))
            elif p[0] == "Image":
                cur["image"] = p[1]
    req = {"Type", "Transferable", "Image", "Description", "EffectsDescription"}
    for n, b in blocks.items():
        if not req <= b["keys"]:
            problems.append(f"{n} missing {sorted(req - b['keys'])}")
    return blocks, problems


def main():
    provs, regions = parse_data()
    raw = open(EDA, "rb").read().decode("utf-8", errors="surrogateescape")
    if BEGIN in raw:  # drop the previous generated block
        a = raw.index(BEGIN)
        b = raw.index(END)
        b = raw.index("\r\n", b) + 2
        raw = raw[:a] + raw[b:]
    lines = raw.split("\r\n")

    # the per-city definitions are removed from the live file, so their effects/art come from the pristine backup
    braw = open(os.path.join(BACKUP, "export_descr_ancillaries.txt"), "rb").read().decode("utf-8", errors="surrogateescape")
    old_blocks, _ = parse_ancillaries(l + "\n" for l in braw.split("\r\n"))
    ancs = []  # (name, display, desc, type, image, effects)
    for i in range(7):
        ancs.append((f"realm_rank_{i+1}", RANK_NAMES[i],
                     f"The insignia of a ruler of rank {i+1}. It passes to each new ruler of the realm.",
                     "realm_rank", "crown_poland.tga", RANK_EFFECTS[i]))
    for i in range(7):
        ancs.append((CW_IDS[i], CW_NAMES[i],
                     "The regalia of the Commonwealth's ruler.", "realm_rank", "crown_poland.tga", RANK_EFFECTS[i]))
    seen, fallback_img, from_king = set(), 0, 0
    used, taken = set(), set()
    for rid, rname, cap, plist in regions:  # first pass: a region keeps its own capital's art
        k = old_blocks.get("king_" + ident(provs[cap].lower()))
        if k and k["effects"] and k["image"] and os.path.exists(os.path.join(IMG, k["image"])):
            used.add(k["image"])
    spare = sorted(f for f in os.listdir(IMG) if f.startswith(("king_", "tokus_")) and f not in used)
    for rid, rname, cap, plist in regions:
        aid = "region_" + ident(rid)
        assert aid not in seen, aid
        seen.add(aid)
        sett = provs[cap]
        k = old_blocks.get("king_" + ident(sett.lower()))
        if k and k["effects"]:
            effs, img = k["effects"], k["image"]
            from_king += 1
        else:
            effs, img = [("TaxCollection", 5), ("Loyalty", 1)], None
        if img in taken:  # several king_* shared one picture (king_polotsk.tga): only the first region keeps it
            img = None
        if not img or not os.path.exists(os.path.join(IMG, img)):
            d = old_blocks.get("dearmad_" + ident(sett.lower()))  # no king art: try the capital's dearmad art
            img = d["image"] if d and d["image"] in spare else None
            if img:
                spare.remove(img)
        if not img or not os.path.exists(os.path.join(IMG, img)):
            img = spare.pop(0) if spare else "king_polotsk.tga"  # a spare city picture, none shared
            fallback_img += 1
        taken.add(img)
        names = ", ".join(pretty(provs[p]) for p in plist)
        ancs.append((aid, f"Lordship of {rname}",
                     f"Holder of the lands of {rname} ({names}). The title is granted to the general who keeps court in {pretty(sett)} while his faction holds the whole region.",
                     "region_title", img, effs))
    ancs += dominion_ancs()
    for a in ancs:
        assert os.path.exists(os.path.join(IMG, a[4])), a[4]

    eda_blk = [BEGIN, SEP]
    txt_blk = [TBEGIN]
    for name, disp, desc, typ, img, effs in ancs:
        eda_blk += [f"Ancillary {name}", f" Type {typ}", " Transferable 0", f" Image {img}",
                    f" Description {name}_desc", f" EffectsDescription {name}_effects_desc"]
        eda_blk += [f" Effect {n} {v}" for n, v in effs]
        eda_blk.append(SEP)
        txt_blk += [f"{{{name}}}\t{disp}", f"{{{name}_desc}}\t{desc}", f"{{{name}_effects_desc}}\t{effects_text(effs)}"]
    eda_blk.append(END)
    txt_blk.append(TEND)

    marker = ";======== ANC TRIGGERS START HERE"
    mi = next(i for i, l in enumerate(lines) if l.startswith(marker)) - 1  # the ';====' line above it
    lines[mi:mi] = eda_blk

    commented = already = 0
    out, skip = [], False
    for l in lines:
        if l.startswith(("Ancillary ", "Trigger ", ";Trigger ")):
            skip = l.lstrip(";").split()[1].startswith(OLD)
            commented += skip
        elif l.startswith((";====", BEGIN, END)):
            skip = False
        if not skip:
            out.append(l)
    new_eda = "\r\n".join(out)

    traw = open(TXT, "rb").read().decode("utf-16")
    if TBEGIN in traw:
        a = traw.index(TBEGIN)
        b = traw.index(TEND)
        b = traw.index("\r\n", b) + 2
        traw = traw[:a] + traw[b:]
    tl = [l for l in traw.split("\r\n") if not l.startswith(("{king_", "{dearmad_"))]
    while tl and tl[-1] == "":
        tl.pop()
    tl += txt_blk + [""]
    new_txt = "\r\n".join(tl)
    keys = [l.split("\t")[0] for l in tl if l.startswith("{")]
    dup = {k for k in keys if keys.count(k) > 1}

    blocks, problems = parse_ancillaries(l + "\n" for l in new_eda.split("\r\n"))
    for a in ancs:
        for suf in ("", "_desc", "_effects_desc"):
            if "{" + a[0] + suf + "}" not in keys:
                problems.append("missing text " + a[0] + suf)
    active_trig = sum(1 for l in new_eda.split("\r\n") if l.startswith("Trigger king_"))
    print(f"regions: {len(regions)}; region ancillaries: {len(regions)} (effects from king_*: {from_king}, fallback effects: {len(regions)-from_king}, fallback image: {fallback_img})")
    print(f"ancillaries added: {len(ancs)}; total Ancillary definitions: {len(blocks)}")
    print(f"king_* triggers commented now: {commented} (already commented: {already}); active king_ triggers left: {active_trig}")
    print(f"text keys: {len(keys)}; duplicate text keys: {sorted(dup)[:5]}")
    print(f"parse problems: {problems}")
    if len(blocks) > 1000:
        print("OVER 1000 ancillaries - not applying")
        return 1
    if problems or dup:
        print("problems - not applying")
        return 1
    if not APPLY:
        print("dry run")
        return 0
    if not os.path.exists(BACKUP):
        os.makedirs(os.path.join(BACKUP, "text"))
        shutil.copy2(EDA, os.path.join(BACKUP, "export_descr_ancillaries.txt"))
        shutil.copy2(TXT, os.path.join(BACKUP, "text", "export_ancillaries.txt"))
        print("backup written to", BACKUP)
    open(EDA, "wb").write(new_eda.encode("utf-8", errors="surrogateescape"))
    open(TXT, "wb").write(b"\xff\xfe" + new_txt.lstrip("﻿").encode("utf-16-le"))
    print("applied")
    return 0


if __name__ == "__main__":
    sys.exit(main())
