"""European mercenaries: spread over Europe with escalation windows (plan Task 7, 2026-11-23).
usage: python europa_merc_spread.py [--dry]     backup: data/_backup_europa_merc_spread_2026-11-23 (always rebuilt from it)

gen_merc_pools.py is SUPERSEDED (it rebuilds from a 2026-11-11 backup), so this edits the CURRENT descr_mercenaries.txt:
- every European entry is removed (the 26 kept units, the dropped Pistoliers);
- each kept unit (europa_mercs.KEPT) is re-drawn over as many EUROPE provinces as it has pools today
  (random.Random(20261123), so a re-run is stable), with its current stock, written SWITCHED OFF
  (replenish 0.00 - 0.00 max 1 initial 0, religions { polish } as before) and inserted BEFORE each pool's school
  block, so school_pools.nut's "last 16 entries" still holds;
- merc_pool_data.nut: ethnic idx values are recomputed (entries shifted) and a `europe` list is written:
  { pool, idx, unit, on, off, max, init, r1, r2 } - script/ss63/merc_pools.nut keeps each entry on only while its
  window (ep_common.ESC ladder) is open.
EUROPE = realm_data clusters with 1210 <= x < 1805 and y > 995 (satellite map of 2026-12-17), minus Anatolia and Jazira.

The spread itself cannot run again (its backup is deleted). What still can:
  python europa_merc_spread.py --retag [--dry]   re-read every record's `prot` (the protectorate region its pool stands
  in) from protectorate_data.nut + realm_data.nut. Run it after the nations or the realm regions change."""
import os, re, sys, random, shutil, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ep_common import ESC
from europa_mercs import KEPT

SS = os.path.abspath(os.path.join(HERE, ".."))
SD = os.path.join(SS, "data")
MER = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign", "descr_mercenaries.txt")
NUT = os.path.join(SS, "script", "ss63", "merc_pool_data.nut")
BK = os.path.join(SD, "_backup_europa_merc_spread_2026-11-23")
SEED = 20261123
EXCLUDE = {"Bithynia", "Ionia", "Lycaonia", "Cappadocia", "Paphlagonia", "Jazira"}
UNIT = re.compile(r"\tunit (?P<u>.+?)\s+exp (?P<exp>\d+) cost (?P<cost>\d+) replenish (?P<r1>[\d.]+) - (?P<r2>[\d.]+) "
                  r"max (?P<mx>\d+) initial (?P<ini>\d+)")


def europe_provinces():
    """Province names of the Europe clusters (cluster centroids from map_regions.tga)."""
    import numpy as np
    from PIL import Image
    rt = open(os.path.join(SS, "script", "ss63", "realm_data.nut"), encoding="utf-8", errors="replace").read()
    CL = {m.group(1): re.findall(r'"([^"]+)"', m.group(2)) for m in re.finditer(
        r'\{ id = "[^"]+", name = "([^"]+)", capital = "[^"]+", provinces = \[([^\]]*)\] \}', rt)}
    col, cur = {}, None
    with open(os.path.join(SD, "world", "maps", "base", "descr_regions.txt"), encoding="latin-1") as f:
        for l in f:
            l = l.split(";")[0].rstrip()
            if not l.strip():
                continue
            if not l[0].isspace():
                cur = l.strip()
            elif cur and re.fullmatch(r"\d+\s+\d+\s+\d+", l.strip()) and cur not in col.values():
                col[tuple(map(int, l.split()))] = cur
    im = np.array(Image.open(os.path.join(SD, "world", "maps", "base", "map_regions.tga")).convert("RGB")).astype(np.int64)
    H = im.shape[0]
    key = im[:, :, 0] * 65536 + im[:, :, 1] * 256 + im[:, :, 2]
    pk = {p: r * 65536 + g * 256 + b for (r, g, b), p in col.items()}
    out = set()
    for name, provs in CL.items():
        if name in EXCLUDE:
            continue
        ys, xs = np.nonzero(np.isin(key, [pk[p] for p in provs if p in pk]))
        if len(xs) and 1210 <= xs.mean() < 1805 and (H - 1 - ys.mean()) > 995:
            out |= set(provs)
    return out


def protectorate_provinces():
    """province -> realm region id, for every province of a native-protectorate region (protectorate_data.nut).
    merc_pools.nut keeps European entries there off while that region is a protectorate not held whole (Task 11)."""
    pd = os.path.join(SS, "script", "ss63", "protectorate_data.nut")
    if not os.path.exists(pd):
        return {}
    regions = set(re.findall(r'\["([^"]+)"\] = "', open(pd, encoding="utf-8").read()))
    rt = open(os.path.join(SS, "script", "ss63", "realm_data.nut"), encoding="utf-8", errors="replace").read()
    out = {}
    for m in re.finditer(r'\{ id = "([^"]+)", name = "[^"]+", capital = "[^"]+", provinces = \[([^\]]*)\] \}', rt):
        if m.group(1) in regions:
            for p in re.findall(r'"([^"]+)"', m.group(2)):
                out[p] = m.group(1)
    return out


def _split(text):
    head, *blks = re.split(r"(?m)^pool ", text)
    return head, blks


