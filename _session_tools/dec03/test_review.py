"""Final-review findings of the 2026-12-03 unit batch (#3 #5 #6 #8), pinned.
usage: python -m dec03.test_review   (exit 1 on any failure)"""
import sys
from dec03.common import *
from dec03.polish import UNITS as PU, PIECHOTA
from dec03.burgher import UNITS as BU
from modeldb import parse
from m2mesh import Mesh

SHIELD_CATS = ("shield", "schild")


def has_shield(E, model):
    m = Mesh(os.path.join(SD, *E[model.lower()]["lods"][0][0].split("/")))
    return any(g.cat.lower().startswith(SHIELD_CATS) and len(g.tris) > 1 for g in m.groups)


def shield_grey(e):
    """share of the shield vertices' texels (by the UV rule) that are low-saturation grey: metal, not skin/wood"""
    import numpy as np, guns_mesh, texio
    m = guns_mesh.Mesh(os.path.join(SD, *e["lods"][0][0].split("/")))
    uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    idx = sorted({i for g in m.groups if g.cat.lower().startswith("shield") and len(g.tris) > 1 for t in g.tris for i in t})
    sheets = [np.asarray(texio.load(os.path.join(SD, *r.split("/")))[0].convert("RGB")).astype(int)
              for r in (e["tex"][0][1], e["att"][0][1])]
    grey = 0
    for i in idx:
        half = 1 if uv[i, 0] >= 0.5 else 0
        a = sheets[half]
        H, W = a.shape[:2]
        x = min(W - 1, max(0, int((2 * uv[i, 0] - half) * W))); y = min(H - 1, max(0, int(uv[i, 1] * H)))
        r, g, b = a[y, x]
        grey += (max(r, g, b) - min(r, g, b)) < 30 and max(r, g, b) > 50
    return grey / max(1, len(idx))


