"""Move the gunmen test units to their original factions, scale them by faction ratios, lock them behind the
faction's highest archery building, and give the Commonwealth mixed regiments (same species + same gun).
usage: python faction_gunmen.py <SS6.3/data> [--dry]

Ratios: each faction's average single-faction infantry (men, attack, defence, morale, recruit cost) divided by the
average of the human factions (gondor, rohan, dale, arnor, eriador); then the user's direction is enforced:
elves fewer men (<= 0.7) but deadlier (attack >= 1.4), goblins more men (1.4) but weaker (attack 0.7).
Every stat is recomputed from the TEMPLATE baseline below, so re-running gives the same result.
Backups: data/_backup_faction_gunmen_2026-11-09/ (first run only)."""
import sys, os, re, shutil, statistics as st
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit
from PIL import Image

# baseline stat lines of the two templates (Gondor Arquebusiers as installed before scaling, Greystokes Rifles)
BASE = {
    "ARQ": dict(men=60, pri="7, 0, musket_bullet, 100, 6, missile, missile_gunpowder, piercing, none, musket_shot_set, 0, 1",
                sec="12, 1, no, 0, 0, melee, melee_blade, piercing, sword, 30, 1", armour="9, 11, 0, metal",
                mental="13, normal, trained", cost="1, 400, 300, 90, 75, 1000, 4, 200"),
    "RIFLE": dict(men=80, pri="19, 0, musket_bullet, 150, 10, missile, missile_gunpowder, piercing, none, musket_shot_set, 0, 1",
                  sec="19, 4, no, 0, 0, melee, melee_blade, piercing, spear, 25, 1", armour="11, 11, 0, flesh",
                  mental="21, normal, trained", cost="4, 1800, 200, 100, 50, 450, 5, 450"),
}
SINGLES = {  # dictionary: (faction, base, unit whose officer lines to use - None = first infantry unit of the faction)
    "Gondor_Arquebusiers": ("gondor", "ARQ", "Gondor Infantry"),
    "Arnor_Arquebusiers": ("arnor", "ARQ", "Dismounted Arnor MAA"),
    "Dol_Amroth_Arquebusiers": ("amroth", "ARQ", None),
    "Rohan_Bandolet_Infantry": ("rohan", "ARQ", "Dismounted Eored Lancers"),
    "Dale_Bandolet_Infantry": ("dale", "ARQ", "Swordsmen"),
    "Eriador_Bandolet_Infantry": ("eriador", "ARQ", "Merchant Militia"),
    "Uruk_Arquebusiers": ("uruks", "ARQ", "Mordor Uruks"),
    "Yrch_Riflemen": ("yrch", "RIFLE", "Uruk-Hai Infantry"),
    "Goblin_Bandolet_Infantry": ("goblins", "ARQ", "Goblin Orcs"),
    "Ondonti_Bandolet_Host": ("ondonti", "ARQ", None),          # soldiers block: no officers allowed
    "Erynnor_Riflemen": ("silvan", "RIFLE", "Galadhrim Heavy Spearmen"),
    "Eldar_Riflemen": ("eldar", "RIFLE", "Elf Spear"),
    "Lorien_Bandolet_Infantry": ("galadhrim", "ARQ", "Lorien Spear"),
    "Thorn_Riflemen": ("thorns", "RIFLE", "Thorn Bladesmen"),
    "Angmarim_Arquebusiers": ("dominion", "ARQ", "Angmarim Infantry"),
    "Adunaim_Riflemen": ("adunaim", "RIFLE", "Adunaim Armsmen"),          # added later; not mixed (user)
}
MIXES = {  # dictionary: (type, base, models, member factions for the ratio, member card dictionaries)
    "Elven_Rifle_Company": ("Elven Rifle Company", "RIFLE", ["eldar_rifle", "erynnor_rifle"], ["eldar", "silvan"],
                            ["Eldar_Riflemen", "Erynnor_Riflemen"],
                            "Riflemen of the High Elves and the Woodland Realm serving together in the Commonwealth's pay."),
    "Dunedain_Arquebusier_Company": ("Dunedain Arquebusier Company", "ARQ",
                                     ["gondor_infantry_arquebus", "arnor_infantry_arquebus", "dol_amroth_arquebus"],
                                     ["gondor", "arnor", "amroth"],
                                     ["Gondor_Arquebusiers", "Arnor_Arquebusiers", "Dol_Amroth_Arquebusiers"],
                                     "Arquebusiers of the Dunedain realms - Gondor, Arnor and Dol Amroth - hired by the Commonwealth."),
    "Northmen_Bandolets": ("Northmen Bandolets", "ARQ", ["rohan_bandolet", "dale_bandolet", "eriador_bandolet"],
                         ["rohan", "dale", "eriador"], ["Rohan_Bandolet_Infantry", "Dale_Bandolet_Infantry", "Eriador_Bandolet_Infantry"],
                         "Northmen of Rohan, Dale and Eriador armed with the Polish bandolet, serving the Commonwealth."),
    # no orc mix: the user does not want orcs in Commonwealth service
}
HUMANS = ["gondor", "rohan", "dale", "arnor", "eriador"]
ELVES, GOBLINS = {"eldar", "silvan", "galadhrim"}, {"goblins"}
RECRUIT = "1 0.12 2 0"          # initial, replenish, max, experience - like the top archers in the same building


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def faction_ratios(edu):
    rows = {}
    for b in re.split(r"\n\s*\n", edu):
        if not re.search(r"^category\s+infantry", b, re.M):
            continue
        o = re.search(r"^ownership\s+(.+)$", b, re.M); s = re.search(r"^soldiers?\s+(?:[^,\s]+,\s*)?(\d+)", b, re.M)
        p = re.search(r"^stat_pri\s+(\d+)", b, re.M); a = re.search(r"^stat_pri_armour\s+(\d+),\s*(\d+),\s*(\d+)", b, re.M)
        m = re.search(r"^stat_mental\s+(\d+)", b, re.M); c = re.search(r"^stat_cost\s+\d+,\s*(\d+)", b, re.M)
        ty = re.search(r"^type\s+(.+?)\s*$", b, re.M)
        if not all((o, s, p, a, m, c, ty)) or re.search(r"bodyguard|general|spawn|mercs|bg\b|troll|ballista|catapult|trebuchet|cannon|"
                                                       r"arquebus|bandolet|rifle", ty.group(1), re.I):
            continue
        facs = [f.strip() for f in o.group(1).split(",") if f.strip() != "slave"]
        if len(facs) == 1:
            rows.setdefault(facs[0], []).append((int(s.group(1)), int(p.group(1)), sum(map(int, a.groups())),
                                                 int(m.group(1)), int(c.group(1))))
    avg = {f: [st.mean(x[i] for x in L) for i in range(5)] for f, L in rows.items()}
    H = [st.mean(avg[f][i] for f in HUMANS) for i in range(5)]
    R = {}
    for f, v in avg.items():
        r = dict(zip(("men", "att", "def", "morale", "cost"), (v[i] / H[i] for i in range(5))))
        if f in ELVES:
            r["men"], r["att"] = min(r["men"], 0.7), max(r["att"], 1.4)
        if f in GOBLINS:
            r["men"], r["att"] = 1.4, 0.7
        R[f] = r
    return R


