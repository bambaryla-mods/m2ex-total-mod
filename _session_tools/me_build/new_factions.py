"""ME plan 1, Task 2.1: the 8 new factions, landless (`spawned_on_event` + `dead_until_resurrected`, the pattern the
pre-rehome arrivals used), each cloned from a template faction everywhere the data enumerates factions (generalised from
add_faction.py, which added the Svartalfar). Also: max_factions 40, EDB culture lists, our `galadhrim` shown as Galadhrim.
usage: python new_factions.py [--dry]      backup: data/_backup_me_factions_2026-11-24
Attitudes live in attitudes.py (edited by hand); run gen_ai_db_ex.py --apply and apply_attitudes.py --apply afterwards.
Realm-title rulesets (gen_realms) wait for plan 4 (no land yet); letter voices fall back to PLAIN until plan 3/5."""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
STRAT = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign")
BACKUP = os.path.join(SD, "_backup_me_factions_2026-11-24")
sys.path.insert(0, HERE)
from build_new_units import TEMPLATE_FACTION

NEW = ["lindon", "noldor", "scros", "duergar", "dunland", "variags", "anduin", "rhudaur"]
TEMPLATE = {n: TEMPLATE_FACTION[n] for n in NEW}
NAMES = {"lindon": "Lindon", "noldor": "Noldor", "scros": "Scros", "duergar": "Duergar", "dunland": "Dunland",
         "variags": "Variags", "anduin": "Anduin Vale", "rhudaur": "Rhudaur"}
COLOURS = {  # (primary, secondary) - Claude's calls, distinct from their templates
    "lindon": ((30, 90, 160), (200, 220, 240)), "noldor": ((120, 20, 40), (230, 200, 120)),
    "scros": ((40, 60, 90), (150, 160, 170)), "duergar": ((60, 40, 30), (180, 120, 60)),
    "dunland": ((90, 110, 60), (220, 200, 150)), "variags": ((150, 90, 30), (240, 200, 120)),
    "anduin": ((50, 110, 50), (220, 220, 190)), "rhudaur": ((70, 70, 80), (170, 40, 40))}
GALADHRIM = ("galadhrim", "Noldor", "Galadhrim")
FILES = {
    "smf": os.path.join(SD, "descr_sm_factions.txt"), "strat": os.path.join(STRAT, "descr_strat.txt"),
    "dn": os.path.join(SD, "descr_names.txt"), "exp": os.path.join(SD, "text", "expanded.txt"),
    "char": os.path.join(SD, "descr_character.txt"), "mstrat": os.path.join(SD, "descr_model_strat.txt"),
    "stand": os.path.join(SD, "descr_faction_standing.txt"), "acc": os.path.join(SD, "descr_sounds_accents.txt"),
    "music": os.path.join(SD, "world", "maps", "base", "descr_sounds_music_types.txt"),
    "sdb": os.path.join(SD, "descr_sounds_db.xml"), "lbc": os.path.join(SD, "descr_lbc_db.txt"),
    "off": os.path.join(SD, "descr_offmap_models.txt"), "mt": os.path.join(SD, "descr_movies_tracks.xml"),
    "fm": os.path.join(STRAT, "descr_faction_movies.xml"), "win": os.path.join(STRAT, "descr_win_conditions.txt"),
    "edb": os.path.join(SD, "export_descr_buildings.txt"), "ex": os.path.join(SD, "descr_ex.txt")}
UTF16 = {"exp"}
BINS = [os.path.join(SD, "text", "expanded.txt.strings.bin"), os.path.join(SD, "text", "names.txt.strings.bin")]
ASSETS = (("banners/textures", ["faction_banner_%s.texture", "faction_banner_%s_trans.texture", "royal_banner_%s.texture"]),
          ("menu/symbols/fe_buttons_24", ["symbol24_%s.tga", "symbol24_%s_grey.tga", "symbol24_%s_roll.tga", "symbol24_%s_select.tga"]),
          ("menu/symbols/fe_buttons_48", ["symbol48_%s.tga", "symbol48_%s_grey.tga", "symbol48_%s_roll.tga", "symbol48_%s_select.tga"]),
          ("menu/symbols/fe_symbols_80", ["%s.tga"]), ("menu/symbols/fe_faction_units", ["%s.tga"]), ("ui/faction_symbols", ["%s.tga"]),
          ("ui/captain banners", ["captain_card_%s.tga", "captain_card_%s_rebel.tga", "captain_portrait_%s.tga", "captain_portrait_%s_rebel.tga"]),
          ("ui/captain banners/dead", ["captain_card_%s.tga"]))


def read(k, path):
    raw = open(path, "rb").read()
    return raw.decode("utf-16") if k in UTF16 else raw.decode("latin-1")


def _nl(t):
    return "\r\n" if "\r\n" in t else "\n"


def _has(t, pat):
    return re.search(pat, t) is not None


