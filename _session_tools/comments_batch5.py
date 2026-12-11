"""Viewer-comment batch 5 (user's comments.json + to-delete marks, 2026-12-08). Data side; the same-model marks were
applied before it by the toolkit (gather.py --apply-same), meshes/textures come from comments_models5.py.
Dry run by default; --apply writes.

  * DELETE the units marked to delete, plus (comments "shouldn't be in this faction" / "imperium doesn't get these"):
    the four Uruk copies of Harad/Rhun/rebel units (Corsairs/Easterling Clansmen/Harad Archers/Southron Spearmen
    "Mercs2"), the two chaos units of the Uruks (Hell has its own) and Imperium's "Knights of Origo".
    Army slots, spawn scripts and start garrisons get a same-role unit of the slot's faction.
  * Ondonti Warg Avengers (deleted) was Ondonti's only general unit: Blackshield Warg-Riders take its look
    (comment "use me_orc_avenger_warg instead") and the general_unit role.
  * Moves: Noldor Kinslayers -> Galadhrim ("Galadhrim Elite Greatswords"); Rhudaur Black Hammerguard / Pikeguard ->
    Ondonti; Dunland Chieftain's Guard leaves the Yrch (dunland, slave).
  * Base <-> upgrade look swapped: Altishar Labourers, Dunland Chieftain's Guard.
  * "shouldn't use undead/demon stuff": Uruk Shrine Knights (one sword, soldier line on the Black Numenorean, nazgul
    horse, no undead officers), Black Uruk Warg-Riders (no undead officers), Black Uruks (Uruk captains).
  * Names: Dale Professional Axemen -> Swordsmen (they carry swords; the old Swordsmen are deleted), Europa
    Swordsmen -> Axemen.
  * Animations (modeldb skeleton rows): see SKEL.
Backup: SS6.3/_backup_comments5_2026-12-08 (+ created.txt, moved cards). usage: python comments_batch5.py [--apply]
"""
import glob
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from adunaim_batch import (FILES, rd, blocks, get, set_line, set_officers, officers,  # noqa: E402
                           set_models, D, CAMP, SS, parse, emit)
from ep_common import score  # noqa: E402

BK = os.path.join(SS, "_backup_comments5_2026-12-08")
TK = os.path.join(os.path.dirname(SS), "Medieval2-GUI-Toolkit", "config")
STORE = os.path.join(HERE, "castle_keep_lines.json")
NUT = os.path.join(SS, "script")

DELETE_EXTRA = ["Corsairs Mercs2", "Easterling Clansmen Mercs2", "Harad Archers Mercs2", "Southron Spearmen Mercs2",
                "Knights of chaos of Slaanesh", "Warrior of chaos of Khorne", "Knights of Origo"]
