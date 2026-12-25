"""Patch unit names into the COMPILED sound pack data/sounds/events.dat (+ events.idx).
usage: python events_patch.py <SS6.3/data> [--only "ANCHOR,ANCHOR"] [--apply]

Why: the game reads events.dat, not the descr_sounds*.txt files, and rebuilding the pack from text fails in SS6.3
(export_descr_sounds_stratmap_voice.txt does not parse, accent table mismatch). A unit missing from the lists gets the
default sounds - for gunmen that is the bow reload/fire.

Format (reverse-engineered 2026-11-09):
  events.idx = 20-byte header ("EVT.PACK", stamp, 73, N) + N x u32[4] (4, offset, size, flag); blocks are contiguous.
  events.dat = same 20-byte header + the blocks. Unit lists inside blocks are u32 count + entries:
    weapon sounds (block of descr_sounds_weapons): name\\0 + u32 qualifier (0 pri, 1 sec, 2 both)
    fire/reload (block of descr_sounds_units_fire): name\\0
For every list containing an ANCHOR, the new names are appended (same qualifier as the anchor), the list count is raised,
the block size grows and every later block offset in the idx shifts. Idempotent (names already present are skipped).
Only names that exist as EDU unit types are added."""
import sys, os, re, struct, shutil

GUN_NEW = ["Gondor Arquebusiers", "Arnor Arquebusiers", "Dol Amroth Arquebusiers", "Rohan Bandolet Infantry",
           "Dale Bandolet Infantry", "Eriador Bandolet Infantry", "Uruk Arquebusiers", "Yrch Riflemen",
           "Goblin Bandolet Infantry", "Ondonti Bandolet Host", "Erynnor Riflemen", "Eldar Riflemen",
           "Lorien Bandolet Infantry", "Thorn Riflemen", "Angmarim Arquebusiers", "Adunaim Riflemen",
           "Elven Rifle Company", "Dunedain Arquebusier Company", "Northmen Bandolets",
           # Burgher gun units from 1648 (rework_1648_temps.py, 2026-11-16)
           "Burgher Town Watch", "Burgher City Handguns"]
# SS6.3 gun units that the October text fix (snd_fix.py) listed but that never reached the compiled pack
GUN_SS_INFANTRY = ["Piechota", "Polish Handgunners", "Roman Handgunners", "British Handgunners", "Handgunners Hv",
                   "Thunderers", "European Arquebusiers", "European Late Arquebusiers", "Imperial Handgunners",
                   "Svartalf Thunderers", "Svartalf Torpedoes", "Svartalf Slayer Pirates", "Wreck Zombie Gunners",
                   "Wreck Deck Gunners"]
GUN_SS_MOUNTED = ["Merc Cuirassiers", "European Pistoliers", "European Mounted Arquebusiers", "Imperial Ironsides",
                  "Imperial Pistoliers", "Imperial Outriders", "Wreck Zombie Pistoleers"]
ART = {  # anchor already in the pack -> new artillery (Commonwealth templates included: they were never compiled either)
    "NE Cannon": ["Arnor Cannon", "Mordor Cannon", "Isengard Cannon", "Adunaim Cannon", "Angmar Cannon",
                  "Imperial Cannon", "Svartalf Cannon", "Polonus Cannon", "Britonus Cannon", "Romanus Cannon", "Renaissance Cannon", "Native Cannon"],
    "NE Serpentine": ["Arnor Serpentine", "Eldar Serpentine", "Woodland Serpentine", "Lorien Serpentine", "Thorn Serpentine", "Polonus Serpentine", "Romanus Serpentine", "Army Serpentines", "Renaissance Serpentine", "Native Serpentine"],
    "NE Ribault": ["Arnor Ribault", "Rohirrim Ribault", "Dale Ribault", "Eriador Ribault", "Polonus Ribault", "Britonus Ribault", "Army Ribaults", "Renaissance Ribault", "Native Ribault"],
    "AS Rocket Launcher": ["Arnor Rockets", "Rocket Launcher", "Lorien Rocket Launcher", "Ondonti Rocket Launcher",
                           "Goblin Rocket Launcher", "Thorn Rocket Launcher", "Polonus Rocket Launcher", "Britonus Rocket Launcher", "Army Rocket Launchers", "Renaissance Rocket Launcher", "Native Rocket Launcher"],
    "NE Mortar": ["Empire Mortar", "Imperial Mortar", "Isengard Mortar", "Gondor Mortar", "Arnorian Mortar",
                  "Dol Amroth Mortar", "Erebor Mortar", "Ered Luin Mortar", "Khazad-dum Mortar", "Britonus Mortar", "Romanus Mortar", "Army Mortars", "Renaissance Mortar", "Native Mortar"],
}

# peon-crewed engines (tanarukk_orcs/install.py, 2026-12-13)
ART |= {"Orcs Ballista": ["tan_ballista"], "Orcs Catapult": ["tan_catapult"]}

