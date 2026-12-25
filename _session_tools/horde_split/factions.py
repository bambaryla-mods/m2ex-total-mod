"""Area `factions`: the ten new factions cloned from their template (`forest` for beast hordes, `undead` for dead
domains) in every data file that enumerates factions (generalised from me_build/new_factions.py), shown names for
all twelve (the newer beasts' titles in their own words), max_factions, banner/symbol assets (no horde_* lines:
see _smf). plan() is idempotent; unplan() strips
exactly what plan() added (round-trip tested)."""
import os, re, shutil
from . import common as C

SD = C.SD
FILES = {
    "smf": os.path.join(SD, "descr_sm_factions.txt"),
    "dn": os.path.join(SD, "descr_names.txt"), "exp": os.path.join(SD, "text", "expanded.txt"),
    "char": os.path.join(SD, "descr_character.txt"), "mstrat": os.path.join(SD, "descr_model_strat.txt"),
    "stand": os.path.join(SD, "descr_faction_standing.txt"), "acc": os.path.join(SD, "descr_sounds_accents.txt"),
    "music": os.path.join(SD, "world", "maps", "base", "descr_sounds_music_types.txt"),
    "sdb": os.path.join(SD, "descr_sounds_db.xml"), "lbc": os.path.join(SD, "descr_lbc_db.txt"),
    "off": os.path.join(SD, "descr_offmap_models.txt"), "mt": os.path.join(SD, "descr_movies_tracks.xml"),
    "fm": os.path.join(C.STRAT_DIR, "descr_faction_movies.xml"),
    "win": os.path.join(C.STRAT_DIR, "descr_win_conditions.txt"),
    "edb": os.path.join(SD, "export_descr_buildings.txt"), "ex": os.path.join(SD, "descr_ex.txt"),
    "pre": os.path.join(SD, "export_descr_sounds_prebattle.txt")}


def _pre_block(f):
    """a pre-battle speech block keyed on enemy faction f (relationship line through its `end`)"""
    return re.compile(rf"(?ms)^[ \t]*relationship[ \t]+\w+[ \t]+{f}[ \t]*\r?\n.*?^[ \t]*end[ \t]*\r?\n")
BINS = [os.path.join(SD, "text", "expanded.txt.strings.bin"), os.path.join(SD, "text", "names.txt.strings.bin")]
ASSETS = (("banners/textures", ["faction_banner_%s.texture", "faction_banner_%s_trans.texture", "royal_banner_%s.texture"]),
          ("menu/symbols/fe_buttons_24", ["symbol24_%s.tga", "symbol24_%s_grey.tga", "symbol24_%s_roll.tga", "symbol24_%s_select.tga"]),
          ("menu/symbols/fe_buttons_48", ["symbol48_%s.tga", "symbol48_%s_grey.tga", "symbol48_%s_roll.tga", "symbol48_%s_select.tga"]),
          ("menu/symbols/fe_symbols_80", ["%s.tga"]), ("menu/symbols/fe_faction_units", ["%s.tga"]), ("ui/faction_symbols", ["%s.tga"]),
          ("ui/captain banners", ["captain_card_%s.tga", "captain_card_%s_rebel.tga", "captain_portrait_%s.tga", "captain_portrait_%s_rebel.tga"]),
          ("ui/captain banners/dead", ["captain_card_%s.tga"]))
OLD_NAMES = {"forest": "Forest Hordes", "undead": "Undead"}         # {FOREST} / {UNDEAD} before the split
MAX_FACTIONS = 52
# horde units: the family's own cheap-to-mid units (EDU ownership is set by the units area)
HORDE_UNITS = {
    "marshkin": ["tw_argonian_lumbermen", "tw_argonian_swordsmen"],
    "lizards": ["bt_skink_cohort"],
    "saurians": ["bt_saurus", "bt_saurus_spears"],
    "marshknights": ["Undead Black Knights", "Undead Zombies"],
    "drowned": ["Wreck Men o Bones", "Wreck Zombie Gunners"],
    "cairndead": ["tw_draugr", "tw_draugr_spearmen"],
    "deadelves": ["bt_high_elf_spears", "bt_high_elf_archers"]}
