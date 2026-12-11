"""Adunaim notes batch (user's viewer comments, 2026-12-02). Dry run by default; --apply writes.

  * DELETE 6 units (Rozadan Halberdiers -> its _swap version, and the 5 marked to delete); same-role swaps in
    start armies / spawn scripts / start garrisons.
  * Abrazanim Phalanx: Abrazanim pikes first, Umbar pikes as its upgrade, the broken last model gone.
  * Numenorean family (Shieldguard, Cohort, Marksmen, Vanguard, Alcarondas Legion, Naru n'Aru Sentinels, Pharazim
    Swordmasters) -> Gondor; Arulad Dragonriders -> Variags. Ownership, officers, recruit lines (faction + the
    faction's religion slot), cards, model textures; Adunaim armies that had them get same-role Adunaim units.
  * Militia / professional split for Rozadan Footmen, Rozadan Bowmen, Azrazair Crossbowmen: today's unit is the
    professional on its second model; a new militia clone on the first model (-20% attack/defence/armour, -3 morale,
    65% cost) on the same recruit lines and one building level earlier.
  * Ballista / Catapult / Trebuchet: Adunaim and Europa get their own units and crews (Gondor keeps the old ones).
    Adunaim crews (and the Adunaim Cannon crew) on me_azrazair_crossbowmen; Europa crews on a Europa
    men-at-arms mesh with the shield hidden.
  * Adunaim Armsmen on a new model: Nardubawib's upgrade model (me_abrazanim_marksmen) with the bow and quiver
    hidden and the arming sword promoted to the primary weapon.

Backups: SS6.3/_backup_adunaim_batch_2026-12-02 (files) + created.txt (new files, for removal).
usage: python adunaim_batch.py [--apply]
"""
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
D = os.path.join(SS, "data")
CAMP = os.path.join(D, "world", "maps", "campaign", "imperial_campaign")
BK = os.path.join(SS, "_backup_adunaim_batch_2026-12-02")
sys.path.insert(0, os.path.join(HERE, "unit_models"))
from modeldb import parse, emit  # noqa: E402
from m2mesh import Mesh  # noqa: E402

FILES = {
    "edu": (os.path.join(D, "export_descr_unit.txt"), "latin-1"),
    "edb": (os.path.join(D, "export_descr_buildings.txt"), "latin-1"),
    "strat": (os.path.join(CAMP, "descr_strat.txt"), "latin-1"),
    "cs": (os.path.join(CAMP, "campaign_script.txt"), "latin-1"),
    "garrisons": (os.path.join(HERE, "start_garrison_overrides.json"), "utf-8"),
    "txt": (os.path.join(D, "text", "export_units.txt"), "utf-16"),
    "mdb": (os.path.join(D, "unit_models", "battle_models.modeldb"), "latin-1"),
}
CUSTOM_REL = "unit_models/_Units/ss63_custom"

DELETE = {  # deleted type -> same-role replacement in armies
    "Rozadan Halberdiers": "me_rozadan_halberdiers_swap",
    "Hasharii Blades": "Adunaim Armsmen",
    "me_alcontaras_faithful": "Naru n'Aru Royal Knights",
    "me_azrazair_raiders_swap": "Azrazair Raiders",
    "me_melkor_s_executioners": "me_royal_legion_of_armenelos",
    "me_seafarers_of_nindamos": "Abrazanim Nardubawib",
}
MOVE = {  # new owner -> (types, religion slot its recruit lines use, adunaim-army replacement per type)
    "gondor": ("eneidain", {
        "me_numenorean_shieldguard": "me_abrazanim_narduzagar",
        "me_numenorean_cohort": "me_royal_legion_of_armenelos",
        "me_numenorean_marksmen": "Abrazanim Nardubawib",
        "me_numenorean_vanguard": "Naru n'Aru Royal Knights",
        "me_alcarondas_legion": "me_royal_legion_of_armenelos",
        "me_naru_n_aru_sentinels": "me_royal_legion_of_armenelos",
        "me_pharazim_swordmasters": "Adunaim Armsmen",
    }),
    "variags": ("rhun", {"Arulad Dragonriders": "Merchant Cavalry"}),
}
OFFICERS_FROM = {"gondor": "Gondor Ballista", "variags": None, "adunaim": "Adunaim Cannon", "europa": "Europa Levy Spearmen"}
OFFICERS_FIXED = {"gondor": ["banner_gondor", "gondor_officer", "gondor_banner_carrier"],
                  "variags": ["banner_rhun", "rhun_captain_early_flag", "rhun_captain"]}
