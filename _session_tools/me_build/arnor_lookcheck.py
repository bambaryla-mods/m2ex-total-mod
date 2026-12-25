"""Arnor look-check decisions (user, 2026-11-24, after ME_Look_1/2). 'Upgrade' = armour-upgrade look on the same unit.
- UPGRADE: a unit's armour levels show these looks (base first; upgrades at armour levels 4, then 5);
- SOLDIER: the DaC Dismounted Arnor Knights take the sword-and-shield skeleton, since both their looks are one-handed
  (their old 2H skeleton would swing a sword-and-shield look like a greatsword);
- DELETE: clones that are the same as ours, whose look became an upgrade, or that duplicate an Eriador unit
  (Arnor Infantry (DaC) = Eriador's Eneidain Swords, Arnorian Heavy Archers (DaC) = Eriador's Sindar Hunters);
- TO_ERIADOR: the DaC militia (Dunedain Wardens look) becomes an Eriador unit, recruited where Breeland Militia is.
usage: python arnor_lookcheck.py [--dry]       backup: data/_backup_me_lookcheck_2026-11-24"""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_templates as ut

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
EDU, EDB = os.path.join(SD, "export_descr_unit.txt"), os.path.join(SD, "export_descr_buildings.txt")
TXT = os.path.join(SD, "text", "export_units.txt")
BACKUP = os.path.join(SD, "_backup_me_lookcheck_2026-11-24")

UPGRADE = {
    "Dismounted Dunedain Knights": ["dunedain_infantry", "me_dunedain_infantry"],       # Dismounted Eneidain Knights
    "Dunedain Knights2": ["dunedain_knights2", "me_arnor_knights"],                    # Knights of Annuminas
    "aum Arnor Dismounted Knights": ["br_dunedain", "aum_arnor_dismounted_knights", "me_arnor_2handed"],  # br_ base look added later
    "aum Arnor Dismounted Knights me": ["me_grey_company", "dunedain_infantry"],        # -> SS Dismounted Eneidain Knights
    # Troll Slayers (DaC Hollow Steel -> Elite Rangers): unit deleted 2026-12-02 (comments_batch2.py)
    "aum Arnor Heavy Archers": ["arnorian_heavy_archers", "me_rk_marksmen_unupg", "aum_arnor_heavy_archers_upg1"],  # Hollow Steel: Ranger Volunteers' model
    "Arnor Pikemen": ["me_tharbad_royal_guard", "arnor_pikemen", "arnor_pikemen_upg2"],  # DaC pikemen -> SS pikemen
    # Arnor Infantry: top = the (strictly Arnorian) look Eriador Protectors showed in ME_Look_3; the unit left Eriador
    # (order turned round by the user's notes of 2026-12-02, comments_batch2.py ORDER)
    "aum Arnor Heavy MAA": ["me_eriador_sword_unupg", "aum_arnor_heavy_maa", "aum_arnor_heavy_maa"],
}
UG_LEVELS = ["0", "4", "5"]                              # base, first upgrade, ultimate (the levels Arnor's 3-look units use)
SOLDIER = {"aum Arnor Dismounted Knights me": "dunedain_infantry"}
DELETE = ["Dismounted Dunedain Knights me", "Dunedain Knights2 me", "Dismounted Arnor MAA me", "Arnor Sergeants me",
          "Arnorian Archers me", "aum Arnor Heavy Archers me", "Troll Slayers me", "Arnorian Heavy Archers me",
          "aum Arnor Heavy MAA me", "me_eriador_protectors", "Arnor Pikemen me"]   # Eriador Protectors: an Arnor look, now Arnor Infantry's
TO_ERIADOR = {"Arnor Militia me": ("Breeland Militia", "Eriador Volunteers")}     # "Eneidain Wardens" until 2026-12-02
rd = lambda p: open(p, encoding="latin-1", newline="").read()


