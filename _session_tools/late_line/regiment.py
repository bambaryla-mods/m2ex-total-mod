"""Late Game Line: remove the 16 '<X> Regiment of Foot (Pike|Musket)' units (user 2026-12-03: "we are removing existing
line infantry muskets and line infantry pikemen"). EDU blocks, {Rg_..Regiment_of_Foot..} text, cards, Keep store records
(castle_keep_lines.json; the EDB lines go on the castle_keep re-run), and the regional_batch roster / manifest entries so
a regional_batch re-run does not bring them back. Their rg_1648_* models stay in the modeldb (unused, harmless).
Backups under data/_backup_late_line_2026-12-03/. usage: python -m late_line.regiment [--apply]"""
import os, re, sys, json, shutil
from late_line.spec import *
from late_line.common import *

RX = re.compile(r"Regiment of Foot \((Pike|Musket)\)$")
STORE = os.path.join(ST, "castle_keep_lines.json")
ROSTERS = os.path.join(ST, "regional_batch", "rosters.json")
MANIFEST = os.path.join(ST, "regional_batch", "manifest.json")


def edu_strip(edu):
    starts = list(re.finditer(r"(?m)^type[ \t]+([^\r\n;]*?)[ \t]*\r?$", edu))
    cut, names, dics = [], [], []
    for i, m in enumerate(starts):
        if RX.search(m.group(1)):
            end = starts[i + 1].start() if i + 1 < len(starts) else len(edu)
            blk = edu[m.start():end]
            # keep anything after the block's last stat line that is not ours (comment banners / markers)
            k = re.search(r"(?m)^recruit_priority_offset[^\r\n]*(\r?\n)+", blk)
            end = m.start() + (k.end() if k else len(blk))
            cut.append((m.start(), end)); names.append(m.group(1))
            dics.append(re.search(r"(?m)^dictionary[ \t]+(\S+)", blk).group(1))
    for s, e in reversed(cut):
        edu = edu[:s] + edu[e:]
    return edu, names, dics


def text_strip(t, dics):
    keys = set(dics)
    out = []
    for l in t.splitlines(True):
        m = re.match(r"\{([^}]+)\}", l)
        if m and re.sub(r"_descr(_short)?$", "", m.group(1)) in keys:
            continue
        out.append(l)
    return "".join(out)


def cards(dics):
    out = []
    for d in dics:
        for sub, pat in (("units", "#%s.tga"), ("unit_info", "%s_info.tga")):
            base = os.path.join(SD, "ui", sub)
            for f in os.listdir(base):
                p = os.path.join(base, f, pat % d)
                if os.path.exists(p):
                    out.append(p)
    return out


def jfix(path, fn):
    backup(path)
    j = json.load(open(path, encoding="utf-8"))
    n = fn(j)
    t = json.dumps(j, indent=1, ensure_ascii=False)
    open(path, "w", encoding="utf-8").write(t)
    return n


def store_fix(S):
    keep = [r for r in S if not RX.search(r["unit"])]
    n = len(S) - len(keep)
    S[:] = keep
    return n


def rosters_fix(R):
    n = 0
    for v in R["nations"].values():
        n += len(v.get("regiment", []))
        if "regiment" in v:
            v["regiment"] = []
    return n


def manifest_fix(M):
    n = 0
    mu = M.get("units", {})
    if mu.get("types"):
        n = len([t for t in mu["types"] if RX.search(t)])
        mu["types"] = [t for t in mu["types"] if not RX.search(t)]
        for k in ("nations", "tiers", "templates", "slots"):
            if isinstance(mu.get(k), dict):
                mu[k] = {a: b for a, b in mu[k].items() if not RX.search(a)}
        if isinstance(mu.get("cavalry"), list):
            mu["cavalry"] = [t for t in mu["cavalry"] if not RX.search(t)]
        if isinstance(mu.get("cards"), list):
            mu["cards"] = [c for c in mu["cards"] if "Regiment_of_Foot" not in c]
    if M.get("stats", {}).get("list"):
        M["stats"]["list"] = [p for p in M["stats"]["list"] if not RX.search(p["type"])]
    return n


if __name__ == "__main__":
    edu, names, dics = edu_strip(rd(EDU))
    t = text_strip(rd(UNITS_TXT, "utf-16"), dics)
    C = cards(dics)
    print(len(names), "units:", names)
    print(len(C), "cards")
    if "--apply" not in sys.argv:
        sys.exit()
    assert len(names) == 16, names
    wr(EDU, edu)
    wr(UNITS_TXT, t, "utf-16")
    bk = os.path.join(BK, "regiment_cards")
    os.makedirs(bk, exist_ok=True)
    for p in C:
        shutil.copy2(p, os.path.join(bk, os.path.relpath(p, SD).replace(os.sep, "__")))
        os.remove(p)
    print("store records:", jfix(STORE, store_fix))
    print("roster regiment entries:", jfix(ROSTERS, rosters_fix))
    print("manifest unit types:", jfix(MANIFEST, manifest_fix))
