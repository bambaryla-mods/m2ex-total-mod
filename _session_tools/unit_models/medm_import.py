"""Import unit models from another mod (MEDM_1185, CRPFR, ...) into SS6.3 (plan Task 3, 2026-11-23).
Generalised from renaissance_build.py: the source mod's FIRST modeldb definition of a name (the one the game uses),
texture rows taken from a faction slot with fallback slave -> merc -> first row, files the source mod has loose are
copied under our own folder, files it serves from the base-game packs keep their path, missing skeletons are mapped.

A source path that the source mod does NOT have loose but SS6.3 DOES is "shadowed": in SS6.3 the loose file replaces the
base-game one the source used (the noble_swordsmen lesson, 2026-11-23). Those are reported in `warnings`."""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
from modeldb import parse, emit, Reader
from renaissance_units import SKEL_MAP as _REN_SKEL

SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
MODS = os.path.join(os.path.dirname(os.path.dirname(SS)), "UnitLibrary")   # donor mods live in the unit library since 2026-12-01
SKEL_MAP = dict(_REN_SKEL, MTW2_Advsword="MTW2_Swordsman", MTW2_Advspear="MTW2_Spear", MTW2_Poleaxe="MTW2_Halberd",
                MTW2_2H_Axe_Elite="MTW2_2H_Axe",
                # regional batch 2026-11-28 (Tsardoms sources): closest same-rig SS6.3 skeletons
                MTW2_2HSwordsman_Aggressive="MTW2_2HSwordsman", MTW2_2H_Spear="MTW2_2H_Spearman",
                MTW2_Fast_Non_Shield_Swordsman="MTW2_Fast_Swordsman", MTW2_HR_Crossbow_String="MTW2_HR_Crossbow",
                MTW2_Slow_Swordsman_Slash="MTW2_Slow_Swordsman",
                # Tsardoms horse skeleton variants (charge styles) -> SS6.3's base marka horse skeletons
                **{f"fs_{w}horse_marka_{v}": f"fs_{w}horse_marka" for w in ("", "fast_", "heavy_")
                   for v in ("lancer_and_HA", "charger", "brawler")})
_mods = {}


class _Mod:
    def __init__(self, mod):
        self.dd = os.path.join(MODS, mod, "data")
        self.mt = open(os.path.join(self.dd, "unit_models", "battle_models.modeldb"), encoding="latin-1", newline="").read()
        self.first = {}
        for m in re.finditer(r"(\d+) (\S+)", self.mt):
            if len(m.group(2)) == int(m.group(1)) and m.group(2).lower() not in self.first:
                self.first[m.group(2).lower()] = m.start(1)


def _mod(mod):
    if mod not in _mods:
        _mods[mod] = _Mod(mod)
    return _mods[mod]


def _entry_at(t, pos):
    r = Reader(t); r.p = pos
    e = {"name": r.str(), "flag": r.tok()}
    e["lods"] = [(r.str(), r.int()) for _ in range(r.int())]
    e["tex"] = [(r.str(), r.str(), r.str(), r.str()) for _ in range(r.int())]
    e["att"] = [(r.str(), r.str(), r.str(), r.int()) for _ in range(r.int())]
    e["mounts"] = []
    for _ in range(r.int()):
        m = {"type": r.str(), "pskel": r.str(), "sskel": r.str()}
        m["pri"] = [r.str() for _ in range(r.int())]
        m["sec"] = [r.str() for _ in range(r.int())]
        e["mounts"].append(m)
    e["torch"] = [r.tok() for _ in range(7)]
    return e


def first_entry(mod, name):
    """The source mod's FIRST modeldb definition of `name` (case-insensitive), or None."""
    m = _mod(mod)
    pos = m.first.get(name.lower())
    if pos is None:
        return None
    try:
        e = _entry_at(m.mt, pos)
    except Exception:
        return None
    return e if e["lods"] and e["lods"][0][0].lower().endswith(".mesh") else None


def pick_rows(entry, slot):
    """(texture row, attachment row or None) for a faction slot, falling back to slave, then merc, then the first row."""
    def pick(rows):
        for f in (slot, "slave", "merc"):
            r = next((x for x in rows if x[0] == f), None)
            if r:
                return r
        return rows[0] if rows else None
    return pick(entry["tex"]), pick(entry["att"])


def _skeletons():
    """SS6.3's skeleton names, whole (2026-11-24: names may contain dots, e.g. Warhammer_wolf_mount_1.1)."""
    from animdb import SkelIdx
    idx = SkelIdx(os.path.join(SD, "animations", "skeletons.idx"))
    return {r["name"].rstrip(b"\x00").decode("latin-1").lower() for r in idx.recs}