def scaled_lines(base, r):
    B = BASE[base]
    men = max(10, int(round(B["men"] * r["men"] / 2.0)) * 2)
    pri = [x.strip() for x in B["pri"].split(",")]; pri[0] = str(max(1, round(int(pri[0]) * r["att"])))
    sec = [x.strip() for x in B["sec"].split(",")]
    sec[0] = str(max(1, round(int(sec[0]) * r["att"]))); sec[1] = str(round(int(sec[1]) * r["att"]))
    arm = [x.strip() for x in B["armour"].split(",")]
    arm[0] = str(max(1, round(int(arm[0]) * r["def"]))); arm[1] = str(max(1, round(int(arm[1]) * r["def"])))
    men_l = [x.strip() for x in B["mental"].split(",")]; men_l[0] = str(max(1, round(int(men_l[0]) * r["morale"])))
    # prices normalised to strength (user: "just normalise the prices"): one anchor for every unit and gun type -
    # the Gondor Arquebusiers baseline (60 men, gun 7, melee 12, armour 9, defence 11) costs 400 / 300 / 1000.
    # strength = men * (gun attack + melee attack / 2) * (10 + armour + defence)
    cost = [x.strip() for x in B["cost"].split(",")]
    anchor = [x.strip() for x in BASE["ARQ"]["cost"].split(",")]
    power = men * (int(pri[0]) + int(sec[0]) / 2.0) * (10 + int(arm[0]) + int(arm[1]))
    f = power / (60 * (7 + 12 / 2.0) * (10 + 9 + 11))
    for i in (1, 2, 5):
        cost[i] = str(max(10, int(round(int(anchor[i]) * f / 5.0)) * 5))
    return men, {"stat_pri": ", ".join(pri), "stat_sec": ", ".join(sec), "stat_pri_armour": ", ".join(arm),
                 "stat_mental": ", ".join(men_l), "stat_cost": ", ".join(cost)}


