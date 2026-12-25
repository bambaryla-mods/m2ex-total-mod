"""Adds the regional name pools (burgher_name_pools.py) to the two game files a name needs, data/text/names.txt (key -> display
form) and data/descr_names.txt (the key, in the `slave` block), and writes _session_tools/burgher_keys.json
{pool: {first: [keys], last: [keys]}} for gen_cw_name_pools.py. Adds only what is missing: a second run changes nothing.
Both game files are not in the repository."""
import json, os, sys, unicodedata
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "_session_tools"))
from burgher_name_pools import POOLS

NAMES = os.path.join(ROOT, "data", "text", "names.txt")
DESCR = os.path.join(ROOT, "data", "descr_names.txt")
KEYS = os.path.join(ROOT, "_session_tools", "burgher_keys.json")


def fold(s):
    s = s.replace("ł", "l").replace("Ł", "L").replace("đ", "d").replace("Đ", "D").replace("'", "")
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def read(path, enc):
    with open(path, encoding=enc, newline="") as f:
        return f.read().split("\r\n")


def write(path, enc, text):
    data = text.encode(enc)     # encoded first: a character that does not fit must not leave an empty file behind
    with open(path, "wb") as f:
        f.write(data)


def names():
    """names.txt as {key: display form}"""
    out = {}
    for l in read(NAMES, "utf-16"):
        if l.startswith("{") and "}" in l:
            k, v = l[1:].split("}", 1)
            out[k] = v
    return out


def slave(lines):
    """the slave block of descr_names.txt: {section: [index of its header, index past its last name, {names}]}"""
    i = next(n for n, l in enumerate(lines) if l.strip() == "faction: slave") + 1
    out, cur = {}, None
    while i < len(lines) and not lines[i].startswith("faction:"):
        s = lines[i].strip()
        if s in ("characters", "surnames", "women"):
            cur = out[s] = [i, i + 1, set()]
        elif s and cur and not s.startswith(";"):
            cur[1] = i + 1
            cur[2].add(s)
        i += 1
    return out


def main():
    keys, add, out = names(), [], {}
    for pool, (fs, ls) in POOLS.items():
        if pool == "polish":
            continue  # the "polish" pool is the modern one (polish_modern_names.py)
        out[pool] = {"first": [], "last": []}
        for kind, lst in (("first", fs), ("last", ls)):
            for n in lst:
                disp, base = n.replace("_", " "), fold(n)
                tries = [base, "BG_" + base] + [f"BG{i}_{base}" for i in range(2, 9)]
                k = next(k for k in tries if keys.get(k, disp) == disp)   # one key, one display form
                if k not in keys:
                    keys[k] = disp
                    add.append("{%s}%s" % (k, disp))
                out[pool][kind].append(k)
    if add:
        lines = read(NAMES, "utf-16")
        lines = lines[:-1] + add + [""] if lines[-1] == "" else lines + add
        write(NAMES, "utf-16", "\r\n".join(lines))
    lines = read(DESCR, "latin-1")
    n = 0
    for kind, sec in (("last", "surnames"), ("first", "characters")):   # the later section first: its indexes stay good
        _h, end, have = slave(lines)[sec]
        new = [k for k in dict.fromkeys(k for p in out.values() for k in p[kind]) if k not in have]
        lines[end:end] = ["\t\t" + k for k in new]
        n += len(new)
    if n:
        write(DESCR, "latin-1", "\r\n".join(lines))
    write(KEYS, "ascii", json.dumps(out, indent=0).replace("\n", "\r\n"))
    print(len(add), "names.txt entries,", n, "descr_names.txt entries added")


if __name__ == "__main__":
    main()
