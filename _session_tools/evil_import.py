"""Evil-horde library import (user 2026-12-11): the draugr-headed / vampire units of the unit library go to the undead,
the rest (skaven, lizardmen, wood spirits, argonians) to the forest hordes.
Source stats kept (BOTET/TESTWUP are on the vanilla scale like SS6.3 since the stat write); recruit lines twin an
existing undead / forest unit of the same role (its gates: faith, escalation counters, hidden resources).

usage: python evil_import.py [--dry] | --apply | --remove
  --apply   models + skeleton merge + mounts + projectiles + EDU + text + cards + EDB recruit lines (idempotent:
            EDU/text/EDB/mounts/projectiles of a previous run are taken out first; modeldb entries and the
            skeleton merge are only added once)
  --remove  everything back out (modeldb entries dropped, skeleton merge reverted, copied files stay = harmless)
backups: data/_backup_evil_import_2026-12-11 (first run only), anims data/_backup_evil_import_anim_2026-12-11.
Model names: bt_<botet model>, tw_<testwup model>; unit types bt_* / tw_*."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
for _p in ("tw_build", "unit_models", "me_build", "."):
    sys.path.insert(0, os.path.join(HERE, _p))
import tw_common as tc
mi = tc.mi

SD = tc.SD
BACKUP = os.path.join(SD, "_backup_evil_import_2026-12-11")
ANIM_BACKUP = os.path.join(SD, "_backup_evil_import_anim_2026-12-11")
MANIFEST = os.path.join(HERE, "evil_import.json")
EDU = os.path.join(SD, "export_descr_unit.txt")
EDB = os.path.join(SD, "export_descr_buildings.txt")
TXT = os.path.join(SD, "text", "export_units.txt")
MOUNTS = os.path.join(SD, "descr_mount.txt")
PROJ = os.path.join(SD, "descr_projectile.txt")
BT, TW = "BOTETv3", "TESTWUP_Enhanced"
PREFIX = {BT: "bt_", TW: "tw_"}
DEST = {BT: "unit_models/_Units/bt_botet", TW: "unit_models/_Units/tw_testwup"}
U, F = "undead", "forest"
D_ELF = ("Elves of a fallen host, raised from their graves in their old armour. They have forgotten their names and their "
         "songs, but not their drill: they still form ranks, and they still carry their %s.")

# (source mod, source type, new type, faction, template unit, extra)
#   extra: monster = category monster (big creatures: polearm bonus via monster_bane.nut),
#          officers = replacement officer list (None = the source's, mapped), name = display name override
SPECS = [
    (BT, "crypt horrors", "bt_crypt_horrors", U, "Undead Crypt Ghouls", {"monster": True}),
    (BT, "druchii nobles bg", "bt_druchii_nobles", U, "Grave guard", {"name": "Druchii Nobles"}),
    (BT, "bleakswords", "bt_bleakswords", U, "Tomb Skeleton Warriors", {}),
    (BT, "har ganeth executioner", "bt_har_ganeth_executioners", U, "Tomb Mummies", {}),
    (BT, "dreadspears", "bt_dreadspears", U, "Undead Skeleton Spearmen", {}),
    # the High Elf officers still wear living elf heads (only the rank and file got the draugr head): none
    (BT, "high elf spears", "bt_high_elf_spears", U, "Tomb Skeleton Spearmen",
     {"officers": [], "name": "Undead Elf Spearmen", "descr": D_ELF % "spears"}),
    (BT, "high elf archers", "bt_high_elf_archers", U, "Tomb Skeleton Archers",
     {"officers": [], "name": "Undead Elf Archers", "descr": D_ELF % "bows"}),
    (TW, "Thrafey", "tw_thrafey_sentinels", U, "Tomb Ushabti Great Bows", {}),
    (TW, "Khulari", "tw_khulari_landsknechts", U, "Tomb Ushabti", {}),
    (TW, "Montalion", "tw_montalion_grave_company", U, "Tomb Guard Halberdiers", {}),
    (TW, "Garlythi", "tw_garlythi_chosen", U, "Tomb Guard", {}),
    # the foot officer stood on the horse's back in battle (user 2026-12-11 "dude is flexing"): no officer
    (TW, "Vraseth", "tw_vraseth_blood_knights", U, "Undead Black Knights", {"officers": []}),
    (BT, "skavenslaves", "bt_skavenslaves", F, "Ungor Herd", {}),
    (BT, "skavenslaves spears", "bt_skavenslave_spears", F, "Ungor Herd", {}),
    (BT, "skavenslaves slingers", "bt_skavenslave_slingers", F, "Ungor Raiders", {}),
    (BT, "clanrats", "bt_clanrats", F, "Gor Herd", {}),
    (BT, "clanrats spears", "bt_clanrat_spears", F, "Gor Shieldbearers", {}),
    (BT, "stormvermin bg", "bt_warlords_guard", F, "Bestigor Herd", {}),
    (BT, "rat ogres", "bt_rat_ogres", F, "Minotaurs", {"monster": True}),
    (BT, "dryads", "bt_dryads", F, "Gor Herd", {}),
    (BT, "tree kin", "bt_tree_kin", F, "Bestigor Herd", {"monster": True}),
    (BT, "saurus", "bt_saurus", F, "Gor Herd", {}),
    (BT, "saurus spears", "bt_saurus_spears", F, "Gor Shieldbearers", {}),
    (BT, "saurus scar veterans", "bt_saurus_scar_veterans", F, "Bestigor Herd", {}),
    (BT, "skink cohort", "bt_skink_cohort", F, "Ungor Raiders", {}),
    (BT, "kroxigors", "bt_kroxigors", F, "Minotaurs", {"monster": True}),
    (BT, "cold one riders", "bt_cold_one_riders", F, "Centigors", {}),
    (BT, "carnosaur", "bt_carnosaur", F, "Centigor Raiders", {}),
    (BT, "stegadon", "bt_stegadon", F, "Centigor Raiders", {}),
    (TW, "Argonian Lumbermen", "tw_argonian_lumbermen", F, "Gor Herd", {}),
    (TW, "Argonian Swordsmen", "tw_argonian_swordsmen", F, "Gor Shieldbearers", {}),
]
# source mount type -> (our mount type, source mount model)
MOUNT_MAP = {"mount_cold_one": "bt_cold_one", "carnosaurus": "bt_carnosaurus", "stegadon": "bt_stegadon",
             "special armoured horse": "tw_special_armoured_horse"}
# projectiles: SS6.3 has no BOTET effect sets for the elf arrow -> SS6.3's own; the sling stone and the skink javelin
# come with their missile models (effects SS6.3 lacks -> none)
PROJ_MAP = {"arrow_he_med": "elven_arrow", "slingstone": "bt_slingstone", "javelin_skink": "bt_javelin_skink"}
PROJ_COPY = {"slingstone": "bt_slingstone", "javelin_skink": "bt_javelin_skink"}
# skeletons SS6.3 has under the same name but from another mod: SS6.3's fs_african_elephant is Third Age's (mumak
# scale: the stegadon floated, user 2026-12-11); BOTET's own copy = fs_botet_carnosaur (same med_elephant clips)
SKEL_OVERRIDE = {"bt_mount_stegadon": {"fs_african_elephant": "fs_botet_carnosaur"}}
# riding rows for existing SS6.3 models that lead mounted units as the general's figure (user 2026-12-11: the undead
# general = tw_worm_cult, officer of the undead general units, stood on a Vraseth horse): added if the type is missing
_JAV_HR = dict(pskel="MTW2_HR_Javelin", sskel="MTW2_HR_Sword", pri=["MTW2_HR_Javelin_Primary"], sec=["MTW2_Sword_Primary"])
ROW_PATCH = {"tw_worm_cult": [dict(type="horse", **_JAV_HR), dict(type="camel", **_JAV_HR),
                              dict(type="elephant", pskel="MTW2_Elephant_Crew", sskel="", pri=["MTW2_Sword_Primary"], sec=[])]}
DROP_ATTR = {"general_unit", "general_unit_upgrade", "mercenary_unit", "legionary_name", "free_upkeep_unit"}
MIN_RATE = 0.01          # template lines below this pool rate are the scripted-garrison placeholders: not twinned
rd = tc.rd


def src_edu(mod):
    return {k.lower(): v for k, v in tc.blocks(os.path.join(mi.MODS, mod, "data", "export_descr_unit.txt")).items()}


def src_text(mod):
    return tc.names(os.path.join(mi.MODS, mod, "data", "text", "export_units.txt"))


def new_model(mod, m):
    return PREFIX[mod] + m.lower().replace(" ", "_")


def block_of(mod, typ):
    return src_edu(mod)[typ.lower()]


def owners(fac):
    return [fac, "slave"]


def slot_of(b):
    return tc.nums(tc.get(b, "ownership"))[0]


def officers_of(mod, b, extra):
    return extra["officers"] if "officers" in extra else tc.getall(b, "officer")


def unit_models(mod, b, extra):
    """[(source model, new name)] of the look, the officers and the mount (mount model = its descr_mount model)"""
    out = [(m, new_model(mod, m)) for m in tc.look_models(b) + officers_of(mod, b, extra)]
    mt = tc.get(b, "mount")
    if mt:
        out.append((mount_block_src(mod, mt)[1], new_model(mod, mount_block_src(mod, mt)[1])))
    return list(dict.fromkeys(out))


def mount_block_src(mod, name):
    for blk in re.split(r"\r?\n(?=type\s)", rd(os.path.join(mi.MODS, mod, "data", "descr_mount.txt"))):
        m = re.match(r"type\s+(.*?)\s*(;.*)?$", blk.split("\n")[0])
        if m and m.group(1).lower() == name.lower():
            blk = re.split(r"\r?\n;;;;", blk)[0].rstrip("\r\n")          # drop the trailing section banner
            return blk, tc.get(blk, "model")
    raise KeyError((mod, name))


def mount_block(mod, name):
    blk, model = mount_block_src(mod, name)
    blk = re.sub(r"(?m)^type(\s+).*$", lambda m: f"type{m.group(1)}{MOUNT_MAP[name.lower()]}", blk, count=1)
    blk = re.sub(r"(?m)^model(\s+)\S+", lambda m: f"model{m.group(1)}{new_model(mod, model)}", blk, count=1)
    return blk.replace("\r\n", "\n")


# --------------------------------------------------------------------------------------------- skeletons
def entry_skeletons(e):
    out = set()
    for q in e["mounts"]:
        out |= {s for s in (q["pskel"], q["sskel"]) if s}
        out |= {s for s in q["pri"] + q["sec"] if s}
    return out


def needed_merge():
    """{mod: [skeleton names missing in SS6.3, the source's spelling]}"""
    have = {s.lower() for s in tc.ss_skeletons()}
    need = {}
    for mod, typ, _n, _f, _t, extra in SPECS:
        b = block_of(mod, typ)
        for m, _new in unit_models(mod, b, extra):
            e = mi.first_entry(mod, m)
            assert e, (mod, m)
            for s in entry_skeletons(e):
                if s.lower() not in have and s not in mi.SKEL_MAP:
                    need.setdefault(mod, {}).setdefault(s.lower(), s)
    return {k: sorted(v.values()) for k, v in need.items()}


def anim_tool(mod):
    import anim_merge_dac as am
    am.DA = os.path.join(mi.MODS, mod, "data", "animations")
    am.BACKUP = ANIM_BACKUP
    am._c.clear()
    return am


def anims(dry):
    need = needed_merge()
    assert set(need) <= {BT}, f"skeletons missing outside BOTET: {need}"
    names = need.get(BT, [])
    am = anim_tool(BT)
    mp = am.merge_plan(names) if names else {"skeletons": [], "clips": [], "missing_clips": [], "bytes": 0}
    print(f"anim merge: {len(mp['skeletons'])} skeletons, +{len(mp['clips'])} clips ({mp['bytes'] // 1024} KB), "
          f"missing clips {len(mp['missing_clips'])}")
    assert not mp["missing_clips"], mp["missing_clips"][:5]
    if names and not dry:
        am.apply(names)


# --------------------------------------------------------------------------------------------- models
def plan_models():
    files, warnings, entries, made = {}, [], [], {}
    from animdb import SkelIdx
    bt_sk = {r["name"].rstrip(b"\x00").decode("latin-1")
             for r in SkelIdx(os.path.join(mi.MODS, BT, "data", "animations", "skeletons.idx")).recs}
    sk = tc.ss_skeletons() | {s for s in bt_sk if s.lower() in {n.lower() for n in needed_merge().get(BT, [])}}
    exact, case = sk, {s.lower(): s for s in sk}
    mi._skeletons = lambda: {s.lower() for s in sk}             # the merged skeletons count as present
    for mod, typ, _n, fac, _t, extra in SPECS:
        b = block_of(mod, typ)
        for m, new in unit_models(mod, b, extra):
            facs = owners(fac) + ["merc"]
            if new.lower() in made:
                e = made[new.lower()]
                have = {r[0] for r in e["tex"]}
                add = [f for f in facs if f not in have]
                if add:
                    e["tex"] += [(f,) + e["tex"][0][1:] for f in add]
                    e["att"] += [(f,) + e["att"][0][1:] for f in add] if e["att"] else []
                continue
            e = mi.import_model(mod, m, slot_of(b), new, facs, DEST[mod], files, warnings)
            for q in e["mounts"]:
                for k in ("pskel", "sskel"):
                    if q[k]:
                        q[k] = case.get(q[k].lower(), q[k])
                for k in ("pri", "sec"):
                    q[k] = [case.get(s.lower(), s) for s in q[k]]
            for q in e["mounts"]:
                for k in ("pskel", "sskel"):
                    q[k] = SKEL_OVERRIDE.get(new, {}).get(q[k].lower(), q[k]) if q[k] else q[k]
            made[new.lower()] = e
            entries.append(e)
    return entries, files, warnings


# --------------------------------------------------------------------------------------------- units
def set_key(b, key, value):
    from batch2_units import set_key as sk
    return sk(b, key, value)


def build(spec):
    mod, typ, new, fac, _tpl, extra = spec
    src = block_of(mod, typ).replace("\r\n", "\n")
    out = []
    for l in src.split("\n"):
        key = (l.split() or [""])[0]
        if re.match(r"(era \d|info_pic_dir|card_pic_dir|;)", l.strip()) or key in ("officer", "armour_ug_models",
                                                                                     "armour_ug_levels"):
            continue
        out.append(l)
    while out and not out[-1].strip():
        out.pop()
    b = "\n".join(out)
    b = set_key(b, "type", new)
    b = set_key(b, "dictionary", f"{new}      ; {mod} {typ} (_session_tools/evil_import.py 2026-12-11)")
    sol = tc.nums(tc.get(b, "soldier"))
    sol[0] = new_model(mod, sol[0])
    b = set_key(b, "soldier", ", ".join(sol))
    at = [a for a in tc.nums(tc.get(b, "attributes"))
          if a and a not in DROP_ATTR and not a.startswith(("vnv_", "area_effect_"))]
    b = set_key(b, "attributes", ", ".join(at))
    if extra.get("monster"):
        b = set_key(b, "category", "monster")
    if fac == U:            # undead must not lock morale: the fleeing-undead-die script needs them to rout
        men = [x for x in tc.nums(tc.get(b, "stat_mental")) if x != "lock_morale"]
        b = set_key(b, "stat_mental", ", ".join(men))
    for k in ("stat_pri", "stat_sec"):
        v = tc.nums(tc.get(b, k))
        if len(v) > 2 and v[2].lower() in PROJ_MAP:
            v[2] = PROJ_MAP[v[2].lower()]
            if v[2] == "bt_slingstone" and v[7] == "blunt":    # blunt missiles play the naphtha explosion sounds
                v[7] = "piercing"
            b = set_key(b, k, ", ".join(v))
    mt = tc.get(b, "mount")
    if mt:
        b = set_key(b, "mount", MOUNT_MAP[mt.lower()])
    b = set_key(b, "ownership", ", ".join(owners(fac)))
    # voice accent and banners: the source mods' accents / banner sets don't exist here -> the template unit's
    tb = ss_block(_tpl)
    for k in ("accent", "banner faction", "banner holy"):
        b = re.sub(rf"(?m)^{k}[ \t].*\n?", "", b)
    vt = next(i for i, l in enumerate(b.split("\n")) if l.startswith("voice_type"))
    lines = b.split("\n")
    lines[vt + 1:vt + 1] = [l.rstrip("\r") for l in tb.split("\n") if re.match(r"(accent|banner faction|banner holy)[ \t]", l)]
    b = "\n".join(lines)
    src_b = block_of(mod, typ)
    lines = b.split("\n")
    si = next(i for i, l in enumerate(lines) if l.startswith("soldier"))
    for o in reversed(officers_of(mod, src_b, extra)):
        lines.insert(si + 1, f"officer          {new_model(mod, o)}")
    oi = next(i for i, l in enumerate(lines) if l.startswith("ownership"))
    ug = [x.strip() for x in tc.get(src_b, "armour_ug_models").split(",") if x.strip()] or [tc.nums(tc.get(src_b, "soldier"))[0]]
    lv = [x.strip() for x in tc.get(src_b, "armour_ug_levels").split(",") if x.strip()] or ["0"]
    if len(lv) != len(ug):
        lv = [str(i) for i in range(len(ug))]
    lines[oi:oi] = [f"armour_ug_levels {', '.join(lv)}", f"armour_ug_models {', '.join(new_model(mod, m) for m in ug)}"]
    return "\n".join(lines)


_ss = {}


def ss_block(typ):
    if not _ss:
        _ss.update(tc.blocks(EDU))
    return _ss[typ]


def text(spec):
    mod, typ, new, _f, _t, extra = spec
    N = src_text(mod)
    dic = tc.get(block_of(mod, typ), "dictionary").lower()
    name = extra.get("name") or N.get(dic) or typ.title()
    d = extra.get("descr") or N.get(dic + "_descr") or name
    short = (d.split(". ")[0].rstrip(".") + ".") if extra.get("descr") else (N.get(dic + "_descr_short") or d.split(". ")[0])
    return [(new, name), (new + "_descr", d), (new + "_descr_short", short)]


def cards(spec):
    mod, typ, new, fac, _t, _e = spec
    b = block_of(mod, typ)
    uc, ic = mi.card_paths(mod, tc.get(b, "dictionary"), slot_of(b))
    return {os.path.join(SD, "ui", "units", fac, f"#{new}.tga"): uc,
            os.path.join(SD, "ui", "unit_info", fac, f"{new}_info.tga"): ic}


# --------------------------------------------------------------------------------------------- recruit
LINE = re.compile(r'^(\s*recruit_pool\s+)"([^"]+)"(\s+)(\S+)(\s+)(\S+)(\s+\S+\s+\S+)(\s+requires\s+.*?)(\r?)$')


def recruit_plan(lines):
    """twins of every real (rate >= MIN_RATE) undead/forest recruit line of each spec's template"""
    extra, added = {}, []
    for _m, _t, new, fac, tpl, _e in SPECS:
        hits = 0
        for i, l in enumerate(lines):
            m = LINE.match(l)
            if not (m and m.group(2) == tpl and re.search(r"factions \{[^}]*\b" + fac + r"\b", m.group(8))):
                continue
            if float(m.group(6)) < MIN_RATE:
                continue
            nl = f'{m.group(1)}"{new}"{m.group(3)}{m.group(4)}{m.group(5)}{m.group(6)}{m.group(7)}{m.group(8)}{m.group(9)}'
            extra.setdefault(i, []).append(nl)
            added.append(nl)
            hits += 1
        assert hits, (new, tpl)
    out = []
    for i, l in enumerate(lines):
        out.append(l)
        out += extra.get(i, [])
    return out, added


# --------------------------------------------------------------------------------------------- text-file pieces
def strip_previous(M):
    """EDU, text, EDB, mounts, projectiles without the previous run's additions"""
    edu, t = rd(EDU), open(TXT, encoding="utf-16", newline="").read()
    types = set(M.get("types", []))
    parts = re.split(r"(\r?\n)(?=type\s)", edu)
    edu = "".join(p for p in parts if not (re.match(r"type\s+(\S+)", p) and re.match(r"type\s+(\S+)", p).group(1) in types))
    t = "".join(l for l in t.splitlines(True)
                if not (re.match(r"\{([^}]+)\}", l) and re.sub(r"_descr(_short)?$", "", re.match(r"\{([^}]+)\}", l).group(1)) in types))
    drop = set(M.get("recruit", []))
    edb = "\n".join(l for l in rd(EDB).split("\n") if l not in drop)
    mounts = rd(MOUNTS)
    for mt in M.get("mounts", []):
        mounts = re.sub(r"\r?\n\r?\ntype\s+" + re.escape(mt) + r"[ \t]*\r?\n.*?(?=\r?\n\r?\ntype\s|\Z)", "", mounts, flags=re.S)
    proj = rd(PROJ)
    for p in M.get("projectiles", []):
        proj = re.sub(r"\r?\n\r?\nprojectile " + re.escape(p) + r"\b.*?(?=\r?\n\r?\n(?:;[^\n]*\r?\n)*projectile\s|\Z)", "",
                      proj, flags=re.S)
    return edu, t, edb, mounts, proj


def proj_block(mod, name):
    s = rd(os.path.join(mi.MODS, mod, "data", "descr_projectile.txt"))
    m = re.search(r"(?ms)^projectile\s+" + re.escape(name) + r"\b.*?(?=^;|^projectile\s|\Z)", s)
    b = m.group(0).rstrip("\r\n").replace("\r\n", "\n")
    b = re.sub(r"^projectile\s+\S+", f"projectile {PROJ_COPY[name]}          ; BOTET {name} (evil_import.py 2026-12-11)", b)
    b = re.sub(r"(?m)^effect(\s+)\S+", r"effect\1none", b)            # SS6.3 has no BOTET sound/trail sets
    return b


def proj_files(mod):
    out = {}
    for name in PROJ_COPY:
        b = proj_block(mod, name)
        for cas in set(re.findall(r"data/(models_missile/\S+?\.cas)", b, re.I)):
            src = os.path.join(mi.MODS, mod, "data", cas)
            out[src] = cas
            raw = open(src, "rb").read()
            for tex in set(re.findall(rb"textures\\[\w.]+", raw)):
                rel = "models_missile/" + tex.decode().replace("\\", "/")
                out[os.path.join(mi.MODS, mod, "data", rel)] = rel
    return out


# --------------------------------------------------------------------------------------------- apply / remove
def backup_once(paths):
    os.makedirs(BACKUP, exist_ok=True)
    for p in paths:
        dst = os.path.join(BACKUP, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)


def wr(p, s, enc="latin-1"):
    open(p, "w", encoding=enc, newline="").write(s)


def apply(dry):
    from modeldb import parse
    M = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}
    entries, files, warnings = plan_models()
    for w in warnings:
        print("warn:", w)
    ours = {n.lower() for n in M.get("models", [])}
    have = {e["name"].lower() for e in parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]} - ours
    todo = [e for e in entries if e["name"].lower() not in have]      # a re-run replaces the entries it made
    import dac_import as di
    bad = di.dds_problems(files)
    print(f"models: {len(todo)} new of {len(entries)}, files {len(files)}, bad textures {bad}")
    anims(True)
    edu, t, edb, mounts, proj = strip_previous(M)
    ss_types = {m.group(1) for m in re.finditer(r"(?m)^type\s+(\S.*?)\s*$", edu)}
    dup = [s[2] for s in SPECS if s[2] in ss_types]
    blocks = [build(s) for s in SPECS]
    out_lines, added = recruit_plan(edb.split("\n"))
    used_mounts = sorted({(s[0], tc.get(block_of(s[0], s[1]), "mount")) for s in SPECS if tc.get(block_of(s[0], s[1]), "mount")})
    from collections import Counter
    print(f"units {len(blocks)}, dup {dup}, recruit lines {len(added)}: "
          f"{dict(Counter(LINE.match(l).group(2) for l in added))}")
    print("mounts", [MOUNT_MAP[m.lower()] for _mod, m in used_mounts], "projectiles", list(PROJ_COPY.values()))
    if dry:
        for b in blocks:
            print(b, "\n")
        for s in SPECS:
            print(s[2], "|", text(s)[0][1], "|", {os.path.basename(k): bool(v and os.path.exists(v)) for k, v in cards(s).items()})
        return
    assert not dup and not bad, (dup, bad)
    backup_once([EDU, TXT, EDB, MOUNTS, PROJ])
    anims(False)
    if ours:
        drop_models(ours)
    mi.install(todo, files, BACKUP, False)
    print("riding rows added:", patch_rows(True))
    for src, rel in proj_files(BT).items():
        d = os.path.join(SD, rel)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        if not os.path.exists(d):
            shutil.copy2(src, d)
    nl = "\r\n" if "\r\n" in edu else "\n"
    edu = edu.rstrip("\r\n") + nl + nl + "".join(b.replace("\n", nl) + nl + nl for b in blocks)
    wr(EDU, edu)
    t = t.rstrip("\r\n") + "\r\n" + "".join("{" + k + "}" + v + "\r\n" for s in SPECS for k, v in text(s))
    wr(TXT, t, "utf-16")
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    wr(EDB, "\n".join(out_lines))
    nlm = "\r\n" if "\r\n" in mounts else "\n"
    for mod, m in used_mounts:
        mounts = mounts.rstrip("\r\n") + nlm + nlm + mount_block(mod, m).replace("\n", nlm) + nlm
    wr(MOUNTS, mounts)
    nlp = "\r\n" if "\r\n" in proj else "\n"
    for name in PROJ_COPY:
        proj = proj.rstrip("\r\n") + nlp + nlp + proj_block(BT, name).replace("\n", nlp) + nlp
    wr(PROJ, proj)
    copied = []
    from batch2_units import rendered
    for s in SPECS:
        for dst, src in cards(s).items():
            if rendered(dst) and os.path.exists(dst):     # keep the card unit_cards/build_cards.py rendered
                copied.append(dst)
            elif src and os.path.exists(src):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                copied.append(dst)
    old_models = set(M.get("models", []))
    json.dump({"types": [s[2] for s in SPECS], "recruit": added, "cards": copied,
               "mounts": [MOUNT_MAP[m.lower()] for _mod, m in used_mounts], "projectiles": list(PROJ_COPY.values()),
               "models": sorted(old_models | {e["name"] for e in entries})}, open(MANIFEST, "w"), indent=1)
    print(f"applied: {len(blocks)} units, {len(added)} recruit lines, {len(copied)} cards")


