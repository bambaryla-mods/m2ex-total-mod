"""Undead units belong only to the undead; the DaC looks become Uruk-only units (user, 2026-11-24: 'undead units should
belong only to undead, the ones you added should be specifically uruk and not touch undead').
The Uruks owned SS6.3's seven 'of the Great Evil' units on vampire-skeleton models; plan 1 (build_models) gave three of
them DaC Uruk looks. Now:
- the 3 re-modelled ones get Uruk-only copies '<type> me' carrying the DaC look (same stats, the Uruks' recruit lines,
  DaC names), and their own original look + cards back;
- all 7 become undead units (ownership undead [+ slave]), recruited where the undead unit of the same role and tier is.
usage: python undead_split.py [--dry]      backup: data/_backup_me_undead_split_2026-11-24"""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
import build_models as bm
import unit_templates as ut

SD = bm.SD
EDU, EDB, TXT = bm.EDU, bm.EDB, bm.TXT
BACKUP = os.path.join(SD, "_backup_me_undead_split_2026-11-24")
UNDEAD = ["Warrior of chaos of Nurgl", "Vampire skeleton mount", "Vampire skeleton archer",
          "Vampire skeleton spears", "Vampire skeleton", "Grail knights"]   # the seventh, "Vampire skeleton khorne warrior", was deleted by rulings6.py (2026-12-08)
REMODELLED = {"Vampire skeleton": "Black Uruks", "Grail knights": "Uruk Shrine Knights"}   # Temple Knights until terminology/step6f_units.py (2026-12-04)
DROPPED = {"Vampire skeleton spears": "Farrhun Mercenaries"}   # its Uruk copy dropped (user 2026-11-25, drop_units.py); the undead original keeps its own look
rd = bm.rd


def _own(b):
    return [x.strip() for x in bm._get(b, "ownership").split(",") if x.strip()]


def _set(b, key, value):
    return re.sub(rf"(?m)^({key}[ \t]+)[^\r\n;]*", lambda m: m.group(1) + value, b, count=1)


def _dic(b):
    return bm._get(b, "dictionary").split(";")[0].strip()


def undead_templates():
    """type -> the undead unit whose recruit lines it takes (same role, then tier; build_new_units._template)."""
    import me_stats as ms, build_new_units as bn
    us = ms.ss_units()
    out = {}
    for t in REMODELLED:                              # the other four never had recruit lines (spawn-only): none now
        u = us.get(t)
        role, tier = (u["role"], u["tier"].get("uruks", "prof")) if u else ("melee", "prof")
        tpl, _ = bn._template("undead", role, tier)
        out[t] = tpl
    return out