# the goat titles of the forest text, said in each newer beast family's own words (2026-12-12, review M2); the
# forest herds keep theirs. Whole values first ({F_UNIT} is the faction-select quote), then word swaps.
_RAT = {"Bray-Shaman": "Seer", "Beastlord": "Warlord", "Warherd": "Warband"}
_LIZARD = {"Bray-Shaman": "Sun-Priest", "Beastlord": "Warchief", "Warherd": "Warband"}
_MARSH = {"Bray-Shaman": "Reed-Seer", "Beastlord": "Elder", "Warherd": "Warband"}
WORDS = {"ratswarm": _RAT, "ratclans": _RAT, "lizards": _LIZARD, "saurians": _LIZARD, "marshkin": _MARSH}
UNIT_QUOTE = {
    "ratswarm": "The strong eat first. The swarm eats what is left, and then it eats the strong.",
    "ratclans": "Every clan for itself, every rat for his clan, and the warlord takes the best of the loot.",
    "lizards": "Small, quick and never alone. You see the javelin before you see the lizard.",
    "saurians": "Bred for war and nothing else. The Scaled Host does not break; it is pulled back.",
    "marshkin": "The reeds hide them, the water carries them, and the shore-horrors go first."}
NAMED = ("The Crowfather", "The Shadowgave")          # the forest's named heroes: the others get their plain title


def original_texts():
    """Each file as it was before the split (backup copy when the area has been applied)."""
    out = {}
    for k, p in FILES.items():
        bak = os.path.join(C.BACKUP, os.path.relpath(p, C.SS))
        out[k] = C.rd(bak if os.path.exists(bak) else p)
    return out


def _nl(t):
    return "\r\n" if "\r\n" in t else "\n"


def short(f):
    return C.FACTIONS[f]["name"]


def smf_block(s, f):
    m = re.search(rf"(?ms)^faction\t+{f}\b[^\r\n]*\r?\n.*?(?=^faction\t|\Z)", s)
    return m.group(0) if m else ""


def _smf(s, n, t):
    if re.search(rf"(?m)^faction\t+{n}\b", s):
        return s
    nl = _nl(s)
    nb = smf_block(s, t)
    nb = re.sub(rf"^(faction\t+){t}\b[^\r\n]*", lambda q: q.group(1) + n, nb, count=1)
    prim, sec = C.FACTIONS[n]["colours"]
    nb = re.sub(r"(?m)^(primary_colour\s+).*?(\r?)$", lambda q: q.group(1) + "red %d, green %d, blue %d" % prim + q.group(2), nb)
    nb = re.sub(r"(?m)^(secondary_colour\s+).*?(\r?)$", lambda q: q.group(1) + "red %d, green %d, blue %d" % sec + q.group(2), nb)
    # no horde_* lines: with them on a landed faction the engine stopped reading descr_sm_factions (slave went
    # missing, 2026-12-11 launch); the horde flag is set by script (evil_kin.assertHordes)
    i = re.search(r"(?m)^faction\t+slave\b", s).start()
    return s[:i] + nb + s[i:]


def _exp(s, T, n, t):
    tok, nt = t.upper(), n.upper()
    tname = OLD_NAMES[t]
    kind = C.FACTIONS[n]["kind"]
    add = []
    for mm in re.finditer(r"(?m)^\{([^}]*)\}([^\r\n]*)", T):
        kk, v = mm.group(1), mm.group(2)
        if not re.search(rf"(^|_){tok}(_|$)", kk):
            continue
        key = re.sub(rf"(^|_){tok}(_|$)", lambda q: q.group(1) + nt + q.group(2), kk, count=1)
        if kk == tok:
            v = short(n)
        else:
            v = v.replace(tname, short(n))
            if kind == "beast":
                v = v.replace("Beastmen", C.FACTIONS[n]["adj"])
            v = _family_words(n, key, v)
        add.append((key, v))
    return _put_lines(s, add)