def _blocks(text):
    out = {}
    for b in re.split(r"(?=^type\s)", text, flags=re.M):
        m = re.match(r"type\s+(.*?)\s*(;.*)?\r?$", b.split("\n")[0])
        if m:
            out.setdefault(m.group(1), b)
    return out


def _set(b, key, value):
    return re.sub(rf"(?m)^({key}[ \t]+)[^\r\n]*", lambda m: m.group(1) + value, b, count=1)


def _get(b, key):
    m = re.search(rf"(?m)^{key}[ \t]+([^;\r\n]*)", b)
    return m.group(1).strip() if m else ""


def apply(dry):
    edu = rd(EDU)
    B = _blocks(edu)
    dics = {}
    for t in DELETE:
        if t in B:
            dics[t] = _get(B[t], "dictionary")
            edu = edu.replace(B[t], "", 1)
    for t, looks in UPGRADE.items():
        b = B[t]
        nb = _set(_set(b, "armour_ug_models", ", ".join(looks)), "armour_ug_levels", ", ".join(UG_LEVELS[:len(looks)]))
        if t in SOLDIER:
            nb = _set(nb, "soldier", re.sub(r"^[^,]+", SOLDIER[t], _get(nb, "soldier")))
        edu = edu.replace(b, nb, 1)
    for t in TO_ERIADOR:
        edu = edu.replace(B[t], _set(B[t], "ownership", "eriador"), 1)
    # EDB: deleted and moved units lose their lines; the moved ones get copies of their template's lines
    lines = [l for l in rd(EDB).split("\n")
             if not (ut.RP.match(l) and ut.RP.match(l).group(1) in set(DELETE) | set(TO_ERIADOR))]
    out, seen, bld, n = [], set(), None, -1
    for l in lines:
        out.append(l)
        m = re.match(r"building\s+(\S+)", l)
        if m:
            bld, n = m.group(1), -1
        if re.match(r"\s*capability\s*$", l):
            n += 1
        m = ut.RP.match(l)
        for t, (tpl, _) in TO_ERIADOR.items():
            if m and m.group(1) == tpl:
                new = ut.copy_line(l, tpl, t, "eriador")
                if ((bld, n), t, new.strip()) not in seen:
                    seen.add(((bld, n), t, new.strip()))
                    out.append(new)
    # text: deleted units' entries go, the moved unit gets its Eriador name
    txt = open(TXT, encoding="utf-16", newline="").read()
    for d in dics.values():
        txt = re.sub(r"(?m)^\{" + re.escape(d) + r"(_descr|_descr_short)?\}[^\r\n]*\r?\n", "", txt)
    for t, (_, name) in TO_ERIADOR.items():
        d = _get(B[t], "dictionary")
        txt = re.sub(r"(?m)^(\{" + re.escape(d) + r"\})[^\r\n]*", lambda m: m.group(1) + name, txt, count=1)
    print(f"deleted {len(dics)}, upgrades {len(UPGRADE)}, to eriador {len(TO_ERIADOR)} ({len(seen)} recruit lines)",
          "(dry)" if dry else "")
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    for p in (EDU, EDB, TXT):
        dst = os.path.join(BACKUP, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    open(EDU, "w", encoding="latin-1", newline="").write(edu)
    open(EDB, "w", encoding="latin-1", newline="").write("\n".join(out))
    if os.path.exists(ut.OUT):                           # deleted me_ units must not come back with a --fix-edb
        T = ut.load()
        if set(T) & set(DELETE):
            import json
            json.dump({k: v for k, v in T.items() if k not in DELETE}, open(ut.OUT, "w", encoding="utf-8"), indent=1)
    open(TXT, "w", encoding="utf-16", newline="").write(txt)
    for t in TO_ERIADOR:                                 # cards follow the unit
        d = _get(B[t], "dictionary")
        for sub, name in (("units", f"#{d}.tga"), ("unit_info", f"{d}_info.tga")):
            src = os.path.join(SD, "ui", sub, "arnor", name)
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(SD, "ui", sub, "eriador", name))


if __name__ == "__main__":
    apply("--dry" in sys.argv)
