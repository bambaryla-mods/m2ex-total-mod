"""Give factions gunpowder artillery with their own crews, recruited only from the top siege buildings late in the
campaign (siege_works / c_siege_works + event ESC_STANDING, date 315 ~ 1415).
usage: python artillery_factions.py <SS6.3/data> [--dry]

Units are cloned from the Commonwealth artillery (Arnor Cannon/Serpentine/Ribault/Rockets, Empire Mortar): same engine
and stats, new crew, faction officers, faction ownership.
Crews: one modeldb entry per faction, "<fac>_gun_crew", on the template crew skeleton (MTW2_Crew_Basilisk, sword):
  * the faction's own siege crew mesh when it has one,
  * otherwise a faction infantry mesh with its shields hidden (copied to ss63_custom),
  * dwarves: the Warhammer dwarf crew (its own MTW2_Crew_Culverin skeleton - LOTR dwarf meshes must not go on a human
    skeleton), cloth recoloured per faction so each crew is unique.
Backups: data/_backup_artillery_2026-11-09/ (first run only)."""
import sys, os, re, shutil, colorsys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m2mesh import Mesh
from modeldb import parse, emit
import texio

TEMPLATES = {"cannon": ("Arnor Cannon", "Cannon"), "serpentine": ("Arnor Serpentine", "Serpentine"),
             "ribault": ("Arnor Ribault", "Ribault"), "rockets": ("Arnor Rockets", "Rocket Launcher"),
             "mortar": ("Empire Mortar", "Mortar")}
DESC = {"cannon": "A heavy cannon that batters walls and ploughs through massed ranks.",
        "serpentine": "A long, light gun firing small shot with great accuracy over long range.",
        "ribault": "A cart of many small barrels fired together, devastating at close range.",
        "rockets": "A frame of fire-arrows launched together, terrifying and inaccurate.",
        "mortar": "A squat gun lobbing heavy shot in a high arc over walls and obstacles."}
FACTIONS = {  # faction: (name prefix, engines, crew source modeldb entry, crew kind)
    "eldar": ("Eldar", ["serpentine"], "high_elves_ballista_crew", "own"),
    "silvan": ("Woodland", ["serpentine"], "elves_ballista_crew", "own"),
    "galadhrim": ("Lorien", ["serpentine", "rockets"], "lorien_infantry", "infantry"),
    "ondonti": ("Ondonti", ["rockets"], "snaga_band", "infantry"),
    "goblins": ("Goblin", ["rockets"], "Orcs_Ballista_Crew", "own"),
    "uruks": ("Mordor", ["cannon"], "mordor_ballista_crew", "own"),
    "yrch": ("Isengard", ["cannon", "mortar"], "isengard_ballista_crew", "own"),
    "gondor": ("Gondor", ["mortar"], "gondor_ballista_crew", "own"),
    "arnor": ("Arnorian", ["mortar"], "arnor_ballista_crew", "own"),
    "amroth": ("Dol Amroth", ["mortar"], "dol_amroth_ballista_crew1", "own"),
    "norgebor": ("Erebor", ["mortar"], "dwarfs_cannon_crew", "dwarf:none"),
    "alpenluin": ("Ered Luin", ["mortar"], "dwarfs_cannon_crew", "dwarf:0.36"),     # blue cloth -> green
    "laconum": ("Khazad-dum", ["mortar"], "dwarfs_cannon_crew", "dwarf:0.0"),       # blue cloth -> red
    "rohan": ("Rohirrim", ["ribault"], "rohan_ballista_crew", "own"),
    "dale": ("Dale", ["ribault"], "dale_cannon_crew", "own"),
    "eriador": ("Eriador", ["ribault"], "eriador_ballista_crew", "own"),
    "adunaim": ("Adunaim", ["cannon"], "dc_corsairs", "infantry"),
    "dominion": ("Angmar", ["cannon"], "angmar_infantry", "infantry"),
    "thorns": ("Thorn", ["rockets", "serpentine"], "dorwin_maa217", "infantry"),
}
EVENT = "ESC_STANDING"
RECRUIT = "1 0.1 1 0"
CREW_MOUNT_FROM = "arnor_cannon_crew_ost"
CUSTOM_REL = "unit_models/_Units/ss63_custom"


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def recolor_blue(img, hue):
    """move saturated blue cloth (hue 0.52-0.75) to another hue, keeping saturation and brightness"""
    a = np.asarray(img.convert("RGBA")).astype(np.float32) / 255.0
    hsv = np.asarray(img.convert("RGB").convert("HSV")).astype(np.float32) / 255.0
    m = (hsv[..., 0] > 0.52) & (hsv[..., 0] < 0.75) & (hsv[..., 1] > 0.15) & (hsv[..., 2] > 0.08)
    hsv[..., 0] = np.where(m, hue, hsv[..., 0])
    hsv[..., 1] = np.where(m, np.minimum(1, hsv[..., 1] * 1.1), hsv[..., 1])
    rgb = np.asarray(Image.fromarray((hsv * 255).astype(np.uint8), "HSV").convert("RGB")).astype(np.float32) / 255.0
    a[..., :3] = rgb
    return Image.fromarray((a * 255).astype(np.uint8), "RGBA"), int(m.sum())


