"""TEMPORARY (2026-11-17): the Commonwealth's custom-battle roster = only the units in KEEP. Every other unit the Commonwealth owns gets `no_custom`; the listed ones
lose it. Other factions' units are untouched (units shared with the Commonwealth, e.g. Europa's, are hidden for them too).
The original attributes lines go to custom_only_state.json; revert puts exactly those lines back.
usage: python custom_only.py <SS6.3 mod dir> apply|revert"""
import sys, os, re, json

# round 6 (2026-11-17, user: "disable all but polonus units for custom battle"): KEEP = the Polonus school's units
# (EDB recruit lines with hidden_resource school_polonus), read at apply time. Round 5 = all but the Renaissance (ren_*).
# round 10 (2026-11-18, user: "reenable the renaissance units in custom battle"): Burgher + Renaissance schools
KEEP_SCHOOL = "renaissance"
HIDE_DICT = "ren_"
_edb = open(os.path.join(sys.argv[1], "data", "export_descr_buildings.txt"), encoding="latin-1").read()
KEEP = sorted({m.group(1) for m in re.finditer(r'recruit_pool\s+"([^"]+)"[^\r\n]*?hidden_resource\s+school_' + KEEP_SCHOOL + r'\b', _edb)})
# round 12 (2026-11-18, user: "only those units that have the new flags"): the Renaissance units whose officers include
# a knight flag bearer (unit_banners.py REN_FLAGS)
_edu0 = open(os.path.join(sys.argv[1], "data", "export_descr_unit.txt"), encoding="latin-1").read()
KEEP = sorted(t for t in KEEP for b in [re.search(r"(?ms)^type\s+%s[ \t]*\r?\n.*?(?=^type\s|\Z)" % re.escape(t), _edu0)]
              if b and re.search(r"(?m)^officer\s+flag_knight", b.group(0)))

SS, mode = sys.argv[1], sys.argv[2]
EDU = os.path.join(SS, "data", "export_descr_unit.txt")
STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "custom_only_state.json")
edu = open(EDU, encoding="latin-1", newline="").read()
parts = re.split(r"(?m)^(?=type\s)", edu)
ATTR = re.compile(r"(?m)^attributes[^\r\n]*")


def tname(b):
    m = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
    return m.group(1) if m else None


if mode == "apply":
    assert not os.path.exists(STATE), "already applied - revert first"
    found = {tname(b) for b in parts}
    missing = [k for k in (KEEP or []) if k not in found]
    assert not missing, missing
    state, hidden, shown = {}, 0, 0
    for k, b in enumerate(parts):
        t = tname(b)
        if not t:
            continue
        own = [x.strip() for x in re.search(r"(?m)^ownership\s+([^\r\n]+)", b).group(1).split(",")]
        if "commonwealth" not in own:
            continue
        line = ATTR.search(b).group(0)
        attrs = [x.strip() for x in line.split(None, 1)[1].split(",")] if len(line.split(None, 1)) > 1 else []
        if KEEP is None:     # everything stays as it was, only HIDE_DICT units are hidden
            if not re.search(r"(?m)^dictionary\s+" + HIDE_DICT, b):
                continue
            new = attrs + ([] if "no_custom" in attrs else ["no_custom"])
        else:
            new = [a for a in attrs if a != "no_custom"] if t in KEEP else attrs + ([] if "no_custom" in attrs else ["no_custom"])
        if new != attrs:
            state[t] = line
            head = re.match(r"attributes\s+", line).group(0)
            parts[k] = ATTR.sub(lambda m: head + ", ".join(new), b, count=1)
            hidden += KEEP is None or t not in KEEP; shown += KEEP is not None and t in KEEP
    json.dump(state, open(STATE, "w", encoding="utf-8"), indent=1)
    print(f"hidden {hidden} Commonwealth units, un-hid {shown} listed ones")
elif mode == "revert":
    state = json.load(open(STATE, encoding="utf-8"))
    n = 0
    for k, b in enumerate(parts):
        t = tname(b)
        if t in state:
            parts[k] = ATTR.sub(lambda m: state[t], b, count=1); n += 1
    os.remove(STATE)
    print("restored", n, "attribute lines")
open(EDU, "w", encoding="latin-1", newline="").write("".join(parts))