def patch_rows(add):
    """add (True) / take out (False) the ROW_PATCH mount rows; returns the models changed"""
    from modeldb import parse, emit
    mp = os.path.join(SD, "unit_models", "battle_models.modeldb")
    st = rd(mp)
    _count, _c, E = parse(st)
    done = []
    for e in sorted((e for e in E if e["name"] in ROW_PATCH), key=lambda e: -e["span"][0]):
        rows = ROW_PATCH[e["name"]]
        have = {q["type"].lower() for q in e["mounts"]}
        if add:
            new = [dict(r) for r in rows if r["type"] not in have]
            if not new:
                continue
            e["mounts"] = e["mounts"] + new
        else:
            keep = [q for q in e["mounts"] if not any(q == r for r in rows)]
            if len(keep) == len(e["mounts"]):
                continue
            e["mounts"] = keep
        s0, s1 = e["span"]
        st = st[:s0] + emit(e).rstrip(" \r\n") + " \r\n" + st[s1:].lstrip(" \r\n")
        done.append(e["name"])
    c2, _, E2 = parse(st)
    assert len(E2) == len(E) and c2 == _count, (c2, len(E2))
    if done:
        wr(mp, st)
    return done


def drop_models(names):
    """take the named entries out of SS6.3's modeldb (count fixed, re-parsed)"""
    from modeldb import parse
    mp = os.path.join(SD, "unit_models", "battle_models.modeldb")
    st = rd(mp)
    count, (c0, c1), E = parse(st)
    drop = [e for e in E if e["name"].lower() in names]
    for e in sorted(drop, key=lambda e: -e["span"][0]):
        s, t2 = e["span"]
        st = st[:s].rstrip(" \r\n") + " \r\n" + st[t2:].lstrip(" \r\n")
    st = st[:c0] + str(count - len(drop)) + st[c1:]
    c2, _, E2 = parse(st)
    assert c2 == count - len(drop) and len(E2) + 1 == c2, (c2, len(E2))
    wr(mp, st)
    return drop


def remove():
    from modeldb import parse
    M = json.load(open(MANIFEST))
    edu, t, edb, mounts, proj = strip_previous(M)
    wr(EDU, edu)
    wr(TXT, t, "utf-16")
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    wr(EDB, edb)
    wr(MOUNTS, mounts)
    wr(PROJ, proj)
    for c in M.get("cards", []):
        if os.path.exists(c):
            os.remove(c)
    drop = drop_models({n.lower() for n in M["models"]})
    patch_rows(False)
    if os.path.exists(os.path.join(ANIM_BACKUP, "state.json")):
        anim_tool(BT).revert()
    os.remove(MANIFEST)
    print(f"removed: modeldb -{len(drop)}, {len(M['types'])} units")


if __name__ == "__main__":
    if "--remove" in sys.argv:
        remove()
    else:
        apply("--apply" not in sys.argv)
