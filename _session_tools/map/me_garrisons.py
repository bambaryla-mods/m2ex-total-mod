"""ME plan 4 review fix (2026-11-24 night): starting garrisons for Middle-earth, and a built-up Variag capital.
1) Every Middle-earth settlement held at turn 0 by the rebels, the undead or the beastmen gets 3 garrison units
   (start_garrison_overrides.json; start_garrisons.nut creates them on turn 0): for the rebels, the 3 weakest
   infantry types the land's own people field (PEOPLE: realm -> the faction whose roster is that land's) that the
   rebels may also field; for the undead / beastmen their own 3 weakest infantry types. Before this they got one unit
   of the nearest old-world rebel army (Elven Archers, Dwarven Militia Mix...).
   The tool's own keys are listed under "_me_garrisons", so a re-run replaces them and --revert removes only them.
2) The Variags' capital Codo becomes a large town and their six realm capitals towns (settlement_presets).
usage: python me_garrisons.py [--dry] [--revert]   then python ../gen_start_garrisons.py
backup: data/_backup_me_plan3_2026-11-24/review4/"""
import os, re, sys, json, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "me_build"))
MOD = os.path.abspath(os.path.join(TOOLS, ".."))
SD = os.path.join(MOD, "data")
OVR = os.path.join(TOOLS, "start_garrison_overrides.json")
REALMS = os.path.join(MOD, "script", "ss63", "realm_data.nut")
EDU = os.path.join(SD, "export_descr_unit.txt")
BACKUP = os.path.join(SD, "_backup_me_plan3_2026-11-24", "review4")
MANIFEST = "_me_garrisons"
N = 3
PEOPLE = {   # Middle-earth realm -> the faction whose people live there (Claude's call, 2026-11-24)
    "Lindon": "lindon", "Ered Luin": "norgebor", "The Shire": "eriador", "Arthedain": "arnor", "Cardolan": "arnor",
    "Rhudaur": "rhudaur", "Angmar": "rhudaur", "Enedwaith": "dunland", "Dunland": "dunland", "Andrast": "dunland",
    "Eregion": "noldor", "Imladris": "eldar", "Gundabad": "ondonti", "Khazad-dum": "goblins", "Lothlorien": "galadhrim",
    "Isengard": "yrch", "Westfold": "rohan", "Kingsland": "rohan", "Eastfold": "rohan", "Anorien": "gondor",
    "Lebennin": "gondor", "Ithilien": "gondor", "Dol Amroth": "amroth", "Lamedon & Anfalas": "gondor",
    "Harondor": "harad", "Umbar": "adunaim", "Near Harad": "harad", "Far Harad": "harad", "Khand": "variags",
    "Mordor": "uruks", "Brown Lands": "variags", "Rhovanion": "dale", "Northern Mirkwood": "silvan",
    "Southern Mirkwood": "silvan", "Anduin Vale": "anduin", "Dale & Erebor": "dale", "Grey Mountains": "norgebor",
    "Iron Hills": "duergar", "Dorwinion": "thorns", "Rhun": "rhun", "Far Rhun": "rhun", "The Abyss": "harad",
}
OCCUPIERS = ("undead", "forest")
VARIAG_TOWNS = {"Codo": "large_town", "Oeiras": "town", "Remanso": "town", "Aracuai": "town", "Belo_Horizonte": "town",
                "Governador_Valadares": "town", "Ouro_Preto": "town"}


def rd(p):
    return open(p, "rb").read().decode("latin-1")


def units():
    """[(type, owners, score)] of the infantry that may garrison (no generals; DaC flags its militia mercenary_unit, so those stay)."""
    out = []
    for b in re.split(r"\r?\n(?=type\s)", rd(EDU)):
        if not b.startswith("type"):
            continue
        ty = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0]).group(1)
        g = lambda k: (re.search(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b) or [0, ""])[1].strip()
        if g("category") != "infantry" or "general_unit" in g("attributes") or ty.endswith("Spawn"):
            continue
        men = (g("soldier").split(",") + ["0"])[1].strip()
        if not men.isdigit() or int(men) < 24:           # trolls and other big monsters are no town watch
            continue
        try:
            pri = [int(x) for x in g("stat_pri").split(",")[:2]]
            arm = [int(x) for x in g("stat_pri_armour").split(",")[:2]]
            mor = int(g("stat_mental").split(",")[0])
        except ValueError:
            continue
        own = {x.strip() for x in g("ownership").split(",") if x.strip()}
        out.append((ty, own, sum(pri) + sum(arm) + mor))
    return out


def weakest(us, *factions):
    c = sorted((s, t) for t, own, s in us if all(f in own for f in factions))
    return [t for _, t in c[:N]]


def holders():
    import place_factions as pf
    out = {}
    for f, s in pf.sections(pf.rd(pf.STRAT)).items():
        for m in re.finditer(r"(?m)^[ \t]+region\s+(\S+)_Province", s):
            out[m.group(1)] = f
    return out


def realm_provinces():
    t = open(REALMS, encoding="utf-8").read()
    return {m.group(1): re.findall(r'"([^"]+)_Province"', m.group(2)) for m in
            re.finditer(r'name = "([^"]*)", capital = "[^"]*", provinces = \[([^\]]*)\]', t)}


def plan():
    us, hold, rp = units(), holders(), realm_provinces()
    out, short = {}, []
    for realm, people in PEOPLE.items():
        for sett in rp[realm]:
            h = hold.get(sett)
            if h == "slave":
                pick = weakest(us, "slave", people)
            elif h in OCCUPIERS:
                pick = weakest(us, h)
            else:
                continue
            if len(pick) < N:
                short.append((realm, sett, h, pick))
                continue
            out[sett] = pick
    return out, short


def apply_garrisons(dry, revert=False):
    o = json.load(open(OVR, encoding="utf-8"))
    for k in o.pop(MANIFEST, []):
        o.pop(k, None)
    new, short = ({}, []) if revert else plan()
    clash = [k for k in new if k in o]
    for k in clash:
        new.pop(k)
    o.update(new)
    if new:
        o[MANIFEST] = sorted(new)
    print(f"garrisons: {len(new)} settlements, kept hand-set: {clash}, short: {short}", "(dry)" if dry else "")
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    bk = os.path.join(BACKUP, "start_garrison_overrides.json.before_me_garrisons")
    if not os.path.exists(bk):
        shutil.copy2(OVR, bk)
    json.dump(o, open(OVR, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def apply_variags(dry):
    import settlement_presets as sp
    plan_json = {f"{s}_Province": {"level": lvl, "pop": sp.POP[lvl]} for s, lvl in VARIAG_TOWNS.items()}
    path = os.path.join(BACKUP, "variag_towns.json")
    os.makedirs(BACKUP, exist_ok=True)
    json.dump(plan_json, open(path, "w"), indent=1)
    if not dry:
        bk = os.path.join(BACKUP, "descr_strat.txt.before_variag_towns")
        if not os.path.exists(bk):
            shutil.copy2(sp.STRAT, bk)
    import subprocess
    subprocess.run([sys.executable, os.path.join(TOOLS, "settlement_presets.py"), path] + ([] if dry else ["--apply"]),
                   check=True, cwd=TOOLS)


if __name__ == "__main__":
    dry = "--dry" in sys.argv
    apply_garrisons(dry, "--revert" in sys.argv)
    if "--revert" not in sys.argv:
        apply_variags(dry)
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