# ME plan 2 guns (guns_install.py) BEGIN
GUN_NEW += ["gun_gondor_rifle", "gun_lebennin_arq", "gun_lebennin_rifle", "gun_lamedon_arq", "gun_lamedon_rifle", "gun_amroth_rifle", "gun_arthedain_rifle", "gun_cardolan_arq", "gun_dorwinion_arq", "gun_imladris_arq", "gun_lorien_rifle", "gun_woodland_arq", "gun_anduin_arq", "gun_rhun_arq", "gun_rhun_rifle", "gun_isengard_arq", "gun_gundabad_arq", "gun_bluecrag_arq", "gun_noldor_arq", "gun_noldor_rifle", "gun_lindon_arq", "gun_lindon_rifle"]
ART["NE Cannon"] += ["gun_gondor_cannon", "gun_lebennin_cannon", "gun_lamedon_cannon", "gun_amroth_cannon", "gun_arthedain_cannon", "gun_cardolan_cannon", "gun_eriador_cannon", "gun_rohan_cannon", "gun_dale_cannon", "gun_dorwinion_cannon", "gun_imladris_cannon", "gun_lorien_cannon", "gun_woodland_cannon", "gun_anduin_cannon", "gun_rhun_cannon", "gun_moria_cannon", "gun_gundabad_cannon", "gun_bluecrag_cannon", "gun_noldor_cannon", "gun_lindon_cannon"]
# ME plan 2 guns (guns_install.py) END

# fire/reload lists (descr_sounds_units_fire "type" lists) are infantry gunner lists: no cavalry pistoliers there
ADD = {"Handgunners": (GUN_NEW + GUN_SS_INFANTRY + GUN_SS_MOUNTED, GUN_NEW + GUN_SS_INFANTRY), **{k: (v, v) for k, v in ART.items()}}


def edu_gunmen(edu):
    """2026-12-06: every infantry/cavalry type whose PRIMARY weapon is a gunpowder bullet, read from the EDU, so new
    gun units no longer need a hand list (117 of 182 had been missed and fired with the bow sounds).
    -> (infantry, cavalry, secondary-gun types skipped)"""
    inf, cav, sec = [], [], []
    for b in re.split(r"(?m)(?=^type\s)", edu):
        m = re.match(r"type\s+(.+?)\s*$", b, re.M)
        if not m:
            continue
        b2 = re.sub(r";[^\n]*", "", b)
        cat = re.search(r"(?m)^category\s+(\S+)", b2)
        if not cat or cat.group(1) not in ("infantry", "cavalry"):
            continue

        def gun(k):
            s = re.search(r"(?m)^%s\s+(.*)$" % k, b2)
            f = [x.strip() for x in s.group(1).split(",")] if s else []
            return len(f) > 2 and "missile_gunpowder" in f and "bullet" in f[2]
        if gun("stat_pri"):
            (inf if cat.group(1) == "infantry" else cav).append(m.group(1))
        elif gun("stat_sec"):
            sec.append(m.group(1))
    return inf, cav, sec


def printable(b):
    return len(b) >= 2 and all(32 <= c < 127 or 160 <= c < 256 for c in b)


def parse_list(dat, j, fmt):
    """u32 count at j, entries in format 'q' (name\\0 + u32) or 'n' (name\\0). -> (entries[(name, q, start)], end) or None"""
    if j < 0 or j + 4 > len(dat):
        return None
    cnt = struct.unpack_from("<I", dat, j)[0]
    if not (1 <= cnt <= 400):
        return None
    p = j + 4; out = []
    for _ in range(cnt):
        e = dat.find(b"\x00", p, p + 80)
        if e < 0 or not printable(dat[p:e]):
            return None
        if fmt == "q":
            if e + 5 > len(dat):
                return None
            q = struct.unpack_from("<I", dat, e + 1)[0]
            if q > 3:
                return None
            out.append((dat[p:e], q, p)); p = e + 5
        else:
            out.append((dat[p:e], None, p)); p = e + 1
    return out, p


def find_lists(dat, anchor):
    """all lists that contain `anchor` as an element"""
    a = anchor.encode("latin-1")
    found = {}
    for m in re.finditer(re.escape(a) + b"\x00", dat):
        h = m.start()
        if dat[h - 1] not in (0, 1, 2, 3) and not (dat[h - 1] == 0):
            pass
        # a qualifier u32 (0..3) in front of a name also parses as a short "list": keep the EARLIEST valid start
        # whose parse reaches the anchor - that is the real count, everything before it is binary event data
        best = None
        for j in range(h - 4, max(0, h - 12000), -1):
            for fmt in ("q", "n"):
                r = parse_list(dat, j, fmt)
                if r and any(s == h and n == a for n, q, s in r[0]):
                    best = (j, fmt, r)
        if best:
            found[best[0]] = best
    return found


