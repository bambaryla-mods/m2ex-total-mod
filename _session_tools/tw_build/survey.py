"""Survey the TESTWUP units the user picked (2026-11-27): models, officers, mounts, skeletons, what SS6.3 lacks."""
import sys, re, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tw_common as tc

B = tc.blocks()
N = tc.names()
disp = {t: N.get(tc.get(b, "dictionary").lower(), "?") for t, b in B.items()}
PICK = [r"^Legion Heavy", r"^Legion Elite", r"^Daggerfall", r"^Skyrim Housecarls$", r"^Nord Plate", r"^Dawnguard",
        r"^Camlorn", r"^Renegade", r"^Knights of the Circle$", r"^Whiterun", r"^Draugr"]
chosen = [t for t in B if any(re.search(p, disp[t]) for p in PICK) and not t.startswith("Merc ")]
have_sk = {s.lower() for s in tc.ss_skeletons()}
have_mt = tc.ss_mounts()
miss_sk, miss_mt = {}, {}
out = []
for t in chosen:
    b = B[t]
    look = tc.look_models(b)
    sol = tc.nums(tc.get(b, "soldier"))[0]
    offs = tc.getall(b, "officer")
    mount = tc.get(b, "mount")
    sk = set()
    for m in [sol] + look + offs:
        if tc.entry(m) is None:
            print("NO MODEL", t, m)
        sk |= tc.skeletons_of(m)
    for s in sk:
        if s.lower() not in have_sk:
            miss_sk.setdefault(s, []).append(t)
    if mount and mount.lower() not in have_mt:
        miss_mt.setdefault(mount, []).append(t)
    print(f"{disp[t]:34} | {t:30} | own {tc.get(b,'ownership')[:40]:40} | sol {sol} | look {look} | off {offs} | mount {mount} | cat {tc.get(b,'category')}/{tc.get(b,'class')}")
    out.append({"type": t, "name": disp[t], "dictionary": tc.get(b, "dictionary"), "soldier": sol, "look": look,
                "officers": offs, "mount": mount})
print(len(chosen), "units")
print("missing skeletons:", json.dumps(miss_sk, indent=1))
print("missing mounts:", miss_mt)
json.dump(out, open(os.path.join(tc.HERE, "survey.json"), "w"), indent=1)
