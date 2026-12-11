"""The 11 units plan 1 left on their own look (build_models.mismatches: their own skeleton could not animate the DaC
look) become their DaC counterparts outright (user 2026-11-25: 'use DaC approach. change it so they work based on DaC
and that's it, rename or sth'): DaC's soldier (skeleton) model, looks, weapons and name, with our stat rules for DaC
imports (me_stats.stats_for). The unit keeps its own EDU type (recruit lines, saves, scripts), its owners, its
officers that fit the new mount, its general_unit attribute, and its dictionary (the name text is rewritten).
Cards: DaC's card and info picture over the unit's own in every folder that holds one.
usage: python dac_takeover.py [--dry] [--revert]      backup + manifest: data/_backup_me_takeover_2026-11-25/"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
import build_new_units as bnu
import dac_import as di
import medm_import as mi
import me_stats as ms
import engine_rules as er
import thorn_officers
from ep_common import slug

SD = bnu.SD
EDU, TXT = bnu.EDU, bnu.TXT
BACKUP = os.path.join(SD, "_backup_me_takeover_2026-11-25")
MANIFEST = os.path.join(HERE, "dac_takeover.json")
TAKEOVER = {  # SS6.3 type -> its DaC counterpart (roster_plan 'replace' pairs refused by build_models.mismatches)
    "Abrazanim Nardutarik": "Abrazanim Nardutarik", "Axethrowers": "Anfalas Herdsmen",
    "Azrazair Warriors": "Azrazair Warriors", "Easterling Clansmen": "Fire-Guard", "Elf Sword": "Eregion Warriors",
    "Half Men": "Troll-men Champions", "Mordor Orcs": "Orc Raiders", "Moria Halberd": "Black Pit Halberd",
    "Rhunnic Crossbowmen": "Loke-Rim Swordsmen", "Uruk-Hai Bodyguards": "Nazg Hai", "Uruk-Hai Crossbow": "Armoured Berserkers",
}


def rd(p):
    return open(p, encoding="latin-1", newline="").read()


def blocks(edu):
    out = {}
    for b in re.split(r"(?=^type\s)", edu, flags=re.M):
        m = re.match(r"type\s+(.*?)\s*(;.*)?\r?$", b.split("\n")[0])
        if m:
            out.setdefault(m.group(1), b)
    return out


def dac_roles():
    import me_roster_tables as mt
    from me_roster_proposal import role
    edu_t, txt_t = di._originals()
    return {u["type"]: role(u) for u in mt.units(os.path.join(SD, "..", "..", di.DAC_MOD), texts=(edu_t, txt_t))}


def plan():
    edu = rd(EDU)
    B = blocks(edu)
    roles = dac_roles()
    texts = {m.group(1).lower(): m.group(2) for m in re.finditer(r"(?m)^\{([^}]+)\}([^\r\n]*)", di._originals()[1])}
    facs_all = __import__("mount_import").factions_all()
    out = {"units": [], "entries": [], "files": {}, "warnings": []}
    seen = set()
    for ss, dac in TAKEOVER.items():
        b = B[ss]
        d = di.dac_unit(dac)
        own = [x.strip() for x in bnu._get(b, "ownership").split(",") if x.strip()]
        fac = next(f for f in own if f != "slave")
        stats = ms.stats_for(fac, roles[dac], d["stats"], bnu._dac_peers().get(d["slot"], [d["stats"]]), d["men"] or None)
        officers = [l.split(None, 1)[1].strip() for l in b.splitlines() if l.startswith("officer")]
        officers = thorn_officers.fix_officers(er.officers_fitting(officers, bnu._get(d["block"], "mount")))
        dic = bnu._get(b, "dictionary")
        nb = bnu.unit_block(dac, ss, dic, fac, stats, officers, b)
        nb = bnu._sub(nb, "ownership", lambda v: ", ".join(own))           # every owner it had
        if "general_unit" in bnu._get(b, "attributes") and "general_unit" not in bnu._get(nb, "attributes"):
            nb = bnu._sub(nb, "attributes", lambda v: v.rstrip() + ", general_unit")
        for model in [bnu._lst(d["block"], "soldier")[0]] + d["look_models"]:
            name = "me_" + slug(model)
            if name not in seen:
                seen.add(name)
                out["entries"].append(di.model_entry(model, d["slot"], name, facs_all, out["files"], out["warnings"]))
        uc, ic = mi.card_paths(di.DAC_MOD, d["dictionary"], d["slot"])
        cards = {}
        for sub, pat, src in (("units", "#%s.tga", uc), ("unit_info", "%s_info.tga", ic)):
            if not src:
                continue
            root = os.path.join(SD, "ui", sub)
            for folder in os.listdir(root):
                p = os.path.join(root, folder)
                if not os.path.isdir(p):
                    continue
                hit = next((f for f in os.listdir(p) if f.lower() == (pat % dic).lower()), None)
                if hit:
                    cards[os.path.join(p, hit)] = src
        out["units"].append({"type": ss, "dac": dac, "dictionary": dic, "old": b, "new": nb.replace("\n", "\r\n" if "\r\n" in b else "\n"),
                             "name": d["name"], "cards": cards,
                             "text": [(dic, d["name"]),
                                      (dic + "_descr", bnu._renamed(texts.get(d["dictionary"].lower() + "_descr", ""), fac)),
                                      (dic + "_descr_short", bnu._renamed(texts.get(d["dictionary"].lower() + "_descr_short", ""), fac))]})
    return out


def _set_text(t, key, value):
    m = re.search(r"(?m)^\{" + re.escape(key) + r"\}[^\r\n]*", t, re.I)
    old = m.group(0)[len(key) + 2:] if m else None
    if m:
        t = t[:m.start()] + "{" + m.group(0)[1:len(key) + 1] + "}" + value + t[m.end():]
    else:
        t = t.rstrip("\r\n") + "\r\n{" + key + "}" + value + "\r\n"
    return t, old


def apply(dry):
    if os.path.exists(MANIFEST):
        raise SystemExit("already applied; --revert first")
    X = plan()
    from modeldb import parse
    have = {e["name"].lower() for e in parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]}
    entries = [e for e in X["entries"] if e["name"].lower() not in have]
    bad = di.dds_problems(X["files"])
    for u in X["units"]:
        print(f"{u['type']:22} -> {u['dac']:22} as '{u['name']}', cards {len(u['cards'])}")
    print(f"new models {len(entries)}, files {len(X['files'])}, bad textures {len(bad)}, warnings {X['warnings'][:3]}",
          "(dry)" if dry else "")
    if bad:
        raise SystemExit("bad texture files:\n  " + "\n  ".join(bad[:20]))
    if dry:
        return X
    os.makedirs(BACKUP, exist_ok=True)
    for p in (EDU, TXT, os.path.join(SD, "unit_models", "battle_models.modeldb")):
        bk = os.path.join(BACKUP, os.path.basename(p))
        if not os.path.exists(bk):
            shutil.copy2(p, bk)
    if entries:
        mi.install(entries, X["files"], BACKUP, False)
    edu = rd(EDU)
    for u in X["units"]:
        assert u["old"] in edu, u["type"]
        edu = edu.replace(u["old"], u["new"], 1)
    open(EDU, "w", encoding="latin-1", newline="").write(edu)
    t = open(TXT, encoding="utf-16", newline="").read()
    olds = {}
    for u in X["units"]:
        for k, v in u["text"]:
            if v:
                t, old = _set_text(t, k, v)
                olds[k] = old
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    card_bk = {}
    for u in X["units"]:
        for dst, src in u["cards"].items():
            rel = os.path.relpath(dst, SD)
            bk = os.path.join(BACKUP, "cards", rel)
            os.makedirs(os.path.dirname(bk), exist_ok=True)
            if not os.path.exists(bk):
                shutil.copy2(dst, bk)
            shutil.copy2(src, dst)
            card_bk[rel] = bk
    json.dump({"units": [{k: u[k] for k in ("type", "old", "new")} for u in X["units"]], "text_old": olds,
               "cards": card_bk, "entries": [e["name"] for e in entries]}, open(MANIFEST, "w", encoding="utf-8"), indent=1)
    print("applied; run faction_textures.py and the other plan-1 rule checks")


def revert():
    M = json.load(open(MANIFEST, encoding="utf-8"))
    edu = rd(EDU)
    for u in M["units"]:
        edu = edu.replace(u["new"], u["old"], 1)
    open(EDU, "w", encoding="latin-1", newline="").write(edu)
    t = open(TXT, encoding="utf-16", newline="").read()
    for k, old in M["text_old"].items():
        if old is None:
            t = re.sub(r"(?m)^\{" + re.escape(k) + r"\}[^\r\n]*\r?\n", "", t)
        else:
            t, _ = _set_text(t, k, old)
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    for rel, bk in M["cards"].items():
        shutil.copy2(bk, os.path.join(SD, rel))
    os.remove(MANIFEST)
    print("reverted (imported models stay: unused entries are harmless)")


if __name__ == "__main__":
    revert() if "--revert" in sys.argv else apply("--dry" in sys.argv)
