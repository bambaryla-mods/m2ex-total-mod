"""Orphan-unit rulings (user's list, 2026-12-08), applied after the stat generator's "not handed out" list.
Dry run by default; --apply writes. Then run the tier recruit pass and the regen steps printed at the end.

  * DELETE: the units the user ruled "delete/drop", plus the exact copies of handed-out units (group 1 of the
    replica analysis: same look, mounting and weapons as a unit the game hands out).
  * MERGE: an old model becomes the first look of the unit that replaced it ("pre-upgrade", "stepping models",
    "first model"); the old unit is deleted. The levels stay; the old model takes the first of the repeated looks.
  * GIVE: units handed back to a faction. Each copies the recruit lines (and Keep store records) of a TEMPLATE
    unit of the same faction and family; the tier pass (tier_rebalance.apply edb) then sets gates, first building
    level and pool numbers by the unit's own tier. Family / next / cost / tier entries of unit_upgrade_data.nut
    follow the template. Models get texture rows for the new owners, cards are copied into the faction folders.
  * Hell Tzeentchi Knights is dropped; Champion Knights of Tzeentch ("Hell Touched") takes its recruit lines,
    mercenary pool lines, surge slots and army slots.
Backup: SS6.3/_backup_rulings6_2026-12-08. usage: python rulings6.py [--apply]
"""
import glob
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from adunaim_batch import FILES, rd, blocks, get, set_line, set_models, officers, D, CAMP, SS, parse, emit  # noqa: E402
from comments_batch5 import strip_unit  # noqa: E402

BK = os.path.join(SS, "_backup_rulings6_2026-12-08")
STORE = os.path.join(HERE, "castle_keep_lines.json")
NUT = os.path.join(SS, "script")
UPG = os.path.join(NUT, "ss63", "unit_upgrade_data.nut")
TABLE = os.path.join(HERE, "tier_rebalance", "table.json")

RULED = [
    "Imperial Doublehanders", "Imperial Halberdiers", "Imperial Archers",
    "dol amroth archer", "dol amroth pikemen", "dol amroth guardsmen",
    "Mattocks Iron", "Goblin Orcs Mercs", "Heavy Orcs Mercs", "Mounted Nazgul", "spearmens",
    "Isenmach Raiders", "Dunlending Bersekers", "Dunland Hunters", "Dunland Slayers", "Dunland Huntsmen",
    "Easterling Clansmen Mercs", "Rhudaur Axemen", "Vampire skeleton khorne warrior", "Hell Tzeentchi Knights",
]
COPIES = ["Swan Knights", "Mordor Orcs Invasion", "Mordor Orcs Crusade", "Mordor Archers Crusade",
          "Bree Archer Militia Spawn", "Balchoth Horde Mercs", "Easterling Archers Mercs", "Easterling Archers Mercs2",
          "Moria Orcs Mercs", "Royal Guard BG"]