def _family_words(n, key, v):
    if n not in WORDS:
        return v
    if key == f"{n.upper()}_UNIT":
        return UNIT_QUOTE[n]
    if v in NAMED:
        role = "Hero" if "NAMED_GENERAL" in key else "Lord"
        return f"{C.FACTIONS[n]['adj']} {role}"
    for a, b in WORDS[n].items():
        v = v.replace(a, b)
    return v


def _put_lines(s, kv):
    """each {key}value of kv set in s: in place where the key is already there, the rest appended (idempotent)"""
    nl, add = _nl(s), []
    for key, v in kv:
        pat = re.compile(r"(?m)^(\{%s\})[^\r\n]*" % re.escape(key))
        if pat.search(s):
            s = pat.sub(lambda q, v=v: q.group(1) + v, s, count=1)
        else:
            add.append("{%s}%s" % (key, v))
    if not add:
        return s
    return s.rstrip("\r\n") + nl + nl.join(add) + nl


def plan(texts):
    out = dict(texts)
    # the new factions' lines are copied from the pre-split forest/undead text, never the live one (the texts area
    # rewrites the forest's own lines after this area has run)
    bak = os.path.join(C.BACKUP, os.path.relpath(FILES["exp"], C.SS))
    T0 = C.rd(bak) if os.path.exists(bak) else texts["exp"]
    for n in C.NEW:
        t = C.FACTIONS[n]["template"]
        out["smf"] = _smf(out["smf"], n, t)
        s = out["dn"]
        if not re.search(rf"(?m)^faction:\s*{n}\s*$", s):
            parts = re.split(r"(?m)^(?=faction:\s*\S+)", s)
            blk = next(p for p in parts[1:] if re.match(rf"faction:\s*{t}\s*$", p.split("\n")[0].strip()))
            k = s.index(blk) + len(blk)
            out["dn"] = s[:k] + re.sub(r"^faction:\s*\S+", f"faction: {n}", blk, count=1) + s[k:]
        out["exp"] = _exp(out["exp"], T0, n, t)
        s = out["char"]
        if not re.search(rf"(?m)^faction[ \t]+{n}\b", s):
            out["char"] = re.sub(rf"(?ms)^faction[ \t]+{t}[ \t]*\r?\n.*?(?=^faction[ \t]|^type[ \t]|\Z)",
                                 lambda q: q.group(0) + re.sub(rf"(?m)^(faction[ \t]+){t}\b", lambda r: r.group(1) + n, q.group(0)), s)
        blocks = re.split(r"(?m)^(?=type\s)", out["mstrat"])
        for bi, blk in enumerate(blocks):
            if re.search(rf"(?m)^texture[ \t]+{t},", blk) and not re.search(rf"(?m)^texture[ \t]+{n},", blk):
                blocks[bi] = re.sub(rf"(?m)^(texture[ \t]+){t}(,[^\r\n]*)(\r?\n)",
                                    lambda q: q.group(0) + q.group(1) + n + q.group(2) + q.group(3), blk)
        out["mstrat"] = "".join(blocks)
        if not re.search(rf"\b{n}\b", out["stand"]):
            out["stand"] = re.sub(rf"(factions \{{[^}}]*?\b{t})\b(?!_)", lambda q: q.group(1) + ", " + n, out["stand"])
        if not re.search(rf"\b{n}\b", out["acc"]):
            out["acc"] = re.sub(rf"(?m)^(\s*factions [^\r\n]*\b{t})\b", lambda q: q.group(1) + ", " + n, out["acc"], count=1)
        if not re.search(rf"\b{n}\b", out["music"]):
            out["music"] = re.sub(rf"(?m)^(factions [^\r\n]*\b{t})\b", lambda q: q.group(1) + " " + n, out["music"], count=1)
        if f"<Faction>{n}</Faction>" not in out["sdb"]:
            out["sdb"] = re.sub(rf"([ \t]*)<Faction>{t}</Faction>(\r?\n)",
                                lambda q: q.group(0) + q.group(1) + f"<Faction>{n}</Faction>" + q.group(2), out["sdb"])
        s = out["lbc"]
        m = re.search(rf"(?ms)^faction {t}\r?\n.*?(?=^faction |\Z)", s)
        if m and not re.search(rf"(?m)^faction {n}\r?$", s):
            out["lbc"] = s[:m.end()] + m.group(0).replace(f"faction {t}", f"faction {n}", 1) + s[m.end():]
        s = out["off"]
        m = re.search(rf"(?ms)^[ \t]*faction {t}\r?\n[ \t]*\{{.*?\}}\r?\n", s)
        if m and not re.search(rf"(?m)^[ \t]*faction {n}\r?$", s):
            out["off"] = s[:m.end()] + m.group(0).replace(f"faction {t}", f"faction {n}", 1) + s[m.end():]
        if f'name="{n}"' not in out["mt"]:
            out["mt"] = re.sub(rf'(?ms)([ \t]*)<faction name="{t}">.*?</faction>\r?\n',
                               lambda q: q.group(0) + q.group(0).replace(f'name="{t}"', f'name="{n}"'), out["mt"])
        if f"<name>{n}</name>" not in out["fm"]:
            out["fm"] = re.sub(rf"(?ms)([ \t]*)<faction>\s*<name>{t}</name>.*?</faction>\r?\n",
                               lambda q: q.group(0) + q.group(0).replace(f"<name>{t}</name>", f"<name>{n}</name>"), out["fm"], count=1)
        s = out["win"]
        if not re.search(rf"(?m)^{n}\r?$", s):
            m = re.search(rf"(?ms)^{t}\r?\n(hold_regions.*?)(\r?\n\r?\n)", s)
            i = s.index("slave" + _nl(s) + "hold_regions")
            out["win"] = s[:i] + n + _nl(s) + m.group(1) + m.group(2) + s[i:]
        if not re.search(rf"(?m)^[ \t]*relationship[ \t]+\w+[ \t]+{n}[ \t]*\r?$", out["pre"]):
            out["pre"] = _pre_block(t).sub(lambda q: q.group(0) + re.sub(rf"(relationship[ \t]+\w+[ \t]+){t}\b",
                                                                           lambda r: r.group(1) + n, q.group(0), count=1), out["pre"])
        lines = out["edb"].split("\n")
        for j, l in enumerate(lines):
            if "factions {" in l and "recruit_pool" not in l:
                inner = re.search(r"factions\s*\{([^}]*)\}", l)
                toks = inner.group(1).replace(",", " ").split()
                if t in toks and n not in toks:
                    lines[j] = l[:inner.start(1)] + re.sub(rf"\b{t},", f"{t}, {n},", inner.group(1), count=1) + l[inner.end(1):]
        out["edb"] = "\n".join(lines)
    for t, old in OLD_NAMES.items():                     # the two kept ids get their new shown names
        out["exp"] = re.sub(rf"(?m)^(\{{{t.upper()}\}}){re.escape(old)}(\r?)$", lambda q: q.group(1) + short(t) + q.group(2), out["exp"])
    if "; horde_split: max_factions was" not in out["ex"]:            # the engine reads no trailing comment here
        nl = _nl(out["ex"])
        out["ex"] = re.sub(r"(?m)^max_factions[ \t]+(\d+)[ \t]*(\r?)$",
                           lambda q: f"; horde_split: max_factions was {q.group(1)}{nl}max_factions {MAX_FACTIONS}{q.group(2)}", out["ex"])
    return out


