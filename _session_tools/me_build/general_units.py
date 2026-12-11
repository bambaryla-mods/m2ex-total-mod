"""Plan 1 final-review follow-up (2026-11-24): the 8 new factions had no general unit ('there is no general unit for
faction(lindon)', unit_db.cpp 3974 at every start). Each gets one: its strongest own me_ unit in the category
(cavalry / infantry) of its template faction's general unit - a melee unit of one hit point, no chariot or elephant.
usage: python general_units.py [--dry]        backup: data/_backup_me_review_2026-11-24"""
import os, re, sys, shutil, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import new_factions as nf
from ep_common import edu_stats, score

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
EDU = os.path.join(SD, "export_descr_unit.txt")
BACKUP = os.path.join(SD, "_backup_me_review_2026-11-24")
rd = lambda p: open(p, encoding="latin-1", newline="").read()


def _lst(b, k):
    m = re.search(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b)
    return [x.strip() for x in m.group(1).split(",") if x.strip()] if m else []


def _blocks(text):
    out = {}
    for b in re.split(r"(?=^type\s)", text, flags=re.M):
        m = re.match(r"type\s+(.*?)\s*(;.*)?\r?$", b.split("\n")[0])
        if m:
            out.setdefault(m.group(1), b)
    return out


def template_category(fac):
    """Category of the template faction's general unit(s) (the most common one)."""
    tf = nf.TEMPLATE[fac]
    cats = [_lst(b, "category")[0] for b in _blocks(rd(EDU)).values()
            if tf in _lst(b, "ownership") and "general_unit" in _lst(b, "attributes")]
    return collections.Counter(cats).most_common(1)[0][0] if cats else "cavalry"


def pick(fac, B=None):
    B = B or _blocks(rd(EDU))
    st = edu_stats()
    cat = template_category(fac)
    ok = [t for t, b in B.items() if t.startswith("me_") and _lst(b, "ownership")[:1] == [fac]
          and _lst(b, "category") == [cat] and _lst(b, "stat_health")[:1] == ["1"]
          and len(_lst(b, "stat_pri")) > 2 and _lst(b, "stat_pri")[2] == "no"
          and not re.search(r"chariot|elephant", " ".join(_lst(b, "mount")), re.I)]
    return max(ok, key=lambda t: (score(st[t]) if t in st else 0, t)) if ok else None


def apply(dry):
    edu = rd(EDU)
    B = _blocks(edu)
    for fac in nf.NEW:
        if any(fac in _lst(b, "ownership") and "general_unit" in _lst(b, "attributes") for b in B.values()):
            continue
        t = pick(fac, B)
        if t is None:
            raise SystemExit(f"no general unit candidate for {fac}")
        b = B[t]
        nb = re.sub(r"(?m)^(attributes[ \t]+)([^\r\n;]*)", lambda m: m.group(1) + m.group(2).rstrip() + ", general_unit", b, count=1)
        edu = edu.replace(b, nb, 1)
        print(f"{fac}: {t} ({template_category(fac)})", "(dry)" if dry else "")
    if not dry:
        os.makedirs(BACKUP, exist_ok=True)
        dst = os.path.join(BACKUP, "export_descr_unit.before_general_units.txt")
        if not os.path.exists(dst):
            shutil.copy2(EDU, dst)
        open(EDU, "w", encoding="latin-1", newline="").write(edu)


if __name__ == "__main__":
    apply("--dry" in sys.argv)