# unit -> (models by level, the deleted unit whose look it takes)
MERGE = {
    "Talon Knights": (["swan_infantry", "me_swan_infantry_ug1"], "Dismounted Swan Knights"),
    "Nimrodel Mariners": (["dol_amroth_marines", "dol_amroth_marines_ug1", "nimrodl"], "dol amroth marines"),
    "Khazad-dum Guardians": (["khazad_guard", "dc_khazad_guard", "dc_khazad_guard"], "Khazad Guard"),
    "Hammers of Gundabad": (["gundabad_hammers", "dc_gundabad_hammers", "dc_gundabad_hammers"], "Gundabad Hammers"),
}
# a merged-in first model whose skeleton row must match the unit's current soldier model (the game animates every
# level with the soldier-line model's skeleton, the viewer each model with its own)
SKEL_FROM = {"dol_amroth_marines": "nimrodl", "dol_amroth_marines_ug1": "nimrodl"}
# unit -> (faction, template unit, new display name or None)
GIVE = {
    "dol amroth men at arms": ("amroth", "Sea-ward Footmen", None),
    "Dol Amroth Dismounted Squires": ("amroth", "Sea-ward Footmen", None),
    "gondor guardsmen": ("gondor", "Gondor Spearmen", None),
    "Lebennin Guardsmen": ("gondor", "Pelspears", None),
    "Gondor Scouts": ("gondor", "Gondor Cavalry", None),
    "Dismounted Bodyguards": ("gondor", "Fountain Guard", None),
    "pinnath spearmen": ("gondor", "me_pinnath_gelin_footmen", None),
    "Dol Amroth Knights": ("gondor", "Riders of Lossarnach", "Lebennin Cavalry"),
    "Elf Archer": ("silvan", "Silvan Archer", None),
    "Axemen of Erebor": ("norgebor", "Kings Shields", None),
    "Clan Warriors": ("norgebor", "Erebor Infantry", None),
    "Dwarven Halberdmen": ("norgebor", "Erebor Infantry", None),
    "Dwarven Wanderers": ("alpenluin", "Ered Luin Militia", None),
    "Scythed Chariot": ("rhun", "aum Rhun Cavalry", None),
    "Vampire skeleton mount": ("undead", "Tomb Skeleton Horsemen", None),
    "Champion Knights of Tzeentch": ("hell", "Hell Tzeentchi Knights", None),
    "Tribal Pikemen": ("dunland", "me_liadan_spearmen", None),
    "Noble Swordsmen": ("dunland", "me_mochaini_ambaxtoi", None),
    "Isenmach Axemen": ("dunland", "me_liadan_billmen", None),
}
TAKE_OVER = {"Hell Tzeentchi Knights": "Champion Knights of Tzeentch"}     # deleted -> takes its slots and lines
DELETE = RULED + COPIES + [v[1] for v in MERGE.values()]
TIER_N = {"volunteer": 0, "militia": 1, "prof": 2, "elite": 3, "royal": 4}
notes, moved = [], []


def faction_set(ln):
    m = re.search(r"factions\s*\{([^}]*)\}", ln)
    return [f.strip() for f in m.group(1).split(",") if f.strip()] if m else []