PHALANX = ("me_abrazanim_narduzagar", "me_abrazanim_pikes", "me_umbar_pikes_divi_2")
TIERS = [  # professional (kept), militia type, militia display name
    ("Rozadan Footmen", "Belegaer Levy Footmen", "Belegaer Levy Footmen"),
    ("Rozadan Bowmen", "Belegaer Levy Bowmen", "Belegaer Levy Bowmen"),
    ("Azrazair Crossbowmen", "Corsair Levy Crossbowmen", "Corsair Levy Crossbowmen"),
]
SIEGE = {"Gondor Ballista": ("Ballista", "gondor_ballista_crew"),
         "Gondor Catapult": ("Catapult", "gondor_catapult_crew"),
         "Gondor Trebuchet": ("Trebuchet", "gondor_trebuchet_crew")}
SIEGE_FAC = {"adunaim": ("Adunaim", "me_azrazair_crossbowmen", False),     # prefix, crew donor, hide shields
             "europa": ("Europa", "eur_light_men_at_armn_sicily", True)}
CANNON = ("Adunaim Cannon", "adunaim_cannon_crew", "me_azrazair_crossbowmen", "adunaim_gun_crew")
ARMSMEN = ("Adunaim Armsmen", "me_adunaim_armsmen_sword", "me_abrazanim_marksmen")
SWORD_MOUNT = {"type": "None", "pskel": "MTW2_Non_Shield", "sskel": "", "pri": ["MTW2_Sword_Primary"], "sec": []}

notes, created = [], []


def rd(key):
    p, enc = FILES[key]
    return open(p, "rb").read().decode(enc)


def blocks(text):
    out = {}
    starts = [m.start() for m in re.finditer(r"(?m)^type[ \t]+", text)]
    for i, s in enumerate(starts):
        e = starts[i + 1] if i + 1 < len(starts) else len(text)
        name = re.match(r"type[ \t]+([^\r\n]*?)[ \t]*\r?$", text[s:text.index("\n", s) + 1].rstrip("\n")).group(1)
        out.setdefault(name, (s, e))
    return out


def get(block, key):
    m = re.search(r"(?m)^" + key + r"[ \t]+([^\r\n;]*)", block)
    return m.group(1).strip() if m else ""


def set_line(block, key, value):
    m = re.search(r"(?m)^(" + key + r"[ \t]+)([^\r\n]*)", block)
    assert m, key
    return block[:m.start(2)] + value + block[m.end(2):]


def set_models(block, models):
    if re.search(r"(?m)^armour_ug_models[ \t]", block):
        n = len([x for x in get(block, "armour_ug_levels").replace(",", " ").split()])
        if n != len(models):
            models = (models + [models[-1]] * n)[:n]
        block = set_line(block, "armour_ug_models", ", ".join(models))
    m = re.search(r"(?m)^(soldier[ \t]+)([^,\r\n]+)(,)", block)
    return block[:m.start(2)] + models[0] + block[m.end(2):]


def set_officers(block, offs):
    nl = "\r\n" if "\r\n" in block else "\n"
    block = re.sub(r"(?m)^officer[ \t]+[^\r\n]*\r?\n", "", block)
    m = re.search(r"(?m)^soldier[ \t]+[^\r\n]*\r?\n", block)
    return block[:m.end()] + "".join(f"officer          {o}{nl}" for o in offs) + block[m.end():]


def officers(block):
    return re.findall(r"(?m)^officer[ \t]+(\S+)", block)


def models_of(block):
    ms = [get(block, "soldier").split(",")[0].strip()]
    ms += [x.strip() for x in get(block, "armour_ug_models").split(",") if x.strip()]
    return [m for m in dict.fromkeys(ms) if m]


