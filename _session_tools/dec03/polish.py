"""Task 2: swap the Polish regional units' looks with the Polonus militia (Pospolite Ruszenie), user note
"Swap polish (regional) units with polonu.txt" (2026-12-03). Rulings 8-9 of the plan.
usage: python -m dec03.polish [--apply]"""
import sys, json
from dec03.common import *
from modeldb import parse, emit

PS = lambda k: f"pospolite_swords{k}"
PH = lambda k: f"pospolite_halberds{k}"
PB_ = lambda k: f"pospolite_bows{k}"
PM = lambda k: f"pospolite_mounted_sw{k}"
PIKE = lambda k: f"{P}pos_swords{k}_pike"          # pike conversions of the old Pospolite swordsmen (polearm_swap)

# EDU type -> models by level (padded with the last one to the unit's armour_ug_levels count)
UNITS = {
    # New Pospolite (Polonus militia)
    "Polish Swordsmen of Empire": ["prot_pol_spearmn_poland", "prot_pol_spearm2_poland", "prot_polish_hevyspear_poland"],
    "Polish Swordsmen of Empire mounted": ["prot_polish_nobles_poland", "prot_polish_retainer2_poland",
                                           "prot_polish_guard_poland"],
    "Polish Handgunners": [P + "vibranz", P + "zholner_m", P + "gorodovoi"],
    # New Polish regional units (old Pospolite looks); "3rd->1st" = level 0 the 3rd model, level 1 the 1st
    "Polish Light Spears": [PH(2), PH(0)],
    "Polish Light Horse": [PM(0), PM(1)],
    "Polish Medium Swords": [PS(1), PS(2)],
    "Polish Pikes": [PIKE(1), PIKE(2)],
    "Polish Medium Horse": [PM(1), PM(2)],
    "Polish Light Halberds": [PS(1), PS(2)],          # "Medium Two-Handers" (ruling 8)
    "Polish Heavy Crossbows": [PB_(1), PB_(2)],
    "Polish Heavy Swords": [PS(2), PS(3)],
    "Polish Heavy Spears": [PH(1), PH(3)],             # "Heavy Halberds" (ruling 8)
    "Polish Heavy Horse": [PM(2), PM(3)],
    "Polish Heavy Lancers": [PM(3)],                   # "4th of swords and 4th of halberds": mounted swords look only
}
CONVERT = {PIKE(1): PS(1), PIKE(2): PS(2)}


def owners(block):
    return [x.strip() for x in (get_line(block, "ownership") or "").split(",") if x.strip()]


def convert(dry):
    import polearm_swap
    E = {e["name"]: e for e in parse(rd(MODDB))[2]}
    stage, custom = os.path.join(BK, "stage"), os.path.join(SD, "unit_models", "_Units", "ss63_custom")
    conv = []
    for out, src in CONVERT.items():
        if out in E:
            continue
        if dry:
            conv.append(out); continue
        os.makedirs(stage, exist_ok=True)
        man = polearm_swap.convert(src, "pike", out, stage, faction="commonwealth")
        for f in os.listdir(stage):
            if f.startswith(out):
                shutil.copy2(os.path.join(stage, f), os.path.join(custom, f))
        conv.append({"name": out, "flag": E[src]["flag"], "lods": [(man["mesh"], 1000000)],
                     "tex": [(f, man["body"][0], man["body"][1], "") for f in FACS],
                     "att": [(f, man["att"][0], man["att"][1], 0) for f in FACS], "mounts": [man["mount"]],
                     "torch": E[src]["torch"]})
    if conv and not dry:
        import medm_import as mi
        print("pike conversions ->", mi.install(conv, {}, BK, False))
    return conv


def add_rows(need, dry):
    """Give every model the texture rows of the factions owning a unit that now uses it (copy of its first row)."""
    t = rd(MODDB)
    count, _, E = parse(t)
    E = {e["name"].lower(): e for e in E}
    changed = []
    for model, facs in need.items():
        e = E[model.lower()]
        have = {r[0] for r in e["tex"]}
        miss = [f for f in facs if f not in have]
        if not miss:
            continue
        e["tex"] = e["tex"] + [(f,) + tuple(e["tex"][0][1:]) for f in miss]
        if e["att"]:
            e["att"] = e["att"] + [(f,) + tuple(e["att"][0][1:]) for f in miss]
        changed.append((model, miss))
    if changed and not dry:
        for model, _ in sorted(changed, key=lambda c: -E[c[0].lower()]["span"][0]):
            e = E[model.lower()]
            s0, s1 = e["span"]
            txt = emit(e)
            if not t[s0:s1].endswith("\r\n") and txt.endswith(" \r\n"):
                txt = txt[:-3]
            t = t[:s0] + txt + t[s1:]
        c2, _, E2 = parse(t)
        assert c2 == count and len(E2) + 1 == c2
        wr(MODDB, t)
    return changed


def edu(dry, units=UNITS):
    t = rd(EDU)
    need = {}
    for name, models in units.items():
        s, e = edu_block(t, name)
        b = t[s:e]
        n = len([x for x in get_line(b, "armour_ug_levels").split(",") if x.strip()])
        ms = (models + [models[-1]] * n)[:n]
        soldier = get_line(b, "soldier").split(",")
        b = set_line(b, "soldier", ", ".join([ms[0]] + [x.strip() for x in soldier[1:]]))
        b = set_line(b, "armour_ug_models", ", ".join(ms))
        t = t[:s] + b + t[e:]
        for m in ms:
            need.setdefault(m, set()).update(owners(b))
    if not dry:
        wr(EDU, t)
    return need


if __name__ == "__main__":
    dry = "--apply" not in sys.argv
    print("conversions:", [c if isinstance(c, str) else c["name"] for c in convert(dry)])
    if dry:
        print("(dry: EDU/rows not checked until the conversions exist)")
    else:
        need = edu(False)
        print("rows added:", add_rows(need, False))


# Task 2b: Polish Bandolet Infantry (EDU Piechota) - draby, then the two arquebusiers with draby's head (dec03.heads)
PIECHOTA = {"Piechota": [P + "draby_arquebus", P + "arquebusiers_fr1550_hs", P + "arquebusiers_ar1550_hs"]}


# Task 5 fix (engine, 2026-12-03 launch: "Missing skeleton for secondary weapon in skeleton-model
# 'pospolite_mounted_sw<k>'"): the old Pospolite riders carry a sword only. These four regional horse units become
# sword cavalry like their looks: one weapon = the better melee attack of the two, the lance's charge, a sword.
SWORD_HORSE = ["Polish Light Horse", "Polish Medium Horse", "Polish Heavy Horse", "Polish Heavy Lancers"]


def sword_horse(dry):
    t = rd(EDU)
    for u in SWORD_HORSE:
        s, e = edu_block(t, u)
        b = t[s:e]
        pri = [x.strip() for x in get_line(b, "stat_pri").split(",")]
        sec = [x.strip() for x in get_line(b, "stat_sec").split(",")]
        if sec[5] == "no":
            continue
        pri[0] = str(max(int(pri[0]), int(sec[0])))
        pri[6], pri[7], pri[8] = "melee_blade", "slashing", "sword"
        b = set_line(b, "stat_pri", ", ".join(pri))
        b = set_line(b, "stat_sec", "0, 0, no, 0, 0, no, melee_simple, blunt, none, 0, 1")
        b = set_line(b, "stat_sec_attr", "no")
        t = t[:s] + b + t[e:]
        print(u, "->", ", ".join(pri))
    if not dry:
        wr(EDU, t)