def apply_stats(block, men, lines):
    for k, v in lines.items():
        block = re.sub(rf"^({k}\s+).*$", lambda m: m.group(1) + v, block, count=1, flags=re.M)
    block = re.sub(r"^(soldier\s+[^,]+,\s*)\d+", lambda m: m.group(1) + str(men), block, count=1, flags=re.M)
    block = re.sub(r"^(soldiers\s+)\d+", lambda m: m.group(1) + str(men), block, count=1, flags=re.M)
    return block


def main():
    DATA = sys.argv[1]; DRY = "--dry" in sys.argv
    P = lambda *a: os.path.join(DATA, *a)
    BK = P("_backup_faction_gunmen_2026-11-09")
    MODELDB, EDU, EDB, TXT = (P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"),
                              P("export_descr_buildings.txt"), P("text", "export_units.txt"))

    def wr(p, s, enc="latin-1"):
        if not DRY:
            open(p, "w", encoding=enc, newline="").write(s)

    if not DRY:
        os.makedirs(BK, exist_ok=True)
        for f in (MODELDB, EDU, EDB, TXT):
            dst = os.path.join(BK, os.path.basename(f))
            if not os.path.exists(dst):
                shutil.copy2(f, dst)

    edu = rd(EDU); nl = "\r\n" if "\r\n" in edu else "\n"
    R = faction_ratios(edu)
    t = rd(MODELDB); count, (c0, c1), E = parse(t); D = {e['name'].lower(): e for e in E}

    def block_of(dic=None, typ=None):
        pat = rf"^dictionary\s+{re.escape(dic)}\s*$" if dic else rf"^type\s+{re.escape(typ)}\s*$"
        hits = [m for m in re.finditer(r"^type\s+.*?(?=^\s*$)", edu, re.M | re.S) if re.search(pat, m.group(0), re.M)]
        return hits[0] if hits else None

    def officers_for(fac, src_type):
        cands = []
        if src_type:
            m = block_of(typ=src_type); cands.append(m.group(0))
        for m in re.finditer(r"^type\s+.*?(?=^\s*$)", edu, re.M | re.S):
            b = m.group(0)
            if re.search(rf"^ownership\s+{fac}\s*$", b, re.M) and re.search(r"^category\s+infantry", b, re.M):
                cands.append(b)
        for b in cands:
            offs = re.findall(r"^officer\s+(\S+)", b, re.M)
            if offs and all(o.lower() in D and any(f == fac for f, *_ in D[o.lower()]['tex']) for o in offs):
                return offs
        return []

    # ---------- singles: ownership, officers, stats ----------
    model_facs = {}
    report = []
    for dic, (fac, base, src) in SINGLES.items():
        m = block_of(dic=dic); b = m.group(0)
        b = re.sub(r"^ownership\s+.*$", f"ownership        {fac}", b, flags=re.M)
        if not re.search(r"^soldiers\s", b, re.M):              # plain unit: officers valid for the faction
            offs = officers_for(fac, src)
            b = re.sub(r"^officer\s+.*\n", "", b, flags=re.M)
            if offs:
                b = re.sub(r"^(soldier\s+.*\n)", lambda x: x.group(1) + "".join(f"officer          {o}\n" for o in offs),
                           b.replace("\r\n", "\n"), count=1, flags=re.M)
        men, lines = scaled_lines(base, R[fac])
        b = apply_stats(b.replace("\r\n", "\n"), men, lines).replace("\n", nl)
        edu = edu[:m.start()] + b + edu[m.end():]
        models = set(re.findall(r"^soldier\s+([^,\s]+)", b, re.M))
        for line in re.findall(r"^armour_ug_models\s+(.+)$", b, re.M):
            models |= {x.strip() for x in line.split(",")}
        blk = re.search(r"^soldiers\s.*?^\}", b, re.M | re.S)
        if blk:
            models |= set(re.findall(r"^\s{8}(\S+)\s*$", blk.group(0), re.M))
        for x in models:
            model_facs.setdefault(x, set()).add(fac)
        r = R[fac]
        report.append(f"{dic:26s} -> {fac:8s} men {men:3d}  ratios men {r['men']:.2f} att {r['att']:.2f} def {r['def']:.2f} "
                      f"morale {r['morale']:.2f} cost {r['cost']:.2f}  officers: {', '.join(re.findall(r'^officer\s+(\S+)', b, re.M)) or '-'}")

    # ---------- mixes ----------
    blocks = []
    existing_mixes = {d for d in MIXES if block_of(dic=d)}      # re-run: leave mixes that already exist alone
    for dic, (typ, base, models, facs, cards, desc) in MIXES.items():
        if dic in existing_mixes:                              # re-run: only refresh its stats
            m = block_of(dic=dic)
            r = {k: st.mean(R[f][k] for f in facs) for k in ("men", "att", "def", "morale", "cost")}
            men, lines = scaled_lines(base, r)
            edu = edu[:m.start()] + apply_stats(m.group(0).replace("\r\n", "\n"), men, lines).replace("\n", nl) + edu[m.end():]
            continue
        tmpl = block_of(dic=SINGLES[cards[0]] and cards[0]).group(0).replace("\r\n", "\n")
        b = re.sub(r"^type(\s+).*$", lambda x: f"type{x.group(1)}{typ}", tmpl, count=1, flags=re.M)
        b = re.sub(r"^dictionary(\s+).*$", lambda x: f"dictionary{x.group(1)}{dic}", b, count=1, flags=re.M)
        sol = re.search(r"^soldiers?\s+(?:[^,\s]+,\s*)?(\d+,\s*.*?)\s*$", b, re.M)
        rest = sol.group(1)
        if re.search(r"^soldiers\s", b, re.M):
            b = re.sub(r"^soldiers\s.*?^\}\n", "", b, flags=re.M | re.S); ins = sol.start()
        else:
            b = b[:sol.start()] + b[sol.end() + 1:]; ins = sol.start()
        inner = "".join(f"        {x}\n" for x in models)
        b = b[:ins] + f"soldiers         {rest}\n{{\n    skeleton  {models[0]}\n    default\n    {{\n{inner}    }}\n}}\n" + b[ins:]
        b = re.sub(r"^(officer|armour_ug_levels|armour_ug_models)\s+.*\n", "", b, flags=re.M)
        b = re.sub(r"^ownership\s+.*$", "ownership        commonwealth", b, flags=re.M)
        r = {k: st.mean(R[f][k] for f in facs) for k in ("men", "att", "def", "morale", "cost")}
        men, lines = scaled_lines(base, r)
        b = apply_stats(b, men, lines)
        blocks.append(b.rstrip("\n").replace("\n", nl))
        report.append(f"{dic:26s} -> commonwealth MIX of {', '.join(models)}  men {men}")
    if blocks:
        edu = edu.rstrip("\r\n") + nl + nl + nl + (nl + nl).join(blocks) + nl + nl
    wr(EDU, edu)
    print("\n".join(report))

    # ---------- modeldb: textures for the new owners ----------
    changed = 0
    for e in sorted(E, key=lambda e: -e['span'][0]):
        facs = model_facs.get(e['name'])
        if not facs:
            continue
        have = {f for f, *_ in e['tex']}
        add = sorted(facs - have)
        if not add:
            continue
        ref_t = next(x for x in e['tex'] if x[0] == "commonwealth"); ref_a = next(x for x in e['att'] if x[0] == "commonwealth")
        e2 = {k: v for k, v in e.items() if k != 'span'}
        e2['tex'] = e['tex'] + [(f,) + tuple(ref_t[1:]) for f in add]
        e2['att'] = e['att'] + [(f,) + tuple(ref_a[1:]) for f in add]
        s0, s1 = e['span']
        t = t[:s0] + emit(e2).rstrip("\r\n") + t[s1:]
        changed += 1
    c2, _, E2 = parse(t)
    assert c2 == count and len(E2) == len(E)
    print("modeldb: faction textures added to", changed, "entries")
    wr(MODELDB, t)

    # ---------- EDB ----------
    edb = rd(EDB)
    single_types = {re.search(r"^type\s+(.+?)\s*$", block_of(dic=d).group(0), re.M).group(1): d for d in SINGLES}
    lines = edb.split("\n")
    n0 = len(lines)
    lines = [ln for ln in lines if not re.match(r'\s*recruit_pool\s+"(%s)"' % "|".join(map(re.escape, single_types)), ln)]
    print("EDB: removed", n0 - len(lines), "Commonwealth recruit lines")
    mk = re.search(r"^\s*marksmans_range\s+castle\s+requires factions \{([^}]*)\}", "\n".join(lines), re.M)
    marks = {x.strip() for x in mk.group(1).split(",") if x.strip()}

    def insert_into_level(lines, level, new):
        i = next(k for k, ln in enumerate(lines) if re.match(rf"\s*{level}\s+castle\b", ln))
        j = next(k for k in range(i, len(lines)) if re.match(r"\s*capability\s*$", lines[k]))
        k = next(k for k in range(j, len(lines)) if lines[k].strip() == "{")
        indent = re.match(r"(\s*)", lines[k + 1]).group(1) or "\t\t\t\t"
        cr = "\r" if lines[k].endswith("\r") else ""
        return lines[:k + 1] + [f'{indent}recruit_pool "{u}"  {RECRUIT}  requires factions {{ {f}, }}{cr}' for u, f in new] + lines[k + 1:]
    for level in ("marksmans_range", "archery_range"):
        new = [(u, SINGLES[d][0]) for u, d in single_types.items()
               if (SINGLES[d][0] in marks) == (level == "marksmans_range")]
        lines = insert_into_level(lines, level, new)
        print(f"EDB: {level}: +{len(new)} ({', '.join(f for _, f in new)})")
    out, added = [], 0
    for ln in lines:
        out.append(ln)
        m = re.match(r'(\s*recruit_pool\s+)"Handgunners"(.*commonwealth.*)$', ln)
        if m:
            for dic, (typ, *_r) in MIXES.items():
                if dic in existing_mixes:
                    continue
                out.append(f'{m.group(1)}"{typ}"{m.group(2)}'); added += 1
    assert added or existing_mixes == set(MIXES)
    print("EDB: mixes +", added, "Commonwealth recruit lines (next to Handgunners)")
    wr(EDB, "\n".join(out))

    # ---------- text ----------
    txt = rd(TXT, "utf-16"); tl = []
    for dic, (typ, base, models, facs, cards, desc) in MIXES.items():
        if dic in existing_mixes:
            continue
        tl += [f"{{{dic}}}{typ}", f"{{{dic}_descr}}{desc}",
               f"{{{dic}_descr_short}}{'Mixed riflemen' if base == 'RIFLE' else 'Mixed gunmen'} with a sidearm."]
    wr(TXT, txt.rstrip("\n") + "\n" + "\n".join(tl) + "\n", "utf-16")

    # ---------- UI ----------
    for dic, (fac, *_r) in SINGLES.items():
        for sub, name in (("units", f"#{dic}.tga"), ("unit_info", f"{dic}_info.tga")):
            src = P("ui", sub, "commonwealth", name); dst = P("ui", sub, fac, name)
            if os.path.exists(src) and not DRY:
                os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
    for dic, (typ, base, models, facs, cards, desc) in MIXES.items():
        if dic in existing_mixes:
            continue
        ims = [Image.open(P("ui", "units", "commonwealth", f"#{c}.tga")).convert("RGBA") for c in cards]
        card = Image.new("RGBA", (48, 64), (0, 0, 0, 0)); n = len(ims)
        sc = 0.82 if n == 2 else 0.72
        for i, im in reversed(list(enumerate(ims))):        # back ones first, first card in front
            w, h = int(48 * sc), int(64 * sc); sm = im.resize((w, h), Image.LANCZOS)
            x = int(round((48 - w) * (i / (n - 1)))) if n > 1 else 0
            card.alpha_composite(sm, (x, 64 - h - (0 if i == 0 else 2)))
        for d in ("commonwealth", "mercs"):
            if not DRY:
                save_card(card, P("ui", "units", d, f"#{dic}.tga"))
        info = P("ui", "unit_info", "commonwealth", f"{cards[0]}_info.tga")
        if os.path.exists(info) and not DRY:
            shutil.copy2(info, P("ui", "unit_info", "commonwealth", f"{dic}_info.tga"))
    print("DRY RUN" if DRY else "done")


def save_card(im, path):
    import io
    b = io.BytesIO(); im.save(b, "TGA", compression="tga_rle"); d = b.getvalue()
    if d.endswith(b"TRUEVISION-XFILE.\x00"):
        d = d[:-26]
    open(path, "wb").write(d)


if __name__ == "__main__":
    main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
