"""ME plan 1, Task 0.2 (TEMP probe): does M2EX load 40 factions, ~1,850 unit types and ~116 hidden resources?
usage: python limits_probe.py apply|revert [--dry]
apply: max_factions -> 40, 520 dummy EDU types me_probe_<n> (copies of one infantry unit, ownership slave, no recruit
lines), 18 dummy hidden resources me_probe_res_<n> on the EDB hidden_resources line. What it added goes to
limits_probe.json; revert removes exactly that (the files come back byte for byte)."""
import os, re, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
SD = os.path.join(HERE, "..", "..", "data")
FILES = {"ex": os.path.join(SD, "descr_ex.txt"), "edu": os.path.join(SD, "export_descr_unit.txt"),
         "edb": os.path.join(SD, "export_descr_buildings.txt")}
STORE = os.path.join(HERE, "limits_probe.json")
rd = lambda p: open(p, encoding="latin-1", newline="").read()


def wr(p, t):
    with open(p, "w", encoding="latin-1", newline="") as f:
        f.write(t)


def apply(files, store, n_types=520, n_res=18, max_factions=40):
    if os.path.exists(store):
        raise SystemExit("probe already applied: revert first")
    ex, edu, edb = rd(files["ex"]), rd(files["edu"]), rd(files["edb"])
    m = re.search(r"(?m)^max_factions\s+\d+", ex)
    old_line = m.group(0)
    ex = ex[:m.start()] + f"max_factions {max_factions}" + ex[m.end():]
    nl = "\r\n" if "\r\n" in edu else "\n"
    src = next(b for b in re.split(r"(?=^type\s)", edu, flags=re.M)
               if b.startswith("type") and re.search(r"(?m)^category\s+infantry", b) and re.search(r"(?m)^ownership", b))
    src = src.rstrip("\r\n") + nl
    add_edu = ""
    if not edu.endswith(nl):
        add_edu += nl
    for i in range(n_types):
        b = re.sub(r"^type[ \t]+[^\r\n]*", f"type             me_probe_{i}", src, count=1)
        b = re.sub(r"(?m)^ownership[ \t]+[^\r\n]*", "ownership        slave", b, count=1)
        add_edu += nl + b
    lines = edb.split("\n")
    i3 = next(i for i, l in enumerate(lines) if l.startswith("hidden_resources"))
    l = lines[i3]
    cr = "\r" if l.endswith("\r") else ""
    add_res = "".join(f" me_probe_res_{i}" for i in range(n_res))
    lines[i3] = l[:len(l) - len(cr)] + add_res + cr
    wr(files["ex"], ex); wr(files["edu"], edu + add_edu); wr(files["edb"], "\n".join(lines))
    json.dump({"ex_line": old_line, "new_ex_line": f"max_factions {max_factions}", "edu_suffix": add_edu,
               "res_suffix": add_res, "res_line": i3}, open(store, "w"))


def revert(files, store):
    s = json.load(open(store))
    ex, edu, edb = rd(files["ex"]), rd(files["edu"]), rd(files["edb"])
    assert s["new_ex_line"] in ex and edu.endswith(s["edu_suffix"])
    ex = ex.replace(s["new_ex_line"], s["ex_line"], 1)
    edu = edu[:len(edu) - len(s["edu_suffix"])]
    lines = edb.split("\n")
    assert s["res_suffix"] in lines[s["res_line"]]
    lines[s["res_line"]] = lines[s["res_line"]].replace(s["res_suffix"], "", 1)
    wr(files["ex"], ex); wr(files["edu"], edu); wr(files["edb"], "\n".join(lines))
    os.remove(store)


if __name__ == "__main__":
    if "--dry" in sys.argv:
        print("would", sys.argv[1], "on", list(FILES.values()))
    elif sys.argv[1] == "apply":
        apply(FILES, STORE); print("applied; types +520, resources +18, max_factions 40")
    else:
        revert(FILES, STORE); print("reverted")
