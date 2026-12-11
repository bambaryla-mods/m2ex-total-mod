"""EDU order + Renaissance custom-battle hide (user 2026-11-22: "put commonwealth units at the end of the EDU, make the
renaissance unit non-custom-battle, and put school's units next to each other").

  * Commonwealth units (ownership commonwealth, optionally + slave; shared European units stay where they are) are moved
    to the END of data/export_descr_unit.txt, in this order:
      per school (polonus, britonus, romanus, burgher): tier units from cw_tiers.py in tier order (militia, prof,
      elite) and table order, then that school's other units (artillery etc., found by the school's EDB lines);
      then volunteers, general units, mixed/native companies, other Commonwealth units, then the Renaissance units
      (dictionary ren_*) grouped by nation (their EDB SS63_REN_<NATION> counter).
  * every Renaissance unit gets the `no_custom` attribute (hidden from custom battle).
Blocks are moved verbatim (trailing whitespace normalised to one blank line). Idempotent.
usage: python cw_edu_order.py [--apply]
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cw_tiers import TIERS, VOLUNTEERS, SCHOOLS, TIER_ORDER

SS = os.path.dirname(HERE)
EDU = os.path.join(SS, "data", "export_descr_unit.txt")
EDB = os.path.join(SS, "data", "export_descr_buildings.txt")
APPLY = "--apply" in sys.argv


def field(b, k):
    m = re.search(rf"(?m)^{k}\s+([^\r\n;]*)", b)
    return m.group(1).strip() if m else ""


def main():
    edu = open(EDU, encoding="latin-1", newline="").read()
    edb = open(EDB, encoding="latin-1").read()
    starts = [m.start() for m in re.finditer(r"(?m)^type\s", edu)]
    head = edu[:starts[0]]
    blocks = [edu[s:e] for s, e in zip(starts, starts[1:] + [len(edu)])]
    name = lambda b: re.match(r"type\s+(.+?)[ \t]*\r?$", b, re.M).group(1).strip()
    by = {name(b): b for b in blocks}
    assert len(by) == len(blocks), "duplicate type names"

    def own(b):
        return {x.strip() for x in field(b, "attributes" if False else "ownership").split(",") if x.strip()}
    cw = [n for n in by if "commonwealth" in own(by[n]) and own(by[n]) <= {"commonwealth", "slave"}]
    cwset = set(cw)

    # school of non-tier units from their EDB lines; renaissance nation from SS63_REN_<NATION>
    school_of, nation_of = {}, {}
    for m in re.finditer(r'recruit_pool\s+"([^"]+)"([^\n]*)', edb):
        u, req = m.group(1), m.group(2)
        s = re.search(r"hidden_resource school_(polonus|britonus|romanus|burgher)\b", req)
        if s and u not in TIERS:
            school_of.setdefault(u, s.group(1))
        r = re.search(r"event_counter (SS63_REN_\w+)", req)
        if r:
            nation_of.setdefault(u, r.group(1))

    order = []
    seen = set()

    def take(n):
        if n in cwset and n not in seen:
            order.append(n); seen.add(n)
    for sch in SCHOOLS:
        for tier in TIER_ORDER:
            for n, (s, _r, t) in TIERS.items():
                if s == sch and t == tier:
                    take(n)
        for n in cw:
            if school_of.get(n) == sch:
                take(n)
    for n in VOLUNTEERS:
        take(n)
    ren = [n for n in cw if field(by[n], "dictionary").startswith("ren_")]
    for n in cw:
        if "general_unit" in field(by[n], "attributes"):
            take(n)
    for n in cw:
        if n not in ren and (re.search(r"Mix|Company|Bandolets", n) or n.startswith(("Dunedain", "Elven", "Northmen", "Dwarven"))):
            take(n)
    for n in cw:
        if n not in ren:
            take(n)
    for n in sorted(ren, key=lambda n: (nation_of.get(n, "~"), cw.index(n))):
        take(n)
    assert seen == cwset

    # renaissance: no_custom
    hidden = 0
    for n in ren:
        b = by[n]
        a = re.search(r"(?m)^(attributes\s+)([^\r\n]*)", b)
        if a and "no_custom" not in a.group(2):
            val = a.group(2)
            core, sep, cmt = val.partition(";")
            new = core.rstrip().rstrip(",") + ", no_custom" + ((" " + sep + cmt) if sep else "")
            by[n] = b[:a.start(2)] + new + b[a.end(2):]
            hidden += 1

    nl = "\r\n" if edu.count("\r\n") > edu.count("\n") / 2 else "\n"
    norm = lambda b: b.rstrip() + nl + nl
    rest = [n for n in (name(b) for b in blocks) if n not in cwset]
    out = head + "".join(norm(by[n]) for n in rest) + "".join(norm(by[n]) for n in order)

    # verify: same blocks (modulo trailing whitespace and the no_custom edits), same count
    chk = [out[s:e] for s, e in zip(*(lambda st: (st, st[1:] + [len(out)]))([m.start() for m in re.finditer(r"(?m)^type\s", out)]))]
    assert len(chk) == len(blocks)
    assert {name(b): b.rstrip() for b in chk} == {n: by[n].rstrip() for n in by}
    first_cw = len(rest)
    print(f"{len(blocks)} units; {len(order)} Commonwealth units moved to the end (from index {first_cw}); "
          f"{hidden} Renaissance units got no_custom" + ("" if APPLY else "  (dry run)"))
    for k, n in enumerate(order[:12]):
        print("  ", first_cw + k, n)
    if APPLY:
        open(EDU, "w", encoding="latin-1", newline="").write(out)
        print("applied")


if __name__ == "__main__":
    main()