def unplan(texts):
    out = dict(texts)
    for n in C.NEW:
        nt = n.upper()
        out["smf"] = re.sub(rf"(?ms)^faction\t+{n}\b[^\r\n]*\r?\n.*?(?=^faction\t|\Z)", "", out["smf"])
        out["dn"] = re.sub(rf"(?ms)^faction:\s*{n}[ \t]*\r?\n.*?(?=^faction:|\Z)", "", out["dn"])
        out["exp"] = re.sub(rf"(?m)^\{{[^}}]*(?<![A-Z]){nt}(?![A-Z])[^}}]*\}}[^\r\n]*\r?\n", "", out["exp"])
        out["char"] = re.sub(rf"(?ms)^faction[ \t]+{n}[ \t]*\r?\n.*?(?=^faction[ \t]|^type[ \t]|\Z)", "", out["char"])
        out["mstrat"] = re.sub(rf"(?m)^texture[ \t]+{n},[^\r\n]*\r?\n", "", out["mstrat"])
        out["stand"] = re.sub(rf", {n}\b", "", out["stand"])
        out["acc"] = re.sub(rf", {n}\b", "", out["acc"])
        out["music"] = re.sub(rf" {n}\b", "", out["music"])
        out["sdb"] = re.sub(rf"(?m)^[ \t]*<Faction>{n}</Faction>\r?\n", "", out["sdb"])
        out["lbc"] = re.sub(rf"(?ms)^faction {n}\r?\n.*?(?=^faction |\Z)", "", out["lbc"])
        out["off"] = re.sub(rf"(?ms)^[ \t]*faction {n}\r?\n[ \t]*\{{.*?\}}\r?\n", "", out["off"])
        out["mt"] = re.sub(rf'(?ms)^[ \t]*<faction name="{n}">.*?</faction>\r?\n', "", out["mt"])
        out["fm"] = re.sub(rf"(?ms)^[ \t]*<faction>\s*<name>{n}</name>.*?</faction>\r?\n", "", out["fm"])
        out["win"] = re.sub(rf"(?ms)^{n}\r?\nhold_regions.*?\r?\n\r?\n", "", out["win"])
        out["pre"] = _pre_block(n).sub("", out["pre"])
        out["edb"] = "\n".join(re.sub(rf"\b{n}, ", "", l) if ("factions {" in l and "recruit_pool" not in l) else l
                               for l in out["edb"].split("\n"))
    for t, old in OLD_NAMES.items():
        out["exp"] = re.sub(rf"(?m)^(\{{{t.upper()}\}}){re.escape(short(t))}(\r?)$", lambda q: q.group(1) + old + q.group(2), out["exp"])
    out["ex"] = re.sub(r"(?m)^; horde_split: max_factions was (\d+)\r?\nmax_factions[ \t]+\d+", lambda q: f"max_factions {q.group(1)}", out["ex"])
    return out