def main(apply):
    text = {k: rd(k) for k in FILES}
    edu = text["edu"]
    old_edu = edu
    B0 = blocks(edu)
    need = set(DELETE) | set(MERGE) | set(GIVE) | {v[1] for v in GIVE.values()}
    miss = sorted(t for t in need if t not in B0)
    assert not miss, f"EDU types missing: {miss}"
    assert not set(DELETE) & set(GIVE), set(DELETE) & set(GIVE)
    tiers = {k: v.get("tier") for k, v in json.load(open(TABLE, encoding="utf-8")).items()}

    def blk(t):
        s, e = blocks(edu)[t]
        return edu[s:e]

    def put(t, nb):
        nonlocal edu
        s, e = blocks(edu)[t]
        edu = edu[:s] + nb + edu[e:]

    # ---------------- EDB: template lines ----------------
    lines = text["edb"].splitlines(keepends=True)
    unit_of = [(re.match(r'\s*recruit_pool\s+"([^"]+)"', ln) or [None, None])[1] for ln in lines]
    have = {u for u in unit_of if u}
    insert_after, renamed, cw_units = {}, 0, set()
    for u, (fac, tpl, _n) in GIVE.items():
        assert u not in have, f"{u} already has recruit lines"
        idx = [i for i, x in enumerate(unit_of) if x == tpl]
        assert idx, (u, tpl)
        n = 0
        for i in idx:
            fs = faction_set(lines[i])
            if not fs or not set(fs) <= {fac, "commonwealth"}:
                continue
            if "commonwealth" in fs:
                cw_units.add(u)
            new = lines[i].replace(f'"{tpl}"', f'"{u}"', 1)
            if TAKE_OVER.get(tpl) == u:
                lines[i] = new
                unit_of[i] = u
                renamed += 1
            else:
                insert_after.setdefault(i, []).append(new)
            n += 1
        assert n, f"{u}: template {tpl} has no {fac} lines"
        notes.append(f"EDB give {u} -> {fac}: {n} lines as {tpl}")
    out, ndel = [], 0
    for i, ln in enumerate(lines):
        if unit_of[i] in DELETE:
            ndel += 1
        else:
            out.append(ln)
        out.extend(insert_after.get(i, []))
    text["edb"] = "".join(out)
    notes.append(f"EDB: {ndel} lines of deleted units dropped, {renamed} renamed in place, "
                 f"{sum(len(v) for v in insert_after.values())} added")

    # ---------------- Keep store ----------------
    raw = open(STORE, encoding="utf-8").read()
    store = json.loads(raw)
    n0 = len(store)
    store = [r for r in store if r["unit"] not in DELETE]
    added = []
    for u, (fac, tpl, _n) in GIVE.items():
        assert not any(r["unit"] == u for r in store), u
        for r in store:
            if r["unit"] == tpl and set(faction_set(r["cond"])) <= {fac, "commonwealth"}:
                added.append(dict(r, unit=u))
                if "commonwealth" in faction_set(r["cond"]):
                    cw_units.add(u)
    store += added
    notes.append(f"castle_keep_lines.json: {n0} -> {len(store)} records ({len(added)} copied from templates)")
    indent = 1 if raw.startswith("[\n {") else 0

    # ---------------- EDU ----------------
    for t in DELETE:
        put(t, "")
    notes.append(f"EDU: deleted {len(DELETE)} units")
    for u, (models, _old) in MERGE.items():
        b = blk(u)
        before = get(b, "armour_ug_models")
        n = len(get(b, "armour_ug_levels").replace(",", " ").split())
        assert n == len(models), (u, n, models)
        b = set_models(b, models)
        put(u, b)
        notes.append(f"merge {u}: {before} -> {get(b, 'armour_ug_models')} @ {get(b, 'armour_ug_levels')}, "
                     f"soldier {get(b, 'soldier').split(',')[0]}")
    owners = {}
    for u, (fac, _tpl, _n) in GIVE.items():
        b = blk(u)
        cur = [o.strip() for o in get(b, "ownership").split(",") if o.strip()]
        new = list(dict.fromkeys([o for o in cur if o != "slave"] + [fac] + (["commonwealth"] if u in cw_units else [])))
        put(u, set_line(b, "ownership", ", ".join(new)))
        owners[u] = new
        notes.append(f"give {u}: ownership {', '.join(cur)} -> {', '.join(new)}")
    for u in MERGE:
        owners[u] = [o.strip() for o in get(blk(u), "ownership").split(",") if o.strip()]

    # ---------------- modeldb: texture rows for the new owners, skeleton rows ----------------
    mdb_t = text["mdb"]
    count, _c, entries = parse(mdb_t)
    E = {}
    for e in entries:
        E.setdefault(e["name"].lower(), e)
    touched = set()
    mounts = {}
    cur = None
    for l in open(os.path.join(D, "descr_mount.txt"), encoding="latin-1"):
        m = re.match(r"\s*type\s+(.+?)\s*$", l.split(";")[0])
        if m:
            cur = m.group(1)
        m = re.match(r"\s*model\s+(\S+)", l.split(";")[0])
        if m and cur:
            mounts.setdefault(cur, m.group(1))
    for u, facs in owners.items():
        b = blk(u)
        ms = [get(b, "soldier").split(",")[0].strip()] + [x.strip() for x in get(b, "armour_ug_models").split(",")]
        ms += officers(b)
        mt = get(b, "mount")
        if mt and mt in mounts:
            ms.append(mounts[mt])
        for mdl in dict.fromkeys(m_ for m_ in ms if m_):
            e = E.get(mdl.lower())
            assert e, (u, mdl)
            for key in ("tex", "att"):
                if not e[key]:
                    continue
                for f in facs:
                    if f == "slave" or any(r[0] == f for r in e[key]):
                        continue
                    row = next((r for src in ("slave", "merc", GIVE.get(u, (facs[0],))[0]) for r in e[key]
                                if r[0] == src), e[key][0])
                    e[key].append((f,) + tuple(row[1:]))
                    touched.add(mdl.lower())
                    notes.append(f"  modeldb {mdl}: +{f} {key} row (from {row[0]})")
    for name, src in SKEL_FROM.items():
        e, s_ = E[name.lower()], E[src.lower()]
        assert len(e["mounts"]) == len(s_["mounts"]) == 1
        if e["mounts"][0] != s_["mounts"][0]:
            notes.append(f"  skeleton {name}: {e['mounts'][0]['pskel']}/{e['mounts'][0]['sskel'] or '-'} -> "
                         f"{s_['mounts'][0]['pskel']}/{s_['mounts'][0]['sskel'] or '-'} (as {src})")
            e["mounts"][0] = dict(s_["mounts"][0])
            touched.add(name.lower())
    parts, pos = [], 0
    for e in sorted((x for x in entries if x["name"].lower() in touched and E[x["name"].lower()] is x),
                    key=lambda x: x["span"][0]):
        parts += [mdb_t[pos:e["span"][0]], emit(e).rstrip("\r\n") + " "]
        pos = e["span"][1]
    body = "".join(parts) + mdb_t[pos:]
    c2, _, E2 = parse(body)
    assert c2 == count and len(E2) == len(entries)
    text["mdb"] = body
    notes.append(f"modeldb: {len(touched)} entries rewritten")

    # ---------------- armies (descr_strat, campaign_script, start garrisons) ----------------
    def swap_for(name):
        return TAKE_OVER.get(name) if name in DELETE else None

    for k, pat in (("strat", r"(\s*unit\s+)(.+?)(\s+exp\b.*)"), ("cs", r"(\s*unit\s+)(.+?)(\s+exp\b.*)")):
        res, n, orphan = [], 0, []
        for ln in text[k].splitlines(keepends=True):
            mu = re.match(pat, ln, re.S)
            if mu and mu.group(2).strip() in DELETE:
                new = swap_for(mu.group(2).strip())
                if new:
                    ln = mu.group(1) + new + mu.group(3)
                    n += 1
                else:
                    orphan.append(mu.group(2).strip())
            res.append(ln)
        text[k] = "".join(res)
        for d_, new in TAKE_OVER.items():          # commented surge monitors too: gen arrivals reads them
            text[k] = text[k].replace(d_, new)
        notes.append(f"{k}: {n} unit slots taken over" + (f"; UNHANDLED {orphan}" if orphan else ""))
    g = json.loads(text["garrisons"])
    gn = 0
    for k2, v in g.items():
        if isinstance(v, list):
            g[k2] = [swap_for(u) or u for u in v]
            gn += sum(1 for u in v if swap_for(u))
    text["garrisons"] = json.dumps(g, indent=1, ensure_ascii=False)
    notes.append(f"start_garrison_overrides: {gn} entries taken over")

    # ---------------- mercenaries + rebels ----------------
    merc_p = os.path.join(CAMP, "descr_mercenaries.txt")
    merc_t = open(merc_p, "rb").read().decode("latin-1")
    res, nm, nd = [], 0, 0
    for ln in merc_t.splitlines(keepends=True):
        mu = re.match(r"(\s*unit\s+)(.+?)(\s+exp\b.*)", ln, re.S)
        if mu and mu.group(2).strip() in DELETE:
            new = swap_for(mu.group(2).strip())
            if not new:
                nd += 1
                continue
            ln = mu.group(1) + new + mu.group(3)
            nm += 1
        res.append(ln)
    merc_new = "".join(res)
    notes.append(f"descr_mercenaries: {nm} lines taken over, {nd} dropped")
    rebels_p = os.path.join(D, "descr_rebel_factions.txt")
    rl = open(rebels_p, "rb").read().decode("latin-1").splitlines(keepends=True)
    kept, nr = [], 0
    for ln in rl:
        m = re.match(r"(\s*unit\s+)(.+?)(\s*)$", ln, re.S)
        if m and m.group(2).strip() in DELETE:
            nr += 1
            continue
        kept.append(ln)
    rebels_t = "".join(kept)
    notes.append(f"descr_rebel_factions: {nr} lines dropped")

    # ---------------- text + cards ----------------
    B = blocks(edu)
    t_ = text["txt"]
    alive = {get(edu[s:e], "dictionary").split(";")[0].strip().lower() for s, e in B.values()}
    dead = []
    for ty in DELETE:
        dic = get(old_edu[B0[ty][0]:B0[ty][1]], "dictionary").split(";")[0].strip()
        if dic.lower() in alive:
            notes.append(f"  text/cards of {ty} kept: dictionary {dic} is still used")
            continue
        dead.append(dic)
        t_ = re.sub(r"(?m)^\{" + re.escape(dic) + r"(_descr|_descr_short)?\}[^\r\n]*\r?\n", "", t_)
        for p in glob.glob(os.path.join(D, "ui", "units", "*", "#" + dic + ".tga")) + \
                glob.glob(os.path.join(D, "ui", "unit_info", "*", dic + "_info.tga")):
            moved.append((p, None))
    for u, (_f, _t, name) in GIVE.items():
        if name:
            dic = get(blk(u), "dictionary").split(";")[0].strip()
            pat = re.compile(r"(?m)^(\{" + re.escape(dic) + r"\})([^\r\n]*)")
            assert pat.search(t_), dic
            t_ = pat.sub(lambda m: m.group(1) + name, t_, count=1)
            notes.append(f"name {u}: {name}")
    text["txt"] = t_
    notes.append(f"text: {len(dead)} deleted units' entries dropped")
    for u, facs in owners.items():
        dic = get(blk(u), "dictionary").split(";")[0].strip()
        for sub, fn in (("units", "#" + dic + ".tga"), ("unit_info", dic + "_info.tga")):
            found = {}
            for p in glob.glob(os.path.join(D, "ui", sub, "*", "*.tga")):
                if os.path.basename(p).lower() == fn.lower():
                    found[os.path.basename(os.path.dirname(p))] = p
            for f in facs:
                if f == "slave" or f in found:
                    continue
                src = next((found[s] for s in ("mercs", "slave") if s in found), None) or \
                    next(iter(found.values()), None)
                if src:
                    moved.append((src, os.path.join(D, "ui", sub, f, os.path.basename(src))))
                else:
                    notes.append(f"  NO {sub} card for {u} anywhere")
    notes.append(f"cards: {sum(1 for _s, d_ in moved if d_ is None)} to the backup, "
                 f"{sum(1 for _s, d_ in moved if d_)} copied into faction folders")

    # ---------------- unit_upgrade_data.nut: family / next / cost / tier / gate as the template ----------------
    upg = open(UPG, "rb").read().decode("utf-8")
    ul = upg.splitlines(keepends=True)
    sec, out, nadd = None, [], 0
    present = {}
    for ln in ul:
        m = re.match(r"^  (\w+) = \{", ln)
        if m:
            sec = m.group(1)
        m = re.match(r'^\s*"([^"]+)" : ', ln)
        if m and sec:
            present.setdefault(sec, set()).add(m.group(1))
    sec = None
    for ln in ul:
        m = re.match(r"^  (\w+) = \{", ln)
        if m:
            sec = m.group(1)
        out.append(ln)
        m = re.match(r'^(\s*)"([^"]+)" : (.*?)(\r?\n)$', ln)
        if not (m and sec):
            continue
        for u, (fac, tpl, _n) in GIVE.items():
            if m.group(2) != tpl or u in present.get(sec, ()):
                continue
            val = m.group(3)
            if sec == "next":
                if TIER_N.get(tiers.get(tpl), 0) > TIER_N.get(tiers.get(u), 0):
                    val = f'"{tpl}"'
            elif sec == "cost":
                val = get(blk(u), "stat_cost").split(",")[1].strip()
            elif sec == "tier":
                val = f'"{tiers.get(u)}"'
            out.append(f'{m.group(1)}"{u}" : {val}{m.group(4)}')
            present.setdefault(sec, set()).add(u)
            nadd += 1
    upg_new = "".join(out)
    notes.append(f"unit_upgrade_data.nut: {nadd} entries added")

    # ---------------- script data (.nut): deleted units out, take-overs renamed ----------------
    nuts = {}
    for p in glob.glob(os.path.join(NUT, "**", "*.nut"), recursive=True):
        body = upg_new if os.path.samefile(p, UPG) else open(p, "rb").read().decode("utf-8")
        nb, per = body, {}
        for d_, new in TAKE_OVER.items():
            if '"' + new + '"' not in nb:
                nb, n = re.subn(re.escape('"' + d_ + '"'), '"' + new + '"', nb)
                if n:
                    per[d_ + " -> " + new] = n
        for d_ in DELETE:
            nb, n = strip_unit(nb, d_)
            if n:
                per[d_] = n
        if nb != open(p, "rb").read().decode("utf-8"):
            nuts[p] = nb
            if per:
                notes.append(f"  {os.path.relpath(p, SS)}: " + ", ".join(f"{k} x{v}" for k, v in per.items()))

    # ---------------- gate ----------------
    text["edu"] = edu
    strip_c = lambda s: re.sub(r"(?m);[^\n]*", "", s)
    sm_t = open(os.path.join(D, "descr_sm_factions.txt"), encoding="latin-1").read()
    bad = []
    for d_ in DELETE:
        pat = re.compile(r"(?<![A-Za-z0-9_ ])" + re.escape(d_) + r"(?![A-Za-z0-9_ ])")
        for k in ("edb", "strat", "cs", "garrisons"):
            if pat.search(strip_c(text[k])):
                bad.append((d_, k))
        for nm_, tt in (("descr_mercenaries", merc_new), ("descr_sm_factions", sm_t)):
            if pat.search(strip_c(tt)):
                bad.append((d_, nm_))
        if re.search(r"(?m)^\s*unit\s+" + re.escape(d_) + r"\s*$", rebels_t):
            bad.append((d_, "descr_rebel_factions"))
        if d_ in blocks(edu):
            bad.append((d_, "edu"))
        if any(r["unit"] == d_ for r in store):
            bad.append((d_, "keep store"))
        for p in glob.glob(os.path.join(NUT, "**", "*.nut"), recursive=True):
            body = nuts.get(p) or open(p, "rb").read().decode("utf-8")
            if ('"' + d_ + '"') in body:
                bad.append((d_, os.path.relpath(p, SS)))
    for u in GIVE:
        if not re.search(r'recruit_pool\s+"' + re.escape(u) + '"', text["edb"]):
            bad.append((u, "no recruit line"))
    print("\n".join(notes))
    if bad:
        print("ABORT - problems:", bad)
        sys.exit(1)
    if not apply:
        print("dry run - nothing written")
        return
    os.makedirs(BK, exist_ok=True)

    def keep(p):
        dst = os.path.join(BK, os.path.relpath(p, SS))
        if not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(p, dst)

    def write(p, data, enc):
        with open(p + ".tmp", "wb") as f:
            f.write(data.encode(enc))
        os.replace(p + ".tmp", p)
    for k, (p, enc) in FILES.items():
        keep(p)
    for p in [rebels_p, merc_p, STORE] + list(nuts):
        keep(p)
    for k, (p, enc) in FILES.items():
        write(p, text[k], enc)
    write(rebels_p, rebels_t, "latin-1")
    write(merc_p, merc_new, "latin-1")
    sb = FILES["txt"][0] + ".strings.bin"
    if os.path.exists(sb):
        os.remove(sb)
    with open(STORE + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(store, f, indent=indent)
    os.replace(STORE + ".tmp", STORE)
    for p, body in nuts.items():
        write(p, body, "utf-8")
    for src_p, dst in moved:
        if dst:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src_p, dst)
            with open(os.path.join(BK, "created.txt"), "a", encoding="utf-8") as f:
                f.write(dst + "\n")
        else:
            keep(src_p)
            os.remove(src_p)
    print("written; backup in", BK)
    print("next: python -m tier_rebalance.apply edb --apply; python rebuild_boon_data.py --apply; "
          "python gen_recruit_filter.py --apply; python check_campaign_units.py")


if __name__ == "__main__":
    main("--apply" in sys.argv)