# army slots: (faction or None for any, deleted type) -> replacement; everything else is picked by role (auto)
REPLACE = {
    (None, "me_warg_avengers"): "me_blackshield_warg_riders",
    ("slave", "Corsairs Mercs2"): "Corsairs Mercs", ("slave", "Harad Archers Mercs2"): "Harad Archers Mercs",
    ("slave", "Southron Spearmen Mercs2"): "Southron Spearmen Mercs",
    ("slave", "Easterling Clansmen Mercs2"): "Easterling Clansmen Mercs",
    (None, "Swordsmen"): "Dalesmen",
    ("uruks", "Harad Archers Mercs2"): "Uruk Archers", ("uruks", "Warrior of chaos of Khorne"): "Dismounted Numenorians",
}
SWAP = ["Dwarven Labourers", "me_guard_of_the_hand"]
# type -> (old faction, new faction, template unit whose recruit lines of the new faction it copies, officers, name)
MOVE = {
    "me_alqualonde_accursed": ("noldor", "galadhrim", "Silvan Heavy Swordsmen",
                               ["lorien_captain_early_flag", "lorien_captain"], "Galadhrim Elite Greatswords"),
    "me_black_hammerguard_of_angmar": ("rhudaur", "ondonti", "me_pale_uruks",
                                       ["angmar_captain_early_flag", "orcsmm_captain"], "Ondonti Black Hammerguard"),
    "me_black_pikeguard_of_angmar": ("rhudaur", "ondonti", "me_pale_uruks_spears",
                                     ["angmar_captain_early_flag", "orcsmm_captain"], "Ondonti Black Pikeguard"),
}
RENAME = {"Dalesmen": "Dale Professional Swordsmen", "Europa Swordsmen": "Axemen"}
DMG = {"Dalesmen": ("slashing", "sword"), "Europa Swordsmen": ("slashing", "axe")}   # stat_pri fields 7/8
SWORD = ("none", "MTW2_Swordsman", "", ["MTW2_Sword_Primary", "fs_test_shield"], [])
PIKE = ("none", "MTW2_Pike", "", ["MTW2_Pike_primary"], [])
HR_SWORD = ("horse", "MTW2_HR_Sword", "", ["MTW2_Sword_Primary", "fs_test_shield"], [])
# modeldb entry -> its one mount row (type, primary skeleton, secondary skeleton, primary attach, secondary attach)
SKEL = {
    "me_eriador_sword_unupg": SWORD,                       # Arnor Infantry: sword + shield mesh on a pike skeleton
    "me_orthanc_axe_guard": ("none", "MTW2_2H_Axe", "", ["MTW2_2H_Axe_primary"], []),      # crossbow skeleton
    "me_amanyar_pikes": PIKE, "me_amanyar_pikes_upg": PIKE,                                # bow skeleton
    "me_himring_lancers": ("horse", "MTW2_HR_Spear", "MTW2_HR_Sword", ["MTW2_HR_spear_Primary", "fs_test_shield"],
                           ["MTW2_Sword_Primary", "fs_test_shield"]),                       # rider on a foot skeleton
    "me_sentinels_feanor": PIKE, "me_sentinels_feanor_silver": PIKE, "me_sentinels_feanor_gold": PIKE,
    "me_quendi_hrsword": HR_SWORD, "me_quendi_hrsword_upg": HR_SWORD, "me_quendi_hrsword_upg2": HR_SWORD,
}
BOW_FROM = ("me_wolfaxe", ["me_gundabad_pale_uruk_bow_new", "me_gundabad_pale_uruk_bow_new2",
                           "me_gundabad_pale_uruk_bow_new3"])   # Pale Orc Archers: bow meshes on a sword skeleton
notes, created, moved = [], [], []


def strip_unit(body, name):
    """Take one unit type out of a generated .nut data file. Returns (new body, number of places)."""
    q = re.escape('"' + name + '"')
    n_all = 0
    for pat, rep in (
            (r"\{ n = " + q + r"[^{}\n]*\},[ \t]?", ""), (r",[ \t]?\{ n = " + q + r"[^{}\n]*\}", ""),
            (r"(?m)^[ \t]*\{[^\n]*\bunit = " + q + r"[^\n]*\n", ""),
            (r",([ \t]*\r?\n)[ \t]*" + q + r"[ \t]*\r?\n", r"\1"), (r"(?m)^[ \t]*" + q + r",?[ \t]*\r?\n", ""),
            (r"(?m)^[ \t]*\[" + q + r"\][ \t]*=[^\n]*\n", ""),
            (r"(?m)^[ \t]*" + q + r"[ \t]*[:=][^\n]*\n", ""),
            (r"(?m)^[ \t]*\"[^\"\n]+\"[ \t]*:[ \t]*" + q + r"[ \t]*,?[ \t]*\r?\n", ""),
            (q + r",[ \t]?", ""), (r",[ \t]?" + q, ""), (r"\[" + q + r"\]", "[]")):
        body, n = re.subn(pat, rep, body)
        n_all += n
    return body, n_all


