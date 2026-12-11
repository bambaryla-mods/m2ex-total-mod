"""Late Game Line recruit lines: twins of the Keep's plain Commonwealth line ("Merc Cuirassiers", one per Keep level =
every Commonwealth castle Keep, where all protectorate units are recruited) with
  requires factions { commonwealth, } and hidden_resource prot_<nation> and event_counter ESC_DOMINION 1
and the pool of the tier (user: 4 / +1 per 2 turns / 4; caucasus 2 / 0.25 / 2).
CASTLE_KEEP RERUN WIPES THESE: re-run this after castle_keep.py (with beast_terrain + tw_build/batch2_recruit).
Idempotent (state.json 'recruit' = the exact lines added). usage: python -m late_line.recruit [--apply | --remove]"""
import re, sys
from late_line.spec import *
from late_line.common import *

LINE = re.compile(r'^(\s*recruit_pool\s+)"([^"]+)"(\s+)(\S+\s+\S+\s+\S+\s+\S+)(\s+requires\s+.*?)(\r?)$')
TEMPLATE = "Merc Cuirassiers"


def plan(lines):
    bld, cur = [], None
    for l in lines:
        b = re.match(r"\s*building\s+(\S+)", l)
        cur = b.group(1) if b else cur
        bld.append(cur)
    U = units()
    extra, added = {}, []
    for i, l in enumerate(lines):
        m = LINE.match(l)
        if not (m and bld[i] == "castle_keep" and m.group(2) == TEMPLATE
                and re.fullmatch(r"\s+requires\s+factions \{ commonwealth, \}\s*", m.group(5))):
            continue
        for u in U:
            req = f" requires factions {{ commonwealth, }} and hidden_resource prot_{u['nation']} and event_counter ESC_DOMINION 1"
            new = f'{m.group(1)}"{u["type"]}"{m.group(3)}{POOL[u["tier"]]}{req}{m.group(6)}'
            extra.setdefault(i, []).append(new)
            added.append(new)
    out = []
    for i, l in enumerate(lines):
        out.append(l)
        out += extra.get(i, [])
    return out, added, len(extra)


def main():
    st = state()
    text = rd(EDB)
    drop = set(st.get("recruit", []))
    lines = [l for l in text.split("\n") if l not in drop]
    if "--remove" in sys.argv:
        wr(EDB, "\n".join(lines))
        st.pop("recruit", None); save_state(st)
        print("removed", len(drop))
        return
    out, added, levels = plan(lines)
    res = re.search(r"(?m)^hidden_resources[^\r\n]*", text).group(0).split()
    missing = sorted({f"prot_{n[0]}" for n in NATIONS} - set(res))
    assert not missing, missing
    assert levels == 5, levels
    print(f"{len(added)} lines on {levels} Keep levels")
    if "--apply" not in sys.argv:
        print(added[0].strip()); print(added[-1].strip())
        return
    wr(EDB, "\n".join(out))
    st["recruit"] = added
    save_state(st)
    print("applied")


if __name__ == "__main__":
    main()