def _remap(mod, rel_path, dest_rel, files, warnings):
    if not rel_path:
        return rel_path
    rel = rel_path.replace("\\", "/")
    src = os.path.join(_mod(mod).dd, rel)
    if not os.path.exists(src):
        if os.path.exists(os.path.join(SD, rel)):
            warnings.append(f"shadowed: {rel} is base-game in {mod} but loose in SS6.3")
        return rel                                   # served by the base game's packs
    if rel.lower().startswith("unit_sprites/"):
        dst = f"unit_sprites/{os.path.basename(dest_rel)}/" + rel.split("/", 1)[1]
    else:
        tail = rel.split("/", 2)[2] if rel.lower().startswith("unit_models/_units/") else rel.split("/", 1)[1]
        dst = f"{dest_rel}/{tail}"
    files[src] = dst
    return dst


def import_model(mod, name, slot, new_name, factions, dest_rel, files, warnings):
    """A new SS6.3 modeldb entry `new_name` from `mod`'s first definition of `name`, textured from `slot` for every
    faction in `factions`. Copies to do are added to `files` (absolute src -> SS6.3-relative dst)."""
    e = first_entry(mod, name)
    if e is None:
        raise KeyError(f"{mod}: no model {name}")
    tex, att = pick_rows(e, slot)
    if tex[0] != slot:
        warnings.append(f"{name}: no {slot} texture, using {tex[0]}")
    skel = _skeletons()
    mounts = []
    for q in e["mounts"]:
        q = dict(q)
        for k in ("pskel", "sskel"):
            if q[k] and q[k].lower() not in skel:
                q[k] = SKEL_MAP[q[k]]
                assert q[k].lower() in skel, q[k]
        mounts.append(q)
    rm = lambda p: _remap(mod, p, dest_rel, files, warnings)
    return {"name": new_name, "flag": e["flag"] if re.fullmatch(r"\d+", e["flag"]) else "1",
            "lods": [(rm(p), d) for p, d in e["lods"]],
            "tex": [(f, rm(tex[1]), rm(tex[2]), rm(tex[3])) for f in factions],
            "att": [(f, rm(att[1]), rm(att[2]), att[3]) for f in factions] if att else [],
            "mounts": mounts, "torch": e["torch"]}


def install(entries, files, backup_dir, dry):
    """Append `entries` to SS6.3's modeldb (count fixed, re-parsed) and copy `files` (+ sprite pages).
    The modeldb is backed up to backup_dir first (once)."""
    mp = os.path.join(SD, "unit_models", "battle_models.modeldb")
    st = open(mp, encoding="latin-1", newline="").read()
    count, (c0, c1), E = parse(st)
    have = {x["name"].lower() for x in E}
    dup = [e["name"] for e in entries if e["name"].lower() in have]
    assert not dup, ("already in modeldb", dup)
    body = st[:c0] + str(count + len(entries)) + st[c1:]
    if not body.endswith("\r\n"):
        body += " \r\n"
    body += "".join(emit(e) for e in entries)
    c2, _, E2 = parse(body)
    assert c2 == count + len(entries) and len(E2) + 1 == c2, (c2, len(E2))
    if dry:
        return c2
    os.makedirs(backup_dir, exist_ok=True)
    bk = os.path.join(backup_dir, "battle_models.modeldb")
    if not os.path.exists(bk):
        shutil.copy2(mp, bk)
    for src, dst in files.items():
        d = os.path.join(SD, dst)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(src, d)
        if src.lower().endswith(".spr"):            # sprite pages sit next to the .spr
            for i in range(16):
                pg = f"{src[:-4]}_{i:03d}.texture"
                if os.path.exists(pg):
                    shutil.copy2(pg, os.path.join(os.path.dirname(d), os.path.basename(pg)))
    open(mp, "w", encoding="latin-1", newline="").write(body)
    return c2


def card_paths(mod, dictionary, slot):
    """(unit card, info card) of `dictionary` in `mod`, from the slot's folders, falling back to slave / merc(s)."""
    def find(sub, pat, dirs):
        base = os.path.join(_mod(mod).dd, "ui", sub)
        for d in dirs:
            p = os.path.join(base, d)
            if not os.path.isdir(p):
                continue
            want = (pat % dictionary).lower()
            hit = next((f for f in os.listdir(p) if f.lower() == want), None)
            if hit:
                return os.path.join(p, hit)
        return None
    return (find("units", "#%s.tga", (slot, "slave", "mercs", "merc")),
            find("unit_info", "%s_info.tga", (slot, "slave", "merc", "mercs")))