def main(apply):
    text = {k: rd(k) for k in FILES}
    edu = text["edu"]
    old_edu = edu
    B0 = blocks(edu)
    marked = json.load(open(os.path.join(TK, "to_delete.json"), encoding="utf-8"))["to_delete"]
    DELETE = [m["type"] for m in marked if m["source"] == "SS6.3" and m["type"] in B0]
    gone = [m["type"] for m in marked if m["source"] == "SS6.3" and m["type"] not in B0]
    DELETE += [t for t in DELETE_EXTRA if t in B0 and t not in DELETE]
    notes.append(f"marked but already gone from the EDU: {gone}")
    need = set(DELETE) | set(SWAP) | set(MOVE) | set(RENAME) | {v[2] for v in MOVE.values()} | {
        "me_blackshield_warg_riders", "Grail knights me", "me_black_uruk_warg_riders", "Vampire skeleton me",
        "me_pale_uruks_archers", "Black Numenorians"}
    miss = sorted(t for t in need if t not in B0)
    assert not miss, f"EDU types missing: {miss}"

    def blk(t):
        s, e = blocks(edu)[t]
        return edu[s:e]

    def put(t, nb):
        nonlocal edu
        s, e = blocks(edu)[t]
        edu = edu[:s] + nb + edu[e:]

    def own(t):
        return [o.strip() for o in get(blk(t), "ownership").split(",") if o.strip()]

    # ---------------- modeldb ----------------
    mdb_t = text["mdb"]
    count, _c, entries = parse(mdb_t)
    E = {}
    for e in entries:
        E.setdefault(e["name"].lower(), e)
    touched = set()

    def set_mount(name, row):
        e = E[name.lower()]
        assert len(e["mounts"]) == 1, (name, e["mounts"])
        new = {"type": row[0], "pskel": row[1], "sskel": row[2], "pri": list(row[3]), "sec": list(row[4])}
        if e["mounts"][0] != new:
            notes.append(f"  skeleton {name}: {e['mounts'][0]['type']}/{e['mounts'][0]['pskel']}/"
                         f"{e['mounts'][0]['sskel'] or '-'} -> {row[0]}/{row[1]}/{row[2] or '-'}")
            e["mounts"][0] = new
            touched.add(name.lower())

    for name, row in SKEL.items():
        set_mount(name, row)
    src = E[BOW_FROM[0]]["mounts"][0]
    for name in BOW_FROM[1]:
        if name.lower() in E:
            set_mount(name, (src["type"], src["pskel"], src["sskel"], src["pri"], src["sec"]))
    for t, (old, new, _tpl, offs, _n) in MOVE.items():       # every look and officer needs the new faction's rows
        ms = [get(blk(t), "soldier").split(",")[0].strip()] + [x.strip() for x in get(blk(t), "armour_ug_models").split(",")]
        for mdl in list(dict.fromkeys(ms)) + offs:
            e = E[mdl.lower()]
            for key in ("tex", "att"):
                if e[key] and not any(r[0] == new for r in e[key]):
                    row = next((r for r in e[key] if r[0] == old), e[key][0])
                    e[key].append((new,) + tuple(row[1:]))
                    touched.add(mdl.lower())
                    notes.append(f"  modeldb {mdl}: +{new} {key} row")

    # ---------------- EDU ----------------
    for t in DELETE:
        put(t, "")
    notes.append(f"EDU: deleted {len(DELETE)} units: {DELETE}")
    for t in SWAP:
        b = blk(t)
        ms = [x.strip() for x in get(b, "armour_ug_models").split(",") if x.strip()]
        base, upg = ms[0], next(x for x in ms if x != ms[0])
        new = [upg if x == base else base if x == upg else x for x in ms]
        put(t, set_models(b, new))
        notes.append(f"swap {t}: {ms} -> {new}")
    b = set_line(blk("me_guard_of_the_hand"), "ownership", "dunland, slave")
    put("me_guard_of_the_hand", b)
    # Blackshield Warg-Riders = the avenger look + Ondonti's general unit
    b = blk("me_blackshield_warg_riders")
    b = set_models(b, ["me_orc_avenger_warg"])
    if "general_unit" not in get(b, "attributes"):
        b = set_line(b, "attributes", get(b, "attributes") + ", general_unit")
    put("me_blackshield_warg_riders", b)
    notes.append(f"me_blackshield_warg_riders: {get(b, 'armour_ug_models')} | {get(b, 'attributes')}")
    # Uruk Shrine Knights: the Black Numenorean look carries one sword and has no lance skeleton
    b = blk("Grail knights me")
    sec, sec_attr = get(b, "stat_sec"), get(b, "stat_sec_attr")
    p = [x.strip() for x in sec.split(",")]
    p[1] = get(blk("Black Numenorians"), "stat_pri").split(",")[1].strip()        # charge of the same riders' unit
    b = set_line(b, "stat_pri", ", ".join(p))
    b = set_line(b, "stat_pri_attr", sec_attr)
    b = set_line(b, "stat_sec", "0, 0, no, 0, 0, no, melee_simple, blunt, none, 0, 1")
    b = set_line(b, "stat_sec_attr", "no")
    b = set_line(b, "mount", get(blk("Black Numenorians"), "mount"))
    b = set_officers(b, [])
    b = set_models(b, ["me_black_numenorians_upg"])
    put("Grail knights me", b)
    notes.append(f"Grail knights me: pri {get(b, 'stat_pri')} | mount {get(b, 'mount')} | soldier {get(b, 'soldier')}")
    put("me_black_uruk_warg_riders", set_officers(blk("me_black_uruk_warg_riders"), []))
    put("Vampire skeleton me", set_officers(blk("Vampire skeleton me"), ["mordor_captain_early_flag", "mordor_captain"]))
    b = blk("me_pale_uruks_archers")
    first = get(b, "armour_ug_models").split(",")[0].strip()
    put("me_pale_uruks_archers", re.sub(r"(?m)^(soldier[ \t]+)([^,\r\n]+)", lambda m: m.group(1) + first, b, count=1))
    notes.append(f"me_pale_uruks_archers: soldier -> {first}")
    for t, (old, new, _tpl, offs, _n) in MOVE.items():
        b = blk(t)
        b = set_line(b, "ownership", ", ".join(dict.fromkeys(new if o == old else o for o in own(t))))
        b = set_officers(b, offs)
        put(t, b)
        notes.append(f"move {t}: ownership {get(b, 'ownership')}, officers {officers(b)}")
    for t, (dmg, snd) in DMG.items():
        b = blk(t)
        p = [x.strip() for x in get(b, "stat_pri").split(",")]
        p[7], p[8] = dmg, snd
        put(t, set_line(b, "stat_pri", ", ".join(p)))

    # ---------------- EDB ----------------
    lines = text["edb"].splitlines(keepends=True)
    info = []
    for ln in lines:
        mp = re.match(r'\s*recruit_pool\s+"([^"]+)"', ln)
        fm = re.search(r"factions\s*\{([^}]*)\}", ln) if mp else None
        info.append((mp.group(1) if mp else None, [f.strip() for f in fm.group(1).split(",") if f.strip()] if fm else []))
    drop, insert_after = set(), {}
    for t, (old, new, tpl, _o, _n) in MOVE.items():
        d0 = [i for i, (u, fs) in enumerate(info) if u == t]
        assert all(info[i][1] == [old] for i in d0), (t, {tuple(info[i][1]) for i in d0})
        drop.update(d0)
        src_i = [i for i, (u, fs) in enumerate(info) if u == tpl and fs == [new]]
        assert src_i, (t, tpl)
        for i in src_i:
            insert_after.setdefault(i, []).append(lines[i].replace(f'"{tpl}"', f'"{t}"'))
        notes.append(f"EDB move {t}: {len(d0)} {old} lines -> {len(src_i)} {new} lines (as {tpl})")
    yr = [i for i, (u, fs) in enumerate(info) if u == "me_guard_of_the_hand" and "yrch" in fs]
    assert not yr, yr
    out, ndel = [], 0
    for i, ln in enumerate(lines):
        if info[i][0] in DELETE:
            ndel += 1
        elif i not in drop:
            out.append(ln)
        out.extend(insert_after.get(i, []))
    text["edb"] = "".join(out)
    notes.append(f"EDB: {ndel} lines of deleted units dropped")

    # ---------------- Keep store ----------------
    raw = open(STORE, encoding="utf-8").read()
    store = json.loads(raw)
    n0 = len(store)
    store = [r for r in store if r["unit"] not in DELETE]
    notes.append(f"castle_keep_lines.json: {n0} -> {len(store)} lines")
    indent = 1 if raw.startswith("[\n {") else 0

    # ---------------- armies ----------------
    B = blocks(edu)
    recruit = {}
    for ln in text["edb"].splitlines():
        m = re.match(r'\s*recruit_pool\s+"([^"]+)".*factions\s*\{([^}]*)\}', ln)
        if m:
            for f in [x.strip() for x in m.group(2).split(",")]:
                recruit.setdefault(f, set()).add(m.group(1))

    def bown(t):
        return [o.strip() for o in get(edu[B[t][0]:B[t][1]], "ownership").split(",")]

    def sc(b):
        return score({"atk": int(get(b, "stat_pri").split(",")[0]), "chg": int(get(b, "stat_pri").split(",")[1]),
                      "arm": int(get(b, "stat_pri_armour").split(",")[0]), "dfn": int(get(b, "stat_pri_armour").split(",")[1]),
                      "mor": int(get(b, "stat_mental").split(",")[0])})
    auto_cache, auto_log = {}, []

    def auto(fac, t):
        if (fac, t) in auto_cache:
            return auto_cache[(fac, t)]
        ob = old_edu[B0[t][0]:B0[t][1]]
        cat, cls, s0 = get(ob, "category"), get(ob, "class"), sc(ob)
        o_own = {o.strip() for o in get(ob, "ownership").split(",")} - {"slave", "merc", "commonwealth", fac}
        w = t.split()
        best_ = None
        for c in B:
            if fac not in bown(c) or (fac != "slave" and c not in recruit.get(fac, set())):
                continue
            cb = edu[B[c][0]:B[c][1]]
            if get(cb, "category") != cat or "general_unit" in get(cb, "attributes"):
                continue
            try:
                k = (fac == "slave" and not (o_own & set(bown(c))), c.split()[0] != w[0], get(cb, "class") != cls,
                     c.split()[-1] != w[-1], abs(sc(cb) - s0))
            except ValueError:
                continue
            if best_ is None or k < best_[0]:
                best_ = (k, c)
        auto_cache[(fac, t)] = best_[1] if best_ else None
        auto_log.append(f"{fac}: {t} -> {auto_cache[(fac, t)]}")
        return auto_cache[(fac, t)]

    def swap_for(fac, name):
        if name not in DELETE:
            return None
        r = REPLACE.get((fac, name)) or REPLACE.get((None, name))
        if r:
            auto_log.append(f"{fac}: {name} -> {r} (fixed)")
            return r
        return auto(fac or "slave", name)

    for k, fac_re in (("strat", r"^faction\s+(\w+)"), ("cs", r"^\s*faction\s+(\w+)")):
        res, fac, n = [], None, 0
        for ln in text[k].splitlines(keepends=True):
            mf = re.match(fac_re, ln)
            if mf:
                fac = mf.group(1).rstrip(",")
            mu = re.match(r"(\s*unit\s+)(.+?)(\s+exp\b.*)", ln, re.S)
            if mu:
                new = swap_for(fac, mu.group(2).strip())
                if new:
                    ln = mu.group(1) + new + mu.group(3)
                    n += 1
            res.append(ln)
        text[k] = "".join(res)
        notes.append(f"{k}: {n} unit slots swapped")
    label, cur = {}, None
    for l in open(os.path.join(D, "world", "maps", "base", "descr_regions.txt"), encoding="latin-1"):
        s = l.rstrip("\r\n")
        if not s.strip() or s.lstrip().startswith(";"):
            continue
        if not s[0].isspace():
            cur = s.strip()
        elif cur and cur not in label and not s.strip().startswith("legion:"):
            label[cur] = s.split(";")[0].strip()
    owner, fac = {}, None
    for l in text["strat"].splitlines():
        mf = re.match(r"^faction\s+(\w+)", l)
        if mf:
            fac = mf.group(1).rstrip(",")
        mr = re.match(r"^\s+region\s+(\S+)", l)
        if mr and mr.group(1) in label:
            owner[label[mr.group(1)]] = fac
    g = json.loads(text["garrisons"])
    gn = 0
    for k2, v in g.items():
        if isinstance(v, list):
            nv = []
            for u in v:
                new = swap_for(owner.get(k2) or "slave", u)
                gn += bool(new)
                nv.append(new or u)
            g[k2] = nv
    text["garrisons"] = json.dumps(g, indent=1, ensure_ascii=False)
    notes.append(f"start_garrison_overrides: {gn} entries swapped")
    notes.append("replacements: " + "; ".join(sorted(set(auto_log))))
    if any(x.endswith("-> None") for x in auto_log):
        print("\n".join(notes))
        print("ABORT - no replacement found")
        sys.exit(1)

    # ---------------- rebels ----------------
    rebels_p = os.path.join(D, "descr_rebel_factions.txt")
    rl = open(rebels_p, "rb").read().decode("latin-1").splitlines(keepends=True)
    kept, nr = [], 0
    for ln in rl:
        m = re.match(r"(\s*unit\s+)(.+?)(\s*)$", ln, re.S)
        if m and m.group(2).strip() in DELETE:
            nr += 1
            r = REPLACE.get(("slave", m.group(2).strip()))
            if r:
                kept.append(m.group(1) + r + m.group(3))
            continue
        kept.append(ln)
    rebels_t = "".join(kept)
    notes.append(f"descr_rebel_factions: {nr} lines of deleted units replaced/dropped")

    # ---------------- text + cards ----------------
    t_ = text["txt"]
    nl = "\r\n" if "\r\n" in t_ else "\n"
    alive = {get(edu[s:e], "dictionary").split(";")[0].strip().lower() for s, e in B.values()}
    dead = []
    for ty in DELETE:
        dic = get(old_edu[B0[ty][0]:B0[ty][1]], "dictionary").split(";")[0].strip()
        if dic.lower() in alive:
            notes.append(f"  text/cards of {ty} kept: dictionary {dic} is still used")
            continue
        dead.append(dic)
        t_, n = re.subn(r"(?m)^\{" + re.escape(dic) + r"(_descr|_descr_short)?\}[^\r\n]*\r?\n", "", t_)
        for p in glob.glob(os.path.join(D, "ui", "units", "*", "#" + dic + ".tga")) + \
                glob.glob(os.path.join(D, "ui", "unit_info", "*", dic + "_info.tga")):
            moved.append((p, None))
    names = dict(RENAME)
    names.update({ty: v[4] for ty, v in MOVE.items()})
    for ty, name in names.items():
        dic = get(edu[B[ty][0]:B[ty][1]], "dictionary").split(";")[0].strip()
        pat = re.compile(r"(?m)^(\{" + re.escape(dic) + r"\})([^\r\n]*)")
        if pat.search(t_):
            t_ = pat.sub(lambda m: m.group(1) + name, t_, count=1)
        else:
            t_ = t_.rstrip("\r\n") + nl + "{" + dic + "}" + name + nl
    text["txt"] = t_
    notes.append(f"text: {len(dead)} units' entries dropped, {len(names)} names set")
    for ty, (old, new, _tpl, _o, _n) in MOVE.items():
        dic = get(edu[B[ty][0]:B[ty][1]], "dictionary").split(";")[0].strip()
        for sub, fn in (("units", "#" + dic + ".tga"), ("unit_info", dic + "_info.tga")):
            srcd = os.path.join(D, "ui", sub, old)
            src = next((os.path.join(srcd, f) for f in os.listdir(srcd) if f.lower() == fn.lower()), None) if os.path.isdir(srcd) else None
            dst = os.path.join(D, "ui", sub, new, fn)
            if src and not os.path.exists(dst):
                moved.append((src, dst))
            elif not src:
                notes.append(f"  no {sub} card of {ty} under {old}")
    notes.append(f"cards: {sum(1 for _s, d_ in moved if d_ is None)} to the backup, {sum(1 for _s, d_ in moved if d_)} to a new faction folder")

    # ---------------- script data (.nut) ----------------
    nuts = {}
    for p in glob.glob(os.path.join(NUT, "**", "*.nut"), recursive=True):
        body = open(p, "rb").read().decode("utf-8")
        nb, per = body, {}
        for d_ in DELETE:
            nb, n = strip_unit(nb, d_)
            if n:
                per[d_] = n
        if nb != body:
            nuts[p] = nb
            notes.append(f"  {os.path.relpath(p, SS)}: " + ", ".join(f"{k} x{v}" for k, v in per.items()))

    # ---------------- modeldb text ----------------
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

    # ---------------- gate ----------------
    strip_c = lambda s: re.sub(r"(?m);[^\n]*", "", s)
    merc_t = open(os.path.join(CAMP, "descr_mercenaries.txt"), encoding="latin-1").read()
    sm_t = open(os.path.join(D, "descr_sm_factions.txt"), encoding="latin-1").read()
    bad = []
    for d_ in DELETE:
        pat = re.compile(r"(?<![A-Za-z0-9_ ])" + re.escape(d_) + r"(?![A-Za-z0-9_ ])")
        for k in ("edb", "strat", "cs", "garrisons"):
            if pat.search(strip_c(text[k])):
                bad.append((d_, k))
        for nm, tt in (("descr_mercenaries", merc_t), ("descr_sm_factions", sm_t)):
            if pat.search(strip_c(tt)):
                bad.append((d_, nm))
        if re.search(r"(?m)^\s*unit\s+" + re.escape(d_) + r"\s*$", rebels_t):
            bad.append((d_, "descr_rebel_factions"))
        if d_ in blocks(edu):
            bad.append((d_, "edu"))
        if any(r["unit"] == d_ for r in store):
            bad.append((d_, "keep store"))
        for p in glob.glob(os.path.join(NUT, "**", "*.nut"), recursive=True):
            body = nuts.get(p)
            if body is None:
                body = open(p, "rb").read().decode("utf-8")
            if ('"' + d_ + '"') in body:
                bad.append((d_, os.path.relpath(p, SS)))
    text["edu"] = edu
    print("\n".join(notes))
    if bad:
        print("ABORT - deleted units still named:", bad)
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
    for k, (p, enc) in FILES.items():
        keep(p)
    for p in [rebels_p, STORE] + list(nuts):
        keep(p)
    for k, (p, enc) in FILES.items():
        tmp = p + ".tmp"
        with open(tmp, "wb") as f:
            f.write(text[k].encode(enc))
        os.replace(tmp, p)
    with open(rebels_p + ".tmp", "wb") as f:
        f.write(rebels_t.encode("latin-1"))
    os.replace(rebels_p + ".tmp", rebels_p)
    sb = FILES["txt"][0] + ".strings.bin"
    if os.path.exists(sb):
        os.remove(sb)
    with open(STORE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(store, f, indent=indent)
    os.replace(STORE + ".tmp", STORE)
    for p, body in nuts.items():
        with open(p + ".tmp", "wb") as f:
            f.write(body.encode("utf-8"))
        os.replace(p + ".tmp", p)
    for src_p, dst in moved:
        keep(src_p)
        if dst:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src_p, dst)
            with open(os.path.join(BK, "created.txt"), "a", encoding="utf-8") as f:
                f.write(dst + "\n")
        os.remove(src_p)
    print("written; backup in", BK)


if __name__ == "__main__":
    main("--apply" in sys.argv)