def scale(csv, idx, f, lo=1):
    parts = [p.strip() for p in csv.split(",")]
    for i in idx:
        try:
            parts[i] = str(max(lo, int(round(float(parts[i]) * f))))
        except ValueError:
            pass
    return ", ".join(parts)


def militia_stats(b):
    missile = get(b, "stat_pri").split(",")[2].strip() != "no"
    b = set_line(b, "stat_pri", scale(get(b, "stat_pri"), [0, 1], 0.8))
    if missile:                                    # missile units fight in melee with their secondary
        b = set_line(b, "stat_sec", scale(get(b, "stat_sec"), [0, 1], 0.8))
    b = set_line(b, "stat_pri_armour", scale(get(b, "stat_pri_armour"), [0, 1], 0.8))
    men = [p.strip() for p in get(b, "stat_mental").split(",")]
    men[0] = str(max(1, int(men[0]) - 3))
    b = set_line(b, "stat_mental", ", ".join(men))
    return set_line(b, "stat_cost", scale(get(b, "stat_cost"), [1, 2, 3, 4, 5, 7], 0.65))


def main(apply):
    text = {k: rd(k) for k in FILES}
    edu = text["edu"]

    def blk(t):
        s, e = blocks(edu)[t]
        return edu[s:e]

    def put(t, nb):
        nonlocal edu
        s, e = blocks(edu)[t]
        edu = edu[:s] + nb + edu[e:]

    def add_after(t, nb):
        nonlocal edu
        _s, e = blocks(edu)[t]
        assert nb.split("\n", 1)[0].split()[1:] and blocks(nb)
        new_type = list(blocks(nb))[0]
        assert new_type not in blocks(edu), f"{new_type} exists"
        edu = edu[:e] + nb + edu[e:]

    B0 = blocks(edu)
    for t in list(DELETE) + list(DELETE.values()) + [x for _f, (_r, m) in MOVE.items() for x in list(m) + list(m.values())] \
            + [p for p, _m, _n in TIERS] + list(SIEGE) + [CANNON[0], ARMSMEN[0], PHALANX[0]]:
        assert t in B0, f"EDU type missing: {t}"
    offs_for = {f: (OFFICERS_FIXED.get(f) or officers(edu[B0[OFFICERS_FROM[f]][0]:B0[OFFICERS_FROM[f]][1]]))
                for f in OFFICERS_FROM}

    # ---------------- modeldb ----------------
    mdb_t = text["mdb"]
    count, (c0, c1), entries = parse(mdb_t)
    E = {e["name"].lower(): e for e in entries}
    touched, new_entries = set(), []

    def ensure_fac(model, fac):
        e = E.get(model.lower())
        assert e, f"model missing: {model}"
        if any(f == fac for f, *_ in e["tex"]):
            return
        src_t = next(x for x in e["tex"] if x[1]); src_a = next((x for x in e["att"] if x[1]), e["att"][0] if e["att"] else None)
        e["tex"].append((fac,) + tuple(src_t[1:]))
        if src_a:
            e["att"].append((fac,) + tuple(src_a[1:]))
        touched.add(e["name"].lower())

    mount_txt = open(os.path.join(D, "descr_mount.txt"), encoding="latin-1").read()

    def mount_models(mount):
        m = re.search(r"(?ms)^type\s+" + re.escape(mount) + r"\s*(;[^\r\n]*)?\r?\n(.*?)(?=^type\s|\Z)", mount_txt)
        if not m:
            return []
        mm = re.search(r"(?m)^model\s+(\S+)", m.group(2))
        return [mm.group(1)] if mm else []

    def crew(name, donor, mount_from, facs, hide_shields):
        assert name.lower() not in E, f"{name} exists"
        se = E[donor.lower()]
        tex = next((x[1:] for x in se["tex"] if x[0] == facs[0]), se["tex"][0][1:])
        att = next((x[1:] for x in se["att"] if x[0] == facs[0]), se["att"][0][1:])
        lods = [tuple(x) for x in se["lods"]]
        if hide_shields:
            mp_ = os.path.join(D, *se["lods"][0][0].split("/")); m = Mesh(mp_)
            assert m.tobytes() == open(mp_, "rb").read(), f"mesh does not round-trip: {mp_}"
            hidden = 0
            for g in m.groups:
                if g.cat.lower().startswith("shield"):
                    v0 = g.tris[0][0]; g.cat = "no" + g.cat; g.tris = [(v0, v0, v0)]; hidden += 1
            rel = f"{CUSTOM_REL}/{name}_lod0.mesh"
            created.append((os.path.join(D, *rel.split("/")), m.tobytes()))
            lods = [(rel, 6400)]
            notes.append(f"  crew {name}: {donor} mesh with {hidden} shield groups hidden")
        mount = dict(E[mount_from.lower()]["mounts"][0]); mount["pri"] = list(mount["pri"]); mount["sec"] = list(mount["sec"])
        e = {"name": name, "flag": se["flag"], "lods": lods, "tex": [(f,) + tuple(tex) for f in facs],
             "att": [(f,) + tuple(att) for f in facs], "mounts": [mount], "torch": se["torch"]}
        new_entries.append(e); E[name.lower()] = e

    # ---------------- EDU ----------------
    # deletions
    for t in DELETE:
        put(t, "")
    notes.append(f"EDU: deleted {len(DELETE)} units: {', '.join(DELETE)}")

    # Phalanx
    b = blk(PHALANX[0])
    n = len(get(b, "armour_ug_levels").replace(",", " ").split())
    put(PHALANX[0], set_models(b, [PHALANX[1]] + [PHALANX[2]] * (n - 1)))
    notes.append(f"Abrazanim Phalanx: {PHALANX[1]} then {PHALANX[2]} (x{n - 1}); me_abrazanim_pikes_upg off the unit")

    # moves
    moved_models = []
    for fac, (_rel, types) in MOVE.items():
        for t in types:
            b = blk(t)
            own = [o.strip() for o in get(b, "ownership").split(",")]
            own = [fac if o == "adunaim" else o for o in own]
            b = set_line(b, "ownership", ", ".join(dict.fromkeys(own)))
            b = set_officers(b, offs_for[fac])
            put(t, b)
            ms = models_of(b) + offs_for[fac]
            mnt = get(b, "mount")
            if mnt:
                ms += mount_models(mnt)
            for m in ms:
                ensure_fac(m, fac); moved_models.append(m)
        notes.append(f"moved to {fac}: {', '.join(types)}")

    # tiers
    new_text = []   # (dict, source dict, name or None)
    for prof, mil, mil_name in TIERS:
        b = blk(prof)
        ms = [x.strip() for x in get(b, "armour_ug_models").split(",") if x.strip()]
        first, second = ms[0], next(x for x in ms if x.lower() != ms[0].lower())
        n = len(ms)
        put(prof, set_models(b, [second] * n))
        mb = set_models(b, [first] * n)
        mdict = mil.replace(" ", "_")
        mb = re.sub(r"(?m)^(type[ \t]+)[^\r\n]*", lambda x: x.group(1) + mil, mb, count=1)
        mb = re.sub(r"(?m)^(dictionary[ \t]+)[^\r\n]*", lambda x: x.group(1) + mdict, mb, count=1)
        mb = militia_stats(mb)
        add_after(prof, mb)
        new_text.append((mdict, get(b, "dictionary"), mil_name, "adunaim"))
        notes.append(f"tier: {prof} = professional on {second}; NEW {mil} = militia on {first} "
                     f"(pri {get(mb, 'stat_pri').split(',')[0]}, armour {get(mb, 'stat_pri_armour').split(',')[0]}, "
                     f"morale {get(mb, 'stat_mental').split(',')[0]}, cost {get(mb, 'stat_cost').split(',')[1].strip()})")

    # siege
    for fac, (prefix, donor, hide) in SIEGE_FAC.items():
        for st, (label, crew_from) in SIEGE.items():
            cname = f"{fac}_{label.lower()}_crew"
            crew(cname, donor, crew_from, [fac, "merc", "slave"], hide)
            b = blk(st)
            nt = f"{prefix} {label}"; nd = nt.replace(" ", "_")
            nb = re.sub(r"(?m)^(type[ \t]+)[^\r\n]*", lambda x: x.group(1) + nt, b, count=1)
            nb = re.sub(r"(?m)^(dictionary[ \t]+)[^\r\n]*", lambda x: x.group(1) + nd, nb, count=1)
            nb = set_line(nb, "ownership", fac)
            nb = set_models(nb, [cname])
            nb = set_officers(nb, offs_for[fac])
            add_after(st, nb)
            for m in offs_for[fac]:
                ensure_fac(m, fac)
            new_text.append((nd, get(b, "dictionary"), None, fac))
        notes.append(f"siege: {prefix} Ballista/Catapult/Trebuchet with crews on {donor}")
    for st in SIEGE:
        put(st, set_line(blk(st), "ownership", "gondor"))
    crew(CANNON[1], CANNON[2], CANNON[3], ["adunaim", "merc", "slave"], False)
    put(CANNON[0], set_models(blk(CANNON[0]), [CANNON[1]]))
    notes.append(f"Adunaim Cannon crew -> {CANNON[1]} (on {CANNON[2]})")

    # Armsmen model: marksmen mesh, bow + quiver hidden, sword promoted
    se = E[ARMSMEN[2].lower()]
    mp_ = os.path.join(D, *se["lods"][0][0].split("/")); m = Mesh(mp_)
    assert m.tobytes() == open(mp_, "rb").read(), f"mesh does not round-trip: {mp_}"
    did = []
    for g in m.groups:
        c = g.cat.lower()
        if c.startswith("primaryactive") or c.startswith("quiver"):
            v0 = g.tris[0][0]; did.append(f"hid {g.cat}/{g.name}"); g.cat = "no" + g.cat; g.tris = [(v0, v0, v0)]
    for g in m.groups:
        if g.cat.lower().startswith("secondaryactive"):
            did.append(f"{g.cat}/{g.name} -> primary"); g.cat = "primaryactive" + g.cat[len("secondaryactive"):]
    rel = f"{CUSTOM_REL}/{ARMSMEN[1]}_lod0.mesh"
    created.append((os.path.join(D, *rel.split("/")), m.tobytes()))
    e = {"name": ARMSMEN[1], "flag": se["flag"], "lods": [(rel, 6400)], "tex": [tuple(x) for x in se["tex"]],
         "att": [tuple(x) for x in se["att"]], "mounts": [dict(SWORD_MOUNT)], "torch": se["torch"]}
    new_entries.append(e); E[ARMSMEN[1].lower()] = e
    put(ARMSMEN[0], set_models(blk(ARMSMEN[0]), [ARMSMEN[1]]))
    notes.append(f"Armsmen model {ARMSMEN[1]}: {'; '.join(did)}")
    text["edu"] = edu

    # modeldb text: re-emit touched entries, append new ones
    parts, pos = [], 0
    for e in sorted((x for x in entries if x["name"].lower() in touched), key=lambda x: x["span"][0]):
        parts += [mdb_t[pos:e["span"][0]], emit(e).rstrip("\r\n") + " "]
        pos = e["span"][1]
    body = "".join(parts) + mdb_t[pos:]
    c2, (d0, d1), _ = parse(body)
    body = body[:d0] + str(c2 + len(new_entries)) + body[d1:]
    if not body.endswith("\r\n"):
        body += " \r\n"
    body += "".join(emit(x) for x in new_entries)
    c3, _, E3 = parse(body)
    assert c3 == count + len(new_entries) and len(E3) == len(entries) + len(new_entries), (c3, count, len(E3))
    text["mdb"] = body
    notes.append(f"modeldb: {len(new_entries)} new entries, {len(touched)} got faction textures ({', '.join(sorted(touched))})")

    # ---------------- EDB ----------------
    lines = text["edb"].splitlines(keepends=True)
    moved = {t: (fac, rel) for fac, (rel, types) in MOVE.items() for t in types}
    tier = {p: mil for p, mil, _ in TIERS}
    siege_new = {(st, fac): f"{SIEGE_FAC[fac][0]} {label}" for st, (label, _c) in SIEGE.items() for fac in SIEGE_FAC}
    out, building, levels, level_i, cap_at, first_prof = [], None, [], -1, {}, {}
    dropped = moved_n = siege_n = mil_n = 0
    for ln in lines:
        mb = re.match(r"\s*building\s+(\S+)", ln)
        if mb:
            building, levels, level_i = mb.group(1), [], -1
        ml = re.match(r"\s*levels\s+(.*)", ln)
        if ml and building:
            levels = ml.group(1).split()
        mh = re.match(r"\s+(\w+)\s+(city|castle)\b", ln)
        if mh and mh.group(1) in levels:
            level_i = levels.index(mh.group(1))
        if re.match(r"\s*\{\s*$", ln) and out and re.match(r"\s*capability\s*$", out[-1]) and building:
            cap_at[(building, level_i)] = len(out) + 1
        mp = re.match(r'(\s*recruit_pool\s+")([^"]+)(".*)', ln, re.S)
        if mp:
            name = mp.group(2)
            fm = re.search(r"factions\s*\{\s*([^}]*)\}", ln)
            facs = [f.strip() for f in fm.group(1).split(",") if f.strip()] if fm else []
            if name in DELETE:
                dropped += 1
                continue
            if name in moved and facs == ["adunaim"]:
                fac, rel = moved[name]
                ln = ln.replace("factions { adunaim, }", f"factions {{ {fac}, }}").replace("region_religion northmen", f"region_religion {rel}")
                moved_n += 1
            if name in SIEGE and len(facs) == 1 and (name, facs[0]) in siege_new:
                ln = mp.group(1) + siege_new[(name, facs[0])] + mp.group(3)
                siege_n += 1
            if name in tier:
                out.append(ln)
                out.append(mp.group(1) + tier[name] + mp.group(3))
                mil_n += 1
                first_prof.setdefault((building, name), (level_i, mp.group(1) + tier[name] + mp.group(3)))
                continue
        out.append(ln)
    early = 0
    for (bld, _name), (lv, line) in sorted(first_prof.items(), key=lambda kv: -cap_at.get((kv[0][0], kv[1][0] - 1), -1)):
        at = cap_at.get((bld, lv - 1))
        if lv > 0 and at is not None:
            out.insert(at, line)
            early += 1
    text["edb"] = "".join(out)
    notes.append(f"EDB: dropped {dropped} lines of deleted units; {moved_n} moved-unit lines re-factioned; "
                 f"{siege_n} siege lines -> Adunaim/Europa units; {mil_n} militia lines beside the professionals "
                 f"+ {early} one level earlier")

    # ---------------- armies ----------------
    adunaim_swap = {t: r for _f, (_rel, types) in MOVE.items() for t, r in types.items()}

    def swap_for(fac, name):
        if name in DELETE:
            return DELETE[name]
        if fac == "adunaim" and name in adunaim_swap:
            return adunaim_swap[name]
        if fac in SIEGE_FAC and name in SIEGE:
            return f"{SIEGE_FAC[fac][0]} {SIEGE[name][0]}"
        return None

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
                    ln = mu.group(1) + new + mu.group(3); n += 1
            res.append(ln)
        text[k] = "".join(res)
        notes.append(f"{k}: {n} unit slots swapped")
    # garrisons: settlement label -> owner (descr_regions province -> label; descr_strat region -> faction)
    label = {}
    cur = None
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
            fac = mf.group(1)
        mr = re.match(r"^\s+region\s+(\S+)", l)
        if mr and mr.group(1) in label:
            owner[label[mr.group(1)]] = fac
    g = json.loads(text["garrisons"]); gn = 0
    for k2, v in g.items():
        if isinstance(v, list):
            nv = []
            for u in v:
                new = swap_for(owner.get(k2), u)
                gn += bool(new); nv.append(new or u)
            g[k2] = nv
    text["garrisons"] = json.dumps(g, indent=1, ensure_ascii=False)
    notes.append(f"start_garrison_overrides: {gn} entries swapped")

    # ---------------- text ----------------
    t = text["txt"]
    nl = "\r\n" if "\r\n" in t else "\n"
    add = []
    for nd, sd, name, _fac in new_text:
        for suf in ("", "_descr", "_descr_short"):
            mm = re.search(r"(?m)^\{" + re.escape(sd) + suf + r"\}([^\r\n]*)", t)
            assert not re.search(r"(?m)^\{" + re.escape(nd) + suf + r"\}", t), nd
            val = (name if (suf == "" and name) else (mm.group(1) if mm else (name or nd)))
            add.append("{" + nd + suf + "}" + val)
    text["txt"] = t.rstrip("\r\n") + nl + nl.join(add) + nl
    notes.append(f"text: {len(add)} entries added")

    # ---------------- cards ----------------
    def card(folder_fac, dic, info):
        d = os.path.join(D, "ui", "unit_info" if info else "units", folder_fac)
        want = (dic + "_info.tga" if info else "#" + dic + ".tga").lower()
        if not os.path.isdir(d):
            return None
        return next((os.path.join(d, f) for f in os.listdir(d) if f.lower() == want), None)

    cards, missing = 0, []
    jobs = [(sfac, sd, fac, nd) for nd, sd, _n, fac in new_text for sfac in ([fac] if fac == "adunaim" else [fac, "adunaim"])]
    jobs += [("adunaim", get(blk(t2), "dictionary"), fac, get(blk(t2), "dictionary")) for fac, (_r, types) in MOVE.items() for t2 in types]
    done = set()
    for sfac, sd, fac, nd in jobs:
        for info in (False, True):
            if (fac, nd, info) in done or card(fac, nd, info):
                done.add((fac, nd, info)); continue
            src = card(sfac, sd, info) or card("adunaim", sd, info)
            if not src:
                if sfac == fac or sfac == "adunaim":
                    missing.append(f"{fac}/{nd}{' info' if info else ''}")
                continue
            dst = os.path.join(D, "ui", "unit_info" if info else "units", fac, (nd + "_info.tga") if info else ("#" + nd + ".tga"))
            created.append((dst, open(src, "rb").read())); cards += 1; done.add((fac, nd, info))
    missing = [m2 for m2 in dict.fromkeys(missing) if (m2.split("/")[0], m2.split("/")[1].replace(" info", ""), m2.endswith(" info")) not in done]
    notes.append(f"cards: {cards} copied" + (f"; MISSING {missing}" if missing else ""))

    # ---------------- gate ----------------
    nuts = []
    for root, _dirs, files in os.walk(os.path.join(SS, "script")):
        for f in files:
            if f.endswith(".nut"):
                body2 = open(os.path.join(root, f), encoding="latin-1", errors="replace").read()
                if "GENERATED" not in body2[:400]:
                    nuts.append((f, body2))
    merc_t = open(os.path.join(CAMP, "descr_mercenaries.txt"), encoding="latin-1").read()
    bad = []
    for d_ in DELETE:
        pat = re.compile(r"(?<![A-Za-z0-9_ ])" + re.escape(d_) + r"(?![A-Za-z0-9_])")
        for k in ("edb", "strat", "cs"):
            if pat.search(text[k]):
                bad.append((d_, k))
        if pat.search(merc_t):
            bad.append((d_, "descr_mercenaries"))
        bad += [(d_, f) for f, b2 in nuts if pat.search(b2)]
        if d_ in blocks(text["edu"]):
            bad.append((d_, "edu"))
    if bad:
        print("\n".join(notes)); print("ABORT - deleted units still named:", bad); sys.exit(1)

    print("\n".join(notes))
    print(f"new files: {len(created)}")
    if not apply:
        print("dry run - nothing written")
        return
    os.makedirs(BK, exist_ok=True)
    for k, (p, enc) in FILES.items():
        dst = os.path.join(BK, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    with open(os.path.join(BK, "created.txt"), "a", encoding="utf-8") as f:
        for p, data in created:
            assert not os.path.exists(p), f"would overwrite {p}"
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "wb").write(data)
            f.write(p + "\n")
    for k, (p, enc) in FILES.items():
        tmp = p + ".tmp"
        with open(tmp, "wb") as f:
            f.write(text[k].encode(enc))
        os.replace(tmp, p)
    print("written; backup in", BK)


if __name__ == "__main__":
    main("--apply" in sys.argv)
# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.