def plan_texts(files, texts=None):
    """New text of every file (idempotent: a faction already present is left alone)."""
    T = {k: (texts[k] if texts and k in texts else read(k, p)) for k, p in files.items()}
    out = dict(T)
    for n in NEW:
        t = TEMPLATE[n]
        # descr_sm_factions: clone the template block, insert before slave
        s = out["smf"]
        if not _has(s, rf"(?m)^faction\s+{n}\b"):
            m = re.search(rf"(?ms)^faction\t+{t}\b[^\r\n]*\r?\n.*?(?=^faction\t|\Z)", s)
            nb = re.sub(rf"^(faction\t+){t}\b[^\r\n]*", lambda q: q.group(1) + f"{n}, spawned_on_event", m.group(0), count=1)
            nb = re.sub(r"(?m)^(primary_colour\s+).*?(\r?)$", lambda q: q.group(1) + "red %d, green %d, blue %d" % COLOURS[n][0] + q.group(2), nb)
            nb = re.sub(r"(?m)^(secondary_colour\s+).*?(\r?)$", lambda q: q.group(1) + "red %d, green %d, blue %d" % COLOURS[n][1] + q.group(2), nb)
            i = re.search(r"(?m)^faction\t+slave\b", s).start()
            out["smf"] = s[:i] + nb + s[i:]
        # descr_strat: landless block before slave + nonplayable
        s = out["strat"]
        nl = _nl(s)
        if not _has(s, rf"(?m)^faction\t{n},"):
            nm = re.search(r"(?ms)^nonplayable\r?\n(.*?)^end", s)
            s = s[:nm.end(1)] + f"\t{n}{nl}" + s[nm.end(1):]
            fb = f"faction\t{n}, balanced smith random{nl}ai_label\t\tdefault{nl}dead_until_resurrected{nl}denari\t10000{nl}denari_kings_purse\t5000{nl}{nl}"
            i = s.index("faction\tslave")
            out["strat"] = s[:i] + fb + s[i:]
        # descr_names: clone the template's name block
        s = out["dn"]
        if not _has(s, rf"(?m)^faction:\s*{n}\s*$"):
            parts = re.split(r"(?m)^(?=faction:\s*\S+)", s)
            blk = next(p for p in parts[1:] if re.match(rf"faction:\s*{t}\s*$", p.split("\n")[0].strip()))
            nb = re.sub(r"^faction:\s*\S+", f"faction: {n}", blk, count=1)
            k = s.index(blk) + len(blk)
            out["dn"] = s[:k] + nb + s[k:]
        # expanded.txt: clone every key carrying the template token
        s = out["exp"]
        tok, nt = t.upper(), n.upper()
        if not _has(s, rf"(?m)^\{{{nt}\}}"):
            tname = re.search(rf"(?m)^\{{{tok}\}}([^\r\n]*)", T["exp"]).group(1)
            add = []
            for mm in re.finditer(r"(?m)^\{([^}]*)\}([^\r\n]*)", T["exp"]):
                kk, v = mm.group(1), mm.group(2)
                if not re.search(rf"(^|_){tok}(_|$)", kk):
                    continue
                key = re.sub(rf"(^|_){tok}(_|$)", lambda q: q.group(1) + nt + q.group(2), kk, count=1)
                add.append("{%s}%s" % (key, NAMES[n] if kk == tok else v.replace(tname, NAMES[n])))
            out["exp"] = s.rstrip("\r\n") + "\r\n" + "\r\n".join(add) + "\r\n"
        # descr_character: clone the template's sub-block of every character type
        s = out["char"]
        if not _has(s, rf"(?m)^faction[ \t]+{n}\b"):
            out["char"] = re.sub(rf"(?ms)^faction[ \t]+{t}[ \t]*\r?\n.*?(?=^faction[ \t]|^type[ \t]|\Z)",
                                 lambda q: q.group(0) + re.sub(rf"(?m)^(faction[ \t]+){t}\b", lambda r: r.group(1) + n, q.group(0)), s)
        # descr_model_strat texture lines, per model block (some blocks already carry a line for a new id)
        blocks = re.split(r"(?m)^(?=type\s)", out["mstrat"])
        for bi, blk in enumerate(blocks):
            if re.search(rf"(?m)^texture[ \t]+{t},", blk) and not re.search(rf"(?m)^texture[ \t]+{n},", blk):
                blocks[bi] = re.sub(rf"(?m)^(texture[ \t]+){t}(,[^\r\n]*)(\r?\n)",
                                    lambda q: q.group(0) + q.group(1) + n + q.group(2) + q.group(3), blk)
        out["mstrat"] = "".join(blocks)
        # faction lists: standing, accents, music, sounds db
        s = out["stand"]
        if not _has(s, rf"\b{n}\b"):
            out["stand"] = re.sub(rf"(factions \{{[^}}]*?\b{t})\b(?!_)", lambda q: q.group(1) + ", " + n, s)
        s = out["acc"]
        if not _has(s, rf"\b{n}\b"):
            out["acc"] = re.sub(rf"(?m)^(\s*factions [^\r\n]*\b{t})\b", lambda q: q.group(1) + ", " + n, s, count=1)
        s = out["music"]
        if not _has(s, rf"\b{n}\b"):
            out["music"] = re.sub(rf"(?m)^(factions [^\r\n]*\b{t})\b", lambda q: q.group(1) + " " + n, s, count=1)
        s = out["sdb"]
        if f"<Faction>{n}</Faction>" not in s:
            out["sdb"] = re.sub(rf"([ \t]*)<Faction>{t}</Faction>(\r?\n)", lambda q: q.group(0) + q.group(1) + f"<Faction>{n}</Faction>" + q.group(2), s)
        # loading-screen / offmap / movie blocks
        s = out["lbc"]
        m = re.search(rf"(?ms)^faction {t}\r?\n.*?(?=^faction |\Z)", s)
        if m and not _has(s, rf"(?m)^faction {n}\r?$"):
            out["lbc"] = s[:m.end()] + m.group(0).replace(f"faction {t}", f"faction {n}", 1) + s[m.end():]
        s = out["off"]
        m = re.search(rf"(?ms)^[ \t]*faction {t}\r?\n[ \t]*\{{.*?\}}\r?\n", s)
        if m and not _has(s, rf"(?m)^[ \t]*faction {n}\r?$"):
            out["off"] = s[:m.end()] + m.group(0).replace(f"faction {t}", f"faction {n}", 1) + s[m.end():]
        s = out["mt"]
        if f'name="{n}"' not in s:
            out["mt"] = re.sub(rf'(?ms)([ \t]*)<faction name="{t}">.*?</faction>\r?\n', lambda q: q.group(0) + q.group(0).replace(f'name="{t}"', f'name="{n}"'), s)
        s = out["fm"]
        if f"<name>{n}</name>" not in s:
            out["fm"] = re.sub(rf"(?ms)([ \t]*)<faction>\s*<name>{t}</name>.*?</faction>\r?\n",
                               lambda q: q.group(0) + q.group(0).replace(f"<name>{t}</name>", f"<name>{n}</name>"), s, count=1)
        # win conditions: the template's block (its regions; plan 4 sets real ones once the map exists)
        s = out["win"]
        if not _has(s, rf"(?m)^{n}\r?$"):
            m = re.search(rf"(?ms)^{t}\r?\n(hold_regions.*?)(\r?\n\r?\n)", s)
            i = s.index("slave" + _nl(s) + "hold_regions")
            out["win"] = s[:i] + n + _nl(s) + m.group(1) + m.group(2) + s[i:]
        # EDB: every faction list (not recruit lines) that has the template gets the new faction
        lines = out["edb"].split("\n")
        for j, l in enumerate(lines):
            if "factions {" in l and "recruit_pool" not in l:
                inner = re.search(r"factions\s*\{([^}]*)\}", l)
                toks = inner.group(1).replace(",", " ").split()
                if t in toks and n not in toks:
                    lines[j] = l[:inner.start(1)] + re.sub(rf"\b{t},", f"{t}, {n},", inner.group(1), count=1) + l[inner.end(1):]
        out["edb"] = "\n".join(lines)
    out["ex"] = re.sub(r"(?m)^max_factions\s+(\d+)", lambda q: f"max_factions {max(40, int(q.group(1)))}", out["ex"])   # never lower (the horde split raised it to 52)
    # our galadhrim are shown as Galadhrim
    key, old, new = GALADHRIM
    out["exp"] = re.sub(rf"(?m)^(\{{(?:EMT_)?{key.upper()}(?:_[^}}]*)?\}})([^\r\n]*)",
                        lambda q: q.group(1) + q.group(2).replace(old, new), out["exp"])
    return out