def apply(dry):
    edu = rd(EDU)
    B, O = bm.ss_blocks(edu), bm.ss_blocks(bm.baseline_edu())
    tpls = undead_templates()
    print("undead recruit templates:", tpls)
    text_add = []
    for t, name in REMODELLED.items():
        b = B[t]
        if t + " me" not in B:                       # the Uruk copy keeps the DaC look
            dic = _dic(b)
            c = re.sub(r"^type[ \t]+[^\r\n]*", f"type             {t} me", b, count=1)
            c = _set(c, "dictionary", dic + "_me")
            c = _set(c, "ownership", ", ".join(["uruks"] + (["slave"] if "slave" in _own(b) else [])))
            nl = "\r\n" if "\r\n" in b else "\n"
            edu = edu.replace(b, b.rstrip("\r\n") + nl + nl + c.rstrip("\r\n") + nl + nl, 1)
            text_add.append((dic, name))
        nb = b                                        # the original look back (armour_ug lines only)
        for key in ("armour_ug_levels", "armour_ug_models"):
            line = re.search(rf"(?m)^{key}[ \t][^\r\n]*", O[t])
            nb = (re.sub(rf"(?m)^{key}[ \t][^\r\n]*", lambda m: line.group(0), nb, count=1) if line
                  else re.sub(rf"(?m)^{key}[ \t][^\r\n]*\r?\n", "", nb, count=1))
        edu = edu.replace(b, nb, 1)
    B = bm.ss_blocks(edu)
    for t in UNDEAD:
        own = _own(B[t])
        new = ["undead"] + [o for o in own if o not in ("uruks", "undead")]
        edu = edu.replace(B[t], _set(B[t], "ownership", ", ".join(new)), 1)
    # EDB: Uruk copies take the originals' Uruk lines; the seven take their undead template's lines
    out, seen, bld, n = [], set(), None, -1
    for l in rd(EDB).split("\n"):
        m = ut.RP.match(l)
        name = m.group(1) if m else None
        mb = re.match(r"building\s+(\S+)", l)
        if mb:
            bld, n = mb.group(1), -1
        if re.match(r"\s*capability\s*$", l):
            n += 1
        if name in REMODELLED and re.search(r"factions\s*\{[^}]*\buruks\b", l):    # rerun-safe: Uruk lines only
            out.append(ut.copy_line(l, name, name + " me", "uruks"))
            continue
        if name in UNDEAD:
            continue
        out.append(l)
        for t, tpl in tpls.items():
            if name == tpl:
                new = ut.copy_line(l, tpl, t, "undead")
                if ((bld, n), new.strip()) not in seen:
                    seen.add(((bld, n), new.strip()))
                    out.append(new)
    txt = open(TXT, encoding="utf-16", newline="").read()
    have = {m.group(1) for m in re.finditer(r"(?m)^\{([^}]+)\}", txt)}
    add = []
    for dic, name in text_add:
        for suf, val in (("", name), ("_descr", None), ("_descr_short", None)):
            if dic + "_me" + suf in have:
                continue
            if val is None:
                m = re.search(r"(?m)^\{" + re.escape(dic + suf) + r"\}([^\r\n]*)", txt)
                val = m.group(1) if m else ""
            add.append("{" + dic + "_me" + suf + "}" + val)
    print(f"uruk copies {len(text_add)}, undead units {len(UNDEAD)}, undead recruit lines {len(seen)}", "(dry)" if dry else "")
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    for p in (EDU, EDB, TXT):
        dst = os.path.join(BACKUP, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    open(EDU, "w", encoding="latin-1", newline="").write(edu)
    open(EDB, "w", encoding="latin-1", newline="").write("\n".join(out))
    T = ut.load()                                     # me_ units whose template was one of these: now the Uruk copy
    moved = {k: v for k, v in T.items() if v["template"] in REMODELLED and v["faction"] != "undead"}
    for k in moved:
        T[k]["template"] = T[k]["template"] + " me"
    if moved:
        import json
        json.dump(T, open(ut.OUT, "w", encoding="utf-8"), indent=1)
        print("templates moved to the Uruk copies:", sorted(moved))
        ut.fix_edb(T)
    if add:
        open(TXT, "w", encoding="utf-16", newline="").write(txt.rstrip("\r\n") + "\r\n" + "\r\n".join(add) + "\r\n")
    # cards: Uruk copies get the DaC card (now under the original's name in uruks/); the undead get the originals
    for t in UNDEAD:
        dic = _dic(B[t])
        for sub, nm in (("units", f"#{dic}.tga"), ("unit_info", f"{dic}_info.tga")):
            cur = os.path.join(SD, "ui", sub, "uruks", nm)
            orig = os.path.join(bm.BACKUP, os.path.relpath(cur, SD).replace(os.sep, "__"))
            if t in REMODELLED and os.path.exists(cur):
                me = nm.replace(dic, dic + "_me")
                if not os.path.exists(os.path.join(SD, "ui", sub, "uruks", me)):
                    shutil.copy2(cur, os.path.join(SD, "ui", sub, "uruks", me))
            src = orig if os.path.exists(orig) else cur
            if os.path.exists(src):
                os.makedirs(os.path.join(SD, "ui", sub, "undead"), exist_ok=True)
                shutil.copy2(src, os.path.join(SD, "ui", sub, "undead", nm))


if __name__ == "__main__":
    apply("--dry" in sys.argv)