def fails():
    E = {e["name"].lower(): e for e in parse(rd(MODDB))[2]}
    t = rd(EDU)
    out = []

    def blk(u):
        s, e = edu_block(t, u)
        return t[s:e]

    def field(b, key, i):
        return [x.strip() for x in get_line(b, key).split(",")][i]

    # #5 shield value follows the soldier model (every batch unit, melee and missile)
    for u in list(PU) + list(PIECHOTA) + list(BU):
        b = blk(u)
        if get_line(b, "engine"):
            continue
        sold = get_line(b, "soldier").split(",")[0].strip()
        val = int(field(b, "stat_pri_armour", 2))
        if has_shield(E, sold) != (val > 0):
            out.append(f"#5 {u}: model {sold} shield {has_shield(E, sold)} but shield value {val}")
    for u in ("Reiksguard", "Swordsmen of Empire mounted Hv"):     # model swapped to shieldless riders
        b = blk(u)
        sold = get_line(b, "soldier").split(",")[0].strip()
        if not has_shield(E, sold) and int(field(b, "stat_pri_armour", 2)):
            out.append(f"#5 {u}: shieldless {sold} with a shield value")

    # #3 Heavy Spears on a halberd rig: no pike phalanx
    b = blk("Polish Heavy Spears")
    if re.search(r"\b(pike|start_phalanxing)\b", get_line(b, "attributes")) or "long_pike" in get_line(b, "stat_pri_attr"):
        out.append("#3 Polish Heavy Spears: pike attributes on a halberd model")

    # #6 weapon type matches the rig
    b = blk("Polish Swordsmen of Empire")
    if field(b, "stat_pri", 8) != "spear" or "shield_wall" in get_line(b, "formation"):
        out.append("#6 Polish Swordsmen of Empire: spear model (no shield) needs spear stats, no shield_wall")
    b = blk("Polish Medium Swords")
    if field(b, "stat_pri", 8) != "sword":
        out.append("#6 Polish Medium Swords: sword model, weapon type " + field(b, "stat_pri", 8))
    b = blk("Polish Swordsmen of Empire mounted")
    sold = get_line(b, "soldier").split(",")[0].strip()
    rows = [m for m in E[sold.lower()]["mounts"] if m["type"].lower() == "horse"]
    if not rows or rows[0]["pskel"] != "MTW2_HR_Sword":
        out.append(f"#6 Polish Swordsmen of Empire mounted: sword unit on {rows[0]['pskel'] if rows else None}")

    # #8 one short text per key
    u = open(UNITS_TXT, encoding="utf-16").read()
    n = len(re.findall(r"\{Reiksguard_descr_short\}", u))
    if n != 1:
        out.append(f"#8 {{Reiksguard_descr_short}} appears {n} times")

    # user round 3 (battle check 2026-12-03)
    if re.search(r"\bd3_\w+_blk\b", t):
        out.append("U black militia models still used")
    if re.search(r"\bd3_pistolers1550\b", t):
        out.append("U crews still on the pistolers")
    for unit in ("Swordsmen of Empire Hv", "Ostland spearman", "Burgher City Handguns"):
        offs = re.findall(r"(?m)^officer\s+(\S+)", blk(unit))
        if not offs or not all(re.match(r"bearer_(kar|mas)_", o) for o in offs):
            out.append(f"U {unit}: bearers not on the unit's own body: {offs}")
    for unit, want in (("Reiksguard", "MTW2_HR_Arquebus"), ("dismounted Reiksguard", "MTW2_Fast_Musket")):
        sold = get_line(blk(unit), "soldier").split(",")[0].strip()
        if E[sold.lower()]["mounts"][0]["pskel"] != want or "pistol" in field(blk(unit), "stat_pri", 2) and unit[0] == "d":
            out.append(f"U {unit}: {sold} rig {E[sold.lower()]['mounts'][0]['pskel']}, want {want}")
    sold = get_line(blk("Polish Light Halberds"), "soldier").split(",")[0].strip()
    if E[sold.lower()]["mounts"][0]["pskel"] != "MTW2_2HSwordsman":
        out.append(f"U Light Two-Handers on {sold} (no two-hander)")
    # user 2026-12-03: "i want it as i wrote it" - the note's model pairs are armour upgrades (first = base)
    sw = lambda k: f"pospolite_mounted_sw{k}"
    for unit, pair in (("Polish Light Horse", [sw(0), sw(1)]), ("Polish Medium Horse", [sw(1), sw(2)]),
                       ("Polish Heavy Horse", [sw(2), sw(3)])):
        ms = [x.strip() for x in get_line(blk(unit), "armour_ug_models").split(",")]
        if list(dict.fromkeys(ms)) != pair or get_line(blk(unit), "soldier").split(",")[0].strip() != pair[0]:
            out.append(f"U {unit}: upgrades {ms}, note says {pair}")
    # user 2026-12-03: "Town Watch --> nma_dragoons_new --> rundashir1550 with same musket" is an upgrade chain
    ms = [x.strip() for x in get_line(blk("Burgher Town Watch"), "armour_ug_models").split(",")]
    if list(dict.fromkeys(ms)) != [P + "nma_dragoons_new", P + "townwatch"]:
        out.append(f"U Town Watch upgrades {ms}, note says nma_dragoons_new -> townwatch")
    b = blk("Polish Heavy Crossbows")         # user: crossbows instead of bows
    for m in {x.strip() for x in get_line(b, "armour_ug_models").split(",")}:
        if "crossbow" not in E[m.lower()]["mounts"][0]["pskel"].lower():
            out.append(f"U Polish Heavy Crossbows on {m} ({E[m.lower()]['mounts'][0]['pskel']})")
    # user 2026-12-03: Hold Guard "face on the shield" - its metal bucklers must sample grey metal texels
    for m in {x.strip() for x in get_line(blk("Swordsmen of Empire"), "armour_ug_models").split(",")}:
        grey = shield_grey(E[m.lower()])
        if grey < 0.3:            # wrong sheets scored 0.14-0.15, own buckler art 0.39-0.62
            out.append(f"U Hold Guard {m}: only {grey:.0%} of its shield texels are grey metal")
    # user 2026-12-03 "polish guys have unlocalised text": name, _descr, _descr_short for every Polish unit
    keys = set(re.findall(r"\{([^}]+)\}", u))
    for name, s, e in edu_blocks(t):
        if re.search(r"polish|piechota", name, re.I):
            d = get_line(t[s:e], "dictionary").split(";")[0].strip()
            miss = [k for k in (d, d + "_descr", d + "_descr_short") if k not in keys]
            if miss:
                out.append(f"U {name}: no text for {miss}")
    if not re.search(r"\{Prot_Polish_Light_Spears\}Polish Light Halberds", u):
        out.append("U Polish Light Spears not renamed")
    # user 2026-12-03 "historical battle uses no upgrade and all upgrades": descr_battle "armour N" = N upgrade steps
    # (index into armour_ug_models), not the EDU level value; every distinct look must be shown at its own index
    # user 2026-12-03 "drop all historical battles and one only with fixed units": the custom folder holds just
    # DEC_Fixed_01, its units are the round-4 fixes, each on a faction that owns it
    from dec03.battles import FIXED
    cdir = os.path.join(SD, "world", "maps", "battle", "custom")
    if sorted(os.listdir(cdir)) != ["DEC_Fixed_01"]:
        out.append(f"U5 custom battles {sorted(os.listdir(cdir))}, want only DEC_Fixed_01")
    else:
        db = open(os.path.join(cdir, "DEC_Fixed_01", "descr_battle.txt"), encoding="latin-1").read()
        got = []
        for part in re.split(r"(?m)^(?=faction\t)", db)[1:]:
            fac = part.split("\t", 1)[1].split()[0]
            for unit, a in re.findall(r"(?m)^unit\t\t(.+?)\t+soldiers \d+ exp \d+ armour (\d+)", part):
                got.append((fac, unit, int(a)))
                if fac not in [x.strip() for x in get_line(blk(unit), "ownership").split(",")]:
                    out.append(f"U5 DEC_Fixed_01 {unit} on {fac}, not an owner")
                ms = [x.strip() for x in get_line(blk(unit), "armour_ug_models").split(",") if x.strip()]
                a = int(a)
                if a >= len(ms) or ms.index(ms[a]) != a:
                    out.append(f"U DEC_Fixed_01 {unit} armour {a}: not the first upgrade step of a look in {ms}")
        want = [(f, u, a) for f, us in FIXED for u, a in us]
        if got != want:
            out.append(f"U5 DEC_Fixed_01 units {got} != {want}")
        if not re.search(r"(?m)^alliance\tcommonwealth, attacking", db) or \
                not re.search(r"(?m)^alliance\tdominion, slave, defending", db):
            out.append("U5 DEC_Fixed_01 alliances wrong")
    # user round 4: upgraded Army Pikes / Army Guns show a face on the helmet - shevoleger1550 must use its own
    # (OiM france) attachment sheet, and the pike graft's sheet must be built from it
    for m in (P + "shevoleger1550", P + "shevoleger1550_foot"):
        if not E[m]["att"][0][1].endswith("/shevoleger_att_1550.texture"):
            out.append(f"U4 {m} attachment {E[m]['att'][0][1].split('/')[-1]}, want shevoleger_att_1550")
    import numpy as np, texio
    own = texio.load(os.path.join(SD, *(DEST + "/Mercenary/textures/shevoleger_att_1550.texture").split("/")))[0] \
        if os.path.exists(os.path.join(SD, *(DEST + "/Mercenary/textures/shevoleger_att_1550.texture").split("/"))) else None
    g = texio.load(os.path.join(SD, *E[P + "armypike_shevoleger1550"]["att"][0][1].split("/")))[0].convert("RGB")
    same = 0 if own is None else (np.abs(np.asarray(g, int) - np.asarray(own.convert("RGB").resize(g.size), int))
                                  .max(2) < 24).mean()
    if same < 0.7:
        out.append(f"U4 armypike_shevoleger1550 sheet only {same:.0%} like shevoleger_att_1550")
    # user round 4: Army Horse bannermen on the unit's own body (like the foot Army units in round 3)
    for unit, tag in (("Swordsmen of Empire mounted", "drg"), ("Swordsmen of Empire mounted Hv", "lan")):
        offs = re.findall(r"(?m)^officer\s+(\S+)", blk(unit))
        if not offs or not all(o.startswith(f"bearer_{tag}_") for o in offs):
            out.append(f"U4 {unit}: bearers {offs}, want bearer_{tag}_*")
    # user round 4: "romanus officer guy is underground" - foot units' batch officers must be foot-first models
    for name, s, e in edu_blocks(t):
        b = t[s:e]
        if get_line(b, "mount") or get_line(b, "engine") or get_line(b, "ship"):
            continue
        for o in re.findall(r"(?m)^officer\s+(\S+)", b):
            if o.lower().startswith((P, "bearer_")) and E[o.lower()]["mounts"][0]["type"].lower() != "none":
                out.append(f"U4 {name}: foot unit with horse-first officer {o}")
                break
    # user 2026-12-03 "yes fix": carn_dum_maces (Angmar officer + Northguard soldier) had one row typed Horse on the
    # foot mace rig -> foot units rode underground; every foot unit's models must be foot-first now.
    # me_angmar_shadowmaces (horse-only rider me_rhudaur_light) fixed too (user "yes fix shadowmaces too");
    # me_troll_avengers (elephant-type troll rig) is deliberate.
    for name, s, e in edu_blocks(t):
        b = t[s:e]
        if name == "me_troll_avengers" or not get_line(b, "soldier") \
                or get_line(b, "mount") or get_line(b, "engine") or get_line(b, "ship"):
            continue
        ms = [get_line(b, "soldier").split(",")[0].strip()] + re.findall(r"(?m)^officer\s+(\S+)", b) + \
            [x.strip() for x in (get_line(b, "armour_ug_models") or "").split(",") if x.strip()]
        bad = sorted({m for m in ms if m.lower() in E and E[m.lower()]["mounts"][0]["type"].lower() != "none"})
        if bad:
            out.append(f"U5 {name}: foot unit on horse-first models {bad}")
    if not re.search(r"\{Prot_Polish_Heavy_Spears\}Polish Heavy Halberds", u):
        out.append("U4 Polish Heavy Spears not renamed (halberd models)")
    return out


if __name__ == "__main__":
    f = fails()
    print("\n".join(f) or "test_review: OK")
    sys.exit(1 if f else 0)