def main():
    DATA = sys.argv[1]; APPLY = "--apply" in sys.argv
    S = os.path.join(DATA, "sounds")
    dat = open(os.path.join(S, "events.dat"), "rb").read(); idx = open(os.path.join(S, "events.idx"), "rb").read()
    assert dat[:20] == idx[:20]
    n = struct.unpack_from("<I", idx, 16)[0]
    E = [list(struct.unpack_from("<4I", idx, 20 + 16 * i)) for i in range(n)]
    edu = open(os.path.join(DATA, "export_descr_unit.txt"), encoding="latin-1").read()
    types = set(re.findall(r"^type\s+(.+?)\s*$", edu, re.M))
    inf, cav, sec = edu_gunmen(edu)
    q, nn = ADD["Handgunners"]
    ADD["Handgunners"] = (q + inf + cav, nn + inf)          # weapon (bullet fly/hit) lists + infantry fire lists
    ADD["Merc Cuirassiers"] = ([], cav)                      # cavalry gunner fire lists (Elephants/Reiters/...)
    if "--only" in sys.argv:                                 # --only "Orcs Ballista,Orcs Catapult": just these anchors
        only = sys.argv[sys.argv.index("--only") + 1].split(",")
        for k in [k for k in ADD if k not in only]:
            del ADD[k]
    print(f"EDU gunmen: {len(inf)} infantry, {len(cav)} cavalry; gun only as secondary (left alone): {sec}")

    # one list can hold several anchors (NE Cannon + NE Serpentine + NE Mortar): merge per list position
    per_list = {}                                # j -> [fmt, entries, end, [(name, qualifier)]]
    report = {}
    for anchor, (add_q, add_n) in ADD.items():
        for j, (j_, fmt, (entries, end)) in sorted(find_lists(dat, anchor).items()):
            rec = per_list.setdefault(j, [fmt, entries, end, []])
            names = {nm for nm, q, s in entries} | {u.encode("latin-1") for u, q in rec[3]}
            aq = next(q for nm, q, s in entries if nm == anchor.encode("latin-1"))
            add = [u for u in (add_q if fmt == "q" else add_n) if u in types and u.encode("latin-1") not in names]
            rec[3] += [(u, aq) for u in add]
            report.setdefault((anchor, fmt), [0, 0]); report[(anchor, fmt)][0] += 1; report[(anchor, fmt)][1] += len(add)
    edits = []                                   # (count_pos, new_count, insert_pos, bytes)
    for j, (fmt, entries, end, add) in per_list.items():
        if add:
            blob = b"".join(u.encode("latin-1") + b"\x00" + (struct.pack("<I", q) if fmt == "q" else b"") for u, q in add)
            edits.append((j, len(entries) + len(add), end, blob))
    missing = sorted({u for a, (q, nn) in ADD.items() for u in q + nn if u not in types})
    for (a, fmt), (lists, names) in sorted(report.items()):
        print(f"{a:20s} {'weapon' if fmt == 'q' else 'fire/reload'} lists: {lists:3d}  names added: {names}")
    if missing:
        print("not EDU types (skipped):", missing)
    if not edits:
        print("nothing to do"); return

    # apply from the end so earlier positions stay valid; track per-block growth
    grow = [0] * n
    out = bytearray(dat)
    for cpos, ncnt, ipos, blob in sorted(edits, key=lambda e: -e[2]):
        b = next(i for i, e in enumerate(E) if e[1] <= ipos <= e[1] + e[2] and e[1] <= cpos < e[1] + e[2])
        out[ipos:ipos] = blob
        struct.pack_into("<I", out, cpos, ncnt)
        grow[b] += len(blob)
    shift = 0
    for i in range(n):
        E[i][1] += shift; E[i][2] += grow[i]; shift += grow[i]
    new_idx = bytearray(idx[:20]) + b"".join(struct.pack("<4I", *e) for e in E)
    assert E[-1][1] + E[-1][2] == len(out) and len(new_idx) == len(idx)
    # verify: re-find every list and check the additions are there
    for anchor, (add_q, add_n) in ADD.items():
        for j, (j_, fmt, (entries, end)) in find_lists(bytes(out), anchor).items():
            names = {nm.decode("latin-1") for nm, q, s in entries}
            want = [u for u in (add_q if fmt == "q" else add_n) if u in types]
            assert all(u in names for u in want), (anchor, j)
    print(f"events.dat {len(dat)} -> {len(out)} bytes, {len(edits)} lists patched, blocks grown: "
          f"{[i for i in range(n) if grow[i]]}")
    if APPLY:
        BK = os.path.join(DATA, "_backup_sound_lists_2026-12-06", "sounds")
        os.makedirs(BK, exist_ok=True)
        for f in ("events.dat", "events.idx"):
            if not os.path.exists(os.path.join(BK, f)):
                shutil.copy2(os.path.join(S, f), os.path.join(BK, f))
        open(os.path.join(S, "events.dat"), "wb").write(bytes(out))
        open(os.path.join(S, "events.idx"), "wb").write(bytes(new_idx))
        print("written (backup in _backup_sound_lists_2026-12-06/sounds)")
    else:
        print("[DRY RUN]")


if __name__ == "__main__":
    main()
