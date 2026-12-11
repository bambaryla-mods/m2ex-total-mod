"""ME plan 4, Task 6: descr_strat errors the engine reported on the first new-campaign load (2026-11-24).
- orphan character records (wives whose husbands were dropped with South America: Adunaim's Aglarsel, Hell's Bjorg):
  'neither married, nor has a father and will be ommited' -> removed when no relative line names them;
- the new Adunaim leader's wife took the same pool name (Aglarsel) as the orphan -> renamed to an unused women name;
- 19 watchtowers 'positioned on an invalid tile, skipping' (8 on river pixels of DaC's map, the rest by an engine rule
  the layers do not show) -> removed by coordinate (INVALID_TOWERS, read off that load's log).
usage: python strat_fixes.py [--dry]      backup: data/_backup_me_map_2026-11-24/placement/"""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import place_factions as pf

INVALID_TOWERS = [(612, 369), (698, 233), (705, 214), (662, 311), (783, 370), (734, 384), (718, 414), (812, 319),
                  (671, 241), (711, 222), (490, 334), (650, 412), (530, 253), (705, 198), (781, 366), (663, 343),
                  (479, 559), (573, 366), (658, 397)]


def fix(t):
    secs = pf.sections(t)
    used = set(re.findall(r"(?m)^character_record\s+([^,]+),", t)) | set(re.findall(r"(?m)^character\t([^,]+),", t))
    used = {n.strip() for n in used}
    n_orphan = n_renamed = 0
    for fac, s in secs.items():
        new = s
        names = [n.strip() for n in re.findall(r"(?m)^character_record\s+([^,]+),", s)]
        dup = {n for n in names if names.count(n) > 1}
        if dup and fac in pf.PLACEMENT:                 # the new wife (in the last relative line) gets a fresh name
            pool = [w for w in pf.names(fac)["women"] if w not in used]
            for d in dup:
                fresh = pool.pop(0)
                used.add(fresh)
                last_rec = [m for m in re.finditer(r"(?m)^character_record\s+" + re.escape(d) + r",", new)][-1]
                new = new[:last_rec.start()] + new[last_rec.start():].replace(d, fresh, 1)
                rel = [m for m in re.finditer(r"(?m)^relative[^\n]*\b" + re.escape(d) + r",[^\n]*", new)][-1]
                new = new[:rel.start()] + rel.group(0).replace(d, fresh, 1) + new[rel.end():]
                n_renamed += 1
        rel = " ".join(re.findall(r"(?m)^relative[^\n]*", new))
        keep = []
        for l in new.split("\n"):
            m = re.match(r"character_record\s+([^,]+),", l)
            if m and not re.search(r"(?<![\w])" + re.escape(m.group(1).strip()) + r",", rel):
                n_orphan += 1
                continue
            keep.append(l)
        t = t.replace(s, "\n".join(keep), 1)
    bad = set(INVALID_TOWERS)
    lines, n_tow = [], 0
    for l in t.split("\n"):
        m = re.match(r"watchtower\s+(\d+)\s+(\d+)", l)
        if m and (int(m.group(1)), int(m.group(2))) in bad:
            n_tow += 1
            continue
        lines.append(l)
    return "\n".join(lines), n_orphan, n_renamed, n_tow


def one_army_per_settlement(t):
    """'trying to place an army' x 8: the placed heir shared the capital with the leader. Leader -> capital, heir -> the
    2nd province, generals -> the 3rd, 4th; a general with no settlement left is dropped."""
    tiles = pf.settlement_tiles()
    moved = dropped = 0
    for fac, provs in pf.PLACEMENT.items():
        s = pf.sections(t)[fac]
        blocks = list(re.finditer(r"(?ms)^character\t.*?(?=^character\t|^character_record|^relative|\Z)", s))
        new, slots = s, [tiles[p] for p in provs]
        for i, b in enumerate(blocks):
            if i < len(slots):
                nb = re.sub(r"x \d+, y \d+", "x {}, y {}".format(*slots[i]), b.group(0), count=1)
                moved += nb != b.group(0)
                new = new.replace(b.group(0), nb, 1)
            else:
                new = new.replace(b.group(0), "", 1)
                dropped += 1
        t = t.replace(s, new, 1)
    return t, moved, dropped


def names_file(dry):
    """A stale {Rhun}Venice (no settlement is called Rhun on the old map) clashes with DaC's {Rhun}Lest."""
    p = os.path.join(pf.SD, "text", "imperial_campaign_regions_and_settlement_names.txt")
    t = open(p, encoding="utf-16", newline="").read()
    t2 = re.sub(r"(?m)^\{Rhun\}Venice\r?\n", "", t)
    print("names file: stale {Rhun}Venice", "removed" if t2 != t else "absent", "(dry)" if dry else "")
    if not dry and t2 != t:
        bk = os.path.join(pf.BACKUP, os.path.basename(p))
        if not os.path.exists(bk):
            shutil.copy2(p, bk)
        open(p, "w", encoding="utf-16", newline="").write(t2)
        if os.path.exists(p + ".strings.bin"):
            os.remove(p + ".strings.bin")


def apply(dry):
    t, a, b, c = fix(pf.rd(pf.STRAT))
    t, m, d = one_army_per_settlement(t)
    print(f"orphan records {a}, wives renamed {b}, watchtowers {c}, characters moved {m}, dropped {d}", "(dry)" if dry else "")
    names_file(dry)
    if dry:
        return
    bk = os.path.join(pf.BACKUP, "descr_strat.before_strat_fixes.txt")
    if not os.path.exists(bk):
        shutil.copy2(pf.STRAT, bk)
    open(pf.STRAT, "wb").write(t.encode("latin-1"))


if __name__ == "__main__":
    apply("--dry" in sys.argv)