def assets():
    """(src, dst) copies of banner / symbol / captain-card files from each template."""
    out = []
    for n, t in TEMPLATE.items():
        for sub, pats in ASSETS:
            for p in pats:
                src = os.path.join(SD, sub, p % t)
                dst = os.path.join(SD, sub, p % n)
                if os.path.exists(src) and not os.path.exists(dst):
                    out.append((src, dst))
    return out


def main(dry):
    out = plan_texts(FILES)
    changed = [k for k in out if out[k] != read(k, FILES[k])]
    cp = assets()
    print("files changed:", changed, "| assets to copy:", len(cp), "(dry)" if dry else "")
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    for k in changed:
        dst = os.path.join(BACKUP, os.path.basename(FILES[k]))
        if not os.path.exists(dst):
            shutil.copy2(FILES[k], dst)
        if k in UTF16:
            open(FILES[k], "wb").write(b"\xff\xfe" + out[k].encode("utf-16-le"))
        else:
            open(FILES[k], "wb").write(out[k].encode("latin-1"))
    for src, dst in cp:
        shutil.copy2(src, dst)
    open(os.path.join(BACKUP, "added_assets.txt"), "a", encoding="utf-8").write("\n".join(d for _, d in cp) + "\n")
    for b in BINS:
        if os.path.exists(b):
            os.remove(b)
    print("applied")


if __name__ == "__main__":
    main("--dry" in sys.argv)
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
