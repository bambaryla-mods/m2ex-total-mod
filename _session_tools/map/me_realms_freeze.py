"""ME plan 4, Task 5: the freeze input for gen_realms.py --freeze (2026-11-24).
Writes _session_tools/map/me_stage/realms_freeze.nut: every current realm (realm_data.nut) without its removed
provinces (empty ones dropped) + the 41 approved Middle-earth realms (me_mock/me_realms.py REALMS; Erebor, which the draft
missed, joins 'Dale & Erebor'; '(Gondor)'-style suffixes dropped from the names). gen_realms then clusters only the
provinces in no realm (the Brazil strip, Bengal-Tibet, the Variags' steppe, the Hell tip).
usage: python me_realms_freeze.py   then   python ../gen_realms.py --freeze me_stage/realms_freeze.nut [--apply]"""
import os, re, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "me_stage", "realms_freeze.nut")
REALM_DATA = os.path.join(MOD, "script", "ss63", "realm_data.nut")
EXTRA = {"Dale & Erebor": ["Erebor"]}


def me_realms():
    sys.path.insert(0, os.path.join(HERE, "me_mock"))
    import me_realms as mr
    out = []
    for name, provs in mr.REALMS:
        nm = re.sub(r"\s*\([^)]*\)\s*$", "", name)
        ps = [p + "_Province" for p in provs.split()] + [p + "_Province" for p in EXTRA.get(name, [])]
        out.append((nm, ps))
    return out


def regions():
    t = open(os.path.join(MOD, "data", "world", "maps", "base", "descr_regions.txt"), encoding="latin-1").read()
    return set(re.findall(r"(?m)^(\S+_Province)\s*$", t))


def build():
    have = regions()
    src = open(REALM_DATA, encoding="utf-8").read()
    old = re.findall(r'\{ id = "([^"]*)", name = "([^"]*)", capital = "([^"]*)", provinces = \[([^\]]*)\] \}', src)
    rows, warn = [], []
    for rid, nm, cap, provs in old:
        ps = [p for p in re.findall(r'"([^"]+)"', provs) if p in have]
        if ps:
            rows.append((ps[0].replace("_Province", ""), nm, cap if cap in ps else ps[0], ps))
    for nm, ps in me_realms():
        miss = [p for p in ps if p not in have]
        if miss:
            warn.append(f"{nm}: not on the map {miss}")
        ps = [p for p in ps if p in have]
        rows.append((ps[0].replace("_Province", ""), nm, ps[0], ps))
    names = [r[1] for r in rows]
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        raise SystemExit(f"realm names used twice: {dup}")
    q = lambda s: '"' + s.replace('"', '\\"') + '"'
    lines = [f"    {{ id = {q(i)}, name = {q(n)}, capital = {q(c)}, provinces = [{', '.join(q(p) for p in ps)}] }}"
             for i, n, c, ps in rows]
    open(OUT, "w", encoding="utf-8").write("// freeze input for gen_realms.py (me_realms_freeze.py)\n" + "\n".join(lines) + "\n")
    print(f"{len(rows)} realms ({len(old)} before), warnings: {warn}")


if __name__ == "__main__":
    build()