def _assets():
    out = []
    for n in C.NEW:
        t = C.FACTIONS[n]["template"]
        for sub, pats in ASSETS:
            for p in pats:
                src, dst = os.path.join(SD, sub, p % t), os.path.join(SD, sub, p % n)
                if os.path.exists(src):
                    out.append((src, dst))
    return out


def _write(new):
    cur = {k: C.rd(p) for k, p in FILES.items()}
    changed = [k for k in new if new[k] != cur[k]]
    for k in changed:
        C.backup(FILES[k])
        C.wr(FILES[k], new[k])
    if changed:
        for b in BINS:
            if os.path.exists(b):
                os.remove(b)
    return changed


def apply(dry=False):
    cur = {k: C.rd(p) for k, p in FILES.items()}
    new = plan(cur)
    cp = [(s, d) for s, d in _assets() if not os.path.exists(d)]
    if dry:
        return f"factions: would change {[k for k in new if new[k] != cur[k]]}, copy {len(cp)} assets"
    changed = _write(new)
    m = C.load_manifest()
    done = m.setdefault("factions_assets", [])
    for s, d in cp:
        shutil.copy2(s, d)
        done.append(os.path.relpath(d, C.SS))
    C.save_manifest(m)
    return f"factions: changed {changed}, copied {len(cp)} assets"


def remove():
    cur = {k: C.rd(p) for k, p in FILES.items()}
    changed = _write(unplan(cur))
    m = C.load_manifest()
    for rel in m.pop("factions_assets", []):
        p = os.path.join(C.SS, rel)
        if os.path.exists(p):
            os.remove(p)
    C.save_manifest(m)
    return f"factions: removed from {changed}"