def spread(mer, nut, europe):
    """-> (new descr_mercenaries text, new merc_pool_data text, europe records). Pure; `mer` must be the ORIGINAL."""
    head, blks = _split(mer)
    count, stock = collections.Counter(), collections.defaultdict(collections.Counter)
    pools = []                                            # [name, province, lines]
    for b in blks:
        lines = b.split("\r\n")
        name, prov = lines[0].strip(), lines[1].split()[1]
        keep = []
        for l in lines:
            m = UNIT.match(l)
            if m and m["u"].strip().startswith("European "):
                u = m["u"].strip()
                if u in KEPT:
                    count[u] += 1
                    stock[u][(m["exp"], m["cost"], m["r1"], m["r2"], m["mx"], m["ini"])] += 1
                continue
            keep.append(l)
        pools.append([name, prov, keep])
    rng = random.Random(SEED)
    cands = sorted(i for i, p in enumerate(pools) if p[1] in europe)
    adds = collections.defaultdict(list)                 # pool index -> [(unit, line)]
    for u in sorted(KEPT):
        on, off = KEPT[u]
        exp, cost, r1, r2, mx, ini = stock[u].most_common(1)[0][0]
        for i in sorted(rng.sample(cands, min(count[u], len(cands)))):
            adds[i].append((u, f"\tunit {u}\t\t\texp {exp} cost {cost} replenish 0.00 - 0.00 max 1 initial 0 religions {{ polish }}"
                               f"\t;europe window {on or 'start'}-{off or 'forever'}", dict(mx=mx, ini=ini, r1=r1, r2=r2)))
    records = []
    prot_of = protectorate_provinces()
    for i, (name, prov, lines) in enumerate(pools):
        if i not in adds:
            continue
        sch = next((k for k, l in enumerate(lines) if ";school " in l), None)
        last_unit = max((k for k, l in enumerate(lines) if l.startswith("\tunit ")), default=1)
        pos = sch if sch is not None else last_unit + 1
        lines[pos:pos] = [a[1] for a in adds[i]]
        units = [l for l in lines if l.startswith("\tunit ")]
        for u, line, st in adds[i]:
            on, off = KEPT[u]
            records.append(dict(pool=name, idx=units.index(line), unit=u, on=ESC[on - 1] if on else None,
                                off=ESC[off - 1] if off else None, prot=prot_of.get(prov), **st))
    new_mer = head + "".join("pool " + "\r\n".join(lines) for name, prov, lines in pools)
    unit_lists = {name: [UNIT.match(l)["u"].strip() for l in lines if l.startswith("\tunit ")] for name, prov, lines in pools}

    def fix_ethnic(m):
        return f'pool = "{m.group(1)}", idx = {unit_lists[m.group(1)].index(m.group(3))}, unit = "{m.group(3)}"'
    body = re.sub(r"\n  europe = \[.*?\n  \]", "", nut, flags=re.S)
    body = re.sub(r'pool = "([^"]+)", idx = (\d+), unit = "([^"]+)"', fix_ethnic, body)
    q = lambda v: "null" if v is None else f'"{v}"'
    eu = ["  europe = ["] + [f'    {{ pool = "{r["pool"]}", idx = {r["idx"]}, unit = "{r["unit"]}", on = {q(r["on"])}, off = {q(r["off"])}, prot = {q(r["prot"])}, '
                              f'max = {r["mx"]}, init = {r["ini"]}, r1 = {r["r1"]}, r2 = {r["r2"]} }}' for r in records] + ["  ]"]
    body = body.rstrip().rstrip("}").rstrip() + "\n" + "\n".join(eu) + "\n}\n"
    body = body.replace("// schools: per nationality", "// europe: European mercenaries (europa_merc_spread.py), kept on only while their escalation window is open.\n// schools: per nationality", 1)
    return new_mer, body, records


def retag(nut, mer):
    """-> (merc_pool_data text with every Europe record's prot as the realms are now, how many changed)"""
    prov = {name: p for name, p in re.findall(r"(?m)^pool (\S+)[^\n]*\n[^\n]*?regions (\S+)", mer)}
    prot_of, n = protectorate_provinces(), 0

    def fix(m):
        nonlocal n
        want = prot_of.get(prov[m.group(2)])
        want = "null" if want is None else f'"{want}"'
        n += want != m.group(4)
        return m.group(1) + m.group(3) + want
    head, tail = nut.split("europe = [", 1)
    tail = re.sub(r'(pool = "([^"]+)")(, idx = [^}]*?prot = )(null|"[^"]*")', fix, tail)
    return head + "europe = [" + tail, n


def main_retag(dry):
    with open(NUT, encoding="utf-8", newline="") as f:
        nut = f.read()
    with open(MER, encoding="latin-1", newline="") as f:
        new, n = retag(nut, f.read())
    print(f"{n} records with another protectorate region", "(dry)" if dry else "")
    if n and not dry:
        with open(NUT, "w", encoding="utf-8", newline="") as f:
            f.write(new)


def main(dry):
    os.makedirs(BK, exist_ok=True)
    for p in (MER, NUT):
        b = os.path.join(BK, os.path.basename(p))
        if not os.path.exists(b):
            shutil.copy2(p, b)
    rd = lambda p: open(os.path.join(BK, os.path.basename(p)), encoding="latin-1", newline="").read()
    europe = europe_provinces()
    mer, nut, recs = spread(rd(MER), rd(NUT), europe)
    per = collections.Counter(r["unit"] for r in recs)
    print(f"Europe provinces: {len(europe)}; European entries: {len(recs)} over {len({r['pool'] for r in recs})} pools")
    for u in sorted(per):
        print(f"  {u:34} {per[u]:3} pools  window {KEPT[u]}")
    if dry:
        print("DRY RUN"); return
    open(MER, "w", encoding="latin-1", newline="").write(mer)
    open(NUT, "w", encoding="latin-1", newline="").write(nut)
    print("written", MER, NUT)


if __name__ == "__main__":
    (main_retag if "--retag" in sys.argv else main)("--dry" in sys.argv)