def main():
    DATA = sys.argv[1]; DRY = "--dry" in sys.argv
    P = lambda *a: os.path.join(DATA, *a)
    BK = P("_backup_artillery_2026-11-09")
    MODELDB, EDU, EDB, TXT = (P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"),
                              P("export_descr_buildings.txt"), P("text", "export_units.txt"))
    CUSTOM = P(*CUSTOM_REL.split("/"))

    def wr(p, s, enc="latin-1"):
        if not DRY:
            open(p, "w", encoding=enc, newline="").write(s)

    if not DRY:
        os.makedirs(BK, exist_ok=True)
        for f in (MODELDB, EDU, EDB, TXT):
            dst = os.path.join(BK, os.path.basename(f))
            if not os.path.exists(dst):
                shutil.copy2(f, dst)

    t = rd(MODELDB); count, (c0, c1), E = parse(t); D = {e['name'].lower(): e for e in E}
    edu = rd(EDU); nl = "\r\n" if "\r\n" in edu else "\n"

    def block(typ):
        m = re.search(rf"^type\s+{re.escape(typ)}\s*$.*?(?=^\s*$)", edu, re.M | re.S)
        return m.group(0) if m else None

    OFFICER_FROM = {"yrch": "Uruk-Hai Infantry"}     # prefer the Uruk-hai captains over the Dunlendings

    def officers_for(fac):
        pref = [block(OFFICER_FROM[fac])] if fac in OFFICER_FROM else []
        for b in pref + [m.group(0) for m in re.finditer(r"^type\s+.*?(?=^\s*$)", edu, re.M | re.S)]:
            if re.search(rf"^ownership\s+{fac}\s*$", b, re.M) and re.search(r"^category\s+(infantry|siege)", b, re.M):
                offs = re.findall(r"^officer\s+(\S+)", b, re.M)
                if offs and all(o.lower() in D and any(f == fac for f, *_ in D[o.lower()]['tex']) for o in offs):
                    return offs
        return []

    # ---------- crews ----------
    mount_t = D[CREW_MOUNT_FROM.lower()]['mounts'][0]
    new_entries, report = [], []
    for fac, (prefix, engines, src, kind) in FACTIONS.items():
        name = f"{fac}_gun_crew"
        assert name not in D, f"{name} already in modeldb"
        se = D[src.lower()]
        texd = {f: x for f, *x in se['tex']}; attd = {f: x for f, *x in se['att']}
        tex = texd.get(fac) or next(iter(texd.values())); att = attd.get(fac) or next(iter(attd.values()))
        lods = list(se['lods']); mount = {k: (list(v) if isinstance(v, list) else v) for k, v in mount_t.items()}
        note = src
        if kind == "infantry":                     # hide shields, keep the sidearm
            m = Mesh(P(*se['lods'][0][0].split("/")))
            hidden = 0
            for g in m.groups:
                if g.cat.lower().startswith("shield"):
                    v0 = g.tris[0][0]; g.cat = "no" + g.cat; g.tris = [(v0, v0, v0)]; hidden += 1
            out = f"{CUSTOM_REL}/{name}_lod0.mesh"
            if not DRY:
                m.save(P(*out.split("/")))
            lods = [(out, 6400)]
            note += f" (infantry mesh, {hidden} shield groups hidden)"
        elif kind.startswith("dwarf"):
            mount = {k: (list(v) if isinstance(v, list) else v) for k, v in se['mounts'][0].items()}  # Crew_Culverin
            hue = kind.split(":")[1]
            if hue != "none":
                img, hdr = texio.load(P(*tex[0].split("/")))
                img2, n = recolor_blue(img, float(hue))
                out = f"{CUSTOM_REL}/{name}_diff.texture"
                if not DRY:
                    texio.save(P(*out.split("/")), img2, hdr)
                tex = (out,) + tuple(tex[1:])
                note += f" (dwarf crew, {n} cloth texels recoloured to hue {hue})"
            else:
                note += " (dwarf crew, original blue)"
        facs = (fac, "merc", "slave")
        new_entries.append({'name': name, 'flag': se['flag'], 'lods': lods,
                            'tex': [(f,) + tuple(tex) for f in facs], 'att': [(f,) + tuple(att) for f in facs],
                            'mounts': [mount], 'torch': se['torch']})
        report.append(f"crew {name:20s} <- {note}")
    body = t[:c0] + str(count + len(new_entries)) + t[c1:]
    if not body.endswith("\r\n"):
        body += " \r\n"
    body += "".join(emit(e) for e in new_entries)
    c2, _, E2 = parse(body)
    assert c2 == count + len(new_entries) and len(E2) + 1 == c2
    wr(MODELDB, body)
    for e in new_entries:                          # officers_for checks textures: include the new crews
        D[e['name'].lower()] = e

    # ---------- EDU ----------
    units = []
    blocks = []
    for fac, (prefix, engines, src, kind) in FACTIONS.items():
        offs = officers_for(fac)
        for eng in engines:
            tmpl_type, label = TEMPLATES[eng]
            typ = f"{prefix} {label}"; dic = typ.replace(" ", "_").replace("-", "_")
            assert not block(typ), f"{typ} exists"
            b = block(tmpl_type).replace("\r\n", "\n")
            b = re.sub(r"^type(\s+).*$", lambda x: f"type{x.group(1)}{typ}", b, count=1, flags=re.M)
            b = re.sub(r"^dictionary(\s+).*$", lambda x: f"dictionary{x.group(1)}{dic}", b, count=1, flags=re.M)
            b = re.sub(r"^(soldier\s+)[^,\s]+", lambda x: x.group(1) + f"{fac}_gun_crew", b, count=1, flags=re.M)
            b = re.sub(r"^(armour_ug_models\s+).*$", lambda x: x.group(1) + f"{fac}_gun_crew", b, flags=re.M)
            b = re.sub(r"^officer\s+.*\n", "", b, flags=re.M)
            b = re.sub(r"^(soldier\s+.*\n)", lambda x: x.group(1) + "".join(f"officer          {o}\n" for o in offs),
                       b, count=1, flags=re.M)
            b = re.sub(r"^ownership\s+.*$", f"ownership        {fac}", b, flags=re.M)
            blocks.append(b.rstrip("\n").replace("\n", nl))
            units.append((fac, eng, typ, dic, tmpl_type))
            report.append(f"unit {typ:24s} {fac:9s} engine {eng:10s} officers: {', '.join(offs) or '-'}")
    edu = edu.rstrip("\r\n") + nl + nl + nl + (nl + nl).join(blocks) + nl + nl
    wr(EDU, edu)

    # ---------- EDB: top siege levels, late event ----------
    lines = rd(EDB).split("\n")
    for level, kind in (("siege_works", "city"), ("c_siege_works", "castle")):
        i = next(k for k, ln in enumerate(lines) if re.match(rf"\s*{level}\s+{kind}\b", ln))
        j = next(k for k in range(i, len(lines)) if re.match(r"\s*capability\s*$", lines[k]))
        k = next(k for k in range(j, len(lines)) if lines[k].strip() == "{")
        indent = re.match(r"(\s*)", lines[k + 1]).group(1) or "\t\t\t\t"
        cr = "\r" if lines[k].endswith("\r") else ""
        new = [f'{indent}recruit_pool "{typ}"  {RECRUIT}  requires factions {{ {fac}, }} and event_counter {EVENT} 1{cr}'
               for fac, eng, typ, dic, tt in units]
        lines = lines[:k + 1] + new + lines[k + 1:]
        report.append(f"EDB {level}: +{len(new)}")
    wr(EDB, "\n".join(lines))

    # ---------- text ----------
    txt = rd(TXT, "utf-16"); tl = []
    for fac, eng, typ, dic, tt in units:
        tl += [f"{{{dic}}}{typ}", f"{{{dic}_descr}}{DESC[eng]} Crewed by {FACTIONS[fac][0]} gunners.",
               f"{{{dic}_descr_short}}{TEMPLATES[eng][1]}"]
    wr(TXT, txt.rstrip("\n") + "\n" + "\n".join(tl) + "\n", "utf-16")

    # ---------- UI: template cards ----------
    for fac, eng, typ, dic, tt in units:
        tdic = re.search(r"^dictionary\s+(\S+)", block(tt), re.M).group(1)
        for sub, pat, dst, dirs in (("units", f"#{tdic}.tga", f"#{dic}.tga", (fac, "mercs")),
                                    ("unit_info", f"{tdic}_info.tga", f"{dic}_info.tga", (fac,))):
            src = next((c for c in [P("ui", sub, "commonwealth", pat), P("ui", sub, "mercs", pat), P("ui", sub, "merc", pat)]
                        if os.path.exists(c)), None)
            if not src:
                report.append(f"ui: no source {sub}/{pat}"); continue
            for d in dirs:
                if not DRY:
                    os.makedirs(P("ui", sub, d), exist_ok=True); shutil.copy2(src, P("ui", sub, d, dst))
    print("\n".join(report))
    print("modeldb:", count, "->", c2, "| units:", len(units), "| DRY RUN" if DRY else "| done")


if __name__ == "__main__":
    main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
