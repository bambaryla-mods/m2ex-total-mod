"""ME plan 2, unit task: EDU blocks, recruit lines, texts, cards and sound names for the 56 gun units, into a STAGE folder.
usage: python guns_units.py <stage_dir>        (run guns_models.py first: cards are rendered from the staged models)

Writes in <stage>:
  edu_new.txt           the new EDU blocks (gun_<people>_<kind>), LF endings (install converts to the file's own)
  edu_changes.json      {type: {"before": block, "after": block}} for re-modelled units and re-crewed artillery
  edb_lines.json        [{"template", "key": [building, level n], "after": template line, "line": new line}]
  recruit_lines.txt     the same, readable
  text.json             {"add": [[key, text]...], "set": [[key, text]...]} for text/export_units.txt (UTF-16)
  sound_names.json      {"Handgunners": [...new gun types], "NE Cannon": [...new cannons]} for events_patch.py
  units.json            the full per-unit table (names, officers, stats, cards)
  fief_resources.json   {fief_<key>: [provinces]} static hidden resources the install adds to descr_regions
  guns_built.json       {people key: [EDU type of its crew/cannon, arquebusiers, riflemen]} - plan 4b reads it
  texture_rows.json     rows the install adds to existing models (owner/merc rows the staged units need)
  names.md              one table for the user
  files/ui/...          unit cards (rendered) and info pictures
Stats: re-modelled units keep theirs; a new unit whose faction already has a gun unit of its kind copies that unit's
stat lines; otherwise faction_gunmen's rule (template baseline x the faction's infantry ratio; new factions take their
template faction's ratio, Lindon/Noldor x1.25 men), prices normalised to strength by the same rule."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
import guns_plan as gpn
import faction_gunmen as fg
import engine_rules as er
import unit_templates as ut

SD = gpn.SD
ELVES = {"eldar", "galadhrim", "silvan", "lindon", "noldor"}
ORCS = {"uruks", "yrch", "goblins", "ondonti", "scros"}
DESC = {"arq": "{noun} of {people} trained to the arquebus, keeping a sidearm for close work.",
        "rifle": "{noun} of {people} armed with the rifle, fighting with the bayonet when the enemy closes.",
        "crew": "A heavy cannon that batters walls and ploughs through massed ranks. Crewed by {people} gunners."}
SHORT = {"arq": "Arquebusiers with a sidearm.", "rifle": "Riflemen who fight with the bayonet.", "crew": "Cannon"}
_c = {}


def noun(fac):
    return "Elves" if fac in ELVES else "Orcs" if fac in ORCS else "Men"


def norm(b):
    return b.replace("\r\n", "\n").rstrip("\n") + "\n"


def _sub(b, key, val, count=1):
    return re.sub(rf"(?m)^({key}[ \t]+)[^\n]*$", lambda m: m.group(1) + val, b, count=count)


def ratios():
    if "R" not in _c:
        _c["R"] = fg.faction_ratios(gpn.rd(gpn.EDU))
    return _c["R"]


def ratio(fac):
    R = ratios()
    if fac in gpn.TEMPLATE_FACTION:
        r = dict(R[gpn.TEMPLATE_FACTION[fac]])
        r["men"] *= gpn.NEW_MEN.get(fac, 1.0)
        return r
    return R[fac]


def has_row(model, fac):
    e = gpn.models().get(model.lower())
    return bool(e) and fac in {r[0] for r in e["tex"]}


def officer_sets(fac, source_model=None, from_type=None, own=None):
    """Candidate officer lists, best first: the unit the model came from, the faction's own gun unit, the new
    faction's officer set (build_new_units.OFFICERS), the faction's first recruitable infantry with officers."""
    B = gpn.blocks()
    sets = []
    for t, b in B.items():
        if fac in gpn._lst(b, "ownership") and (t == from_type or (source_model and gpn.look_model(b) == source_model)):
            sets.append(re.findall(r"(?m)^officer[ \t]+(\S+)", b))
    if own:
        sets.append(re.findall(r"(?m)^officer[ \t]+(\S+)", B[own]))
    try:
        import build_new_units as bnu
        if fac in bnu.OFFICERS:
            sets.append(list(bnu.OFFICERS[fac]["foot"]))
    except Exception:
        pass
    for t, b in B.items():
        if gpn._lst(b, "ownership")[:1] == [fac] and gpn._get(b, "category") == "infantry" and t in gpn.recruited():
            o = re.findall(r"(?m)^officer[ \t]+(\S+)", b)
            if o:
                sets.append(o)
    return [s for s in sets if s]


def officers_for(fac, **kw):
    """The first candidate set whose every officer has a texture row for the faction and fits on foot; else the
    first set filtered down to those that do."""
    sets = officer_sets(fac, **kw)
    ok = lambda o: has_row(o, fac) and er.officers_fitting([o], "")
    for s in sets:
        if all(ok(o) for o in s):
            return s
    for s in sets:
        f = [o for o in s if ok(o)]
        if f:
            return f
    return []


def _set_officers(b, offs):
    b = re.sub(r"(?m)^officer[ \t][^\n]*\n", "", b)
    return re.sub(r"(?m)^(soldiers?[ \t][^\n]*\n)", lambda m: m.group(1) + "".join(f"officer          {o}\n" for o in offs), b, count=1)


def _set_models(b, model):
    sol = gpn._lst(b, "soldier")
    b = _sub(b, "soldier", ", ".join([model] + sol[1:]))
    n = max(1, len(gpn._lst(b, "armour_ug_models")))
    if gpn._get(b, "armour_ug_models"):
        b = _sub(b, "armour_ug_models", ", ".join([model] * n))
    return b


def new_block(u, crew_from=None):
    B = gpn.blocks()
    tpl = u["template"]
    b = norm(B[tpl])
    b = re.sub(r"^type[ \t]+[^\n]*", f"type             {u['type']}", b, count=1)
    b = _sub(b, "dictionary", u["dictionary"])
    b = _set_models(b, u["crew"] if u["kind"] == "crew" else u["model"])
    b = _sub(b, "ownership", u["faction"])
    own_same = gpn._lst(B[tpl], "ownership") == [u["faction"]]
    stats = "template"
    if u["kind"] != "crew" and not own_same:
        men, lines = fg.scaled_lines("ARQ" if u["kind"] == "arq" else "RIFLE", ratio(u["faction"]))
        b = fg.apply_stats(b, men, lines)
        stats = "faction_gunmen"
    if u["kind"] == "crew":
        offs = [] if u["key"] in gpn.NO_CREW_OFFICERS else             officers_for(u["faction"], from_type=crew_from, own=gpn._own_artillery(u["faction"]))
    else:
        offs = officers_for(u["faction"], source_model=u["source_model"], own=gpn._own_gun_unit(u["faction"]))
    b = _set_officers(b, offs)
    return b, offs, stats


def recruit_lines(u):
    lines = gpn.rd(gpn.EDB).split("\n")
    out = []
    for key, ty, l in ut.slots(lines):
        if ty == u["recruit_template"]:
            line = ut.copy_line(l.rstrip("\r"), ty, u["type"], u["faction"]).rstrip("\r")
            if u["key"] in gpn.FIEF:                     # a Gondor fief's guns: only in that fief (user 2026-11-25)
                line = line.rstrip() + f" and hidden_resource {gpn.FIEF[u['key']]}"
            out.append({"template": ty, "key": list(key), "after": l.strip(), "line": line})
    return out


def texture_rows(blocks, staged):
    """Rows the install adds to EXISTING models used by the staged blocks (officers mostly): every owner, plus 'merc'
    for mercenary_unit units (those render with the merc row; plan-1 rule: a missing officer row is fatal in battle).
    A missing row copies the owner faction's row, else the model's first."""
    out, seen = [], set()
    for b in blocks:
        own = gpn._lst(b, "ownership")
        need = own + (["merc"] if "mercenary_unit" in gpn._get(b, "attributes") else [])
        ms = [gpn._lst(b, "soldier")[0]] + gpn._lst(b, "armour_ug_models") + re.findall(r"(?m)^officer[ \t]+(\S+)", b)
        for m in ms:
            if m in staged:
                continue
            e = gpn.models().get(m.lower())
            if not e or not e["tex"]:
                continue
            have = {r[0] for r in e["tex"]}
            for f in need:
                if f not in have and (m.lower(), f) not in seen:
                    seen.add((m.lower(), f))
                    src = next((r[0] for r in e["tex"] if r[0] in own), e["tex"][0][0])
                    out.append({"model": e["name"], "faction": f, "from": src})
    return out


def main(stage):
    from guns_cards import card_image, staged_entries
    import dac_import as di, medm_import as mi
    stage = os.path.abspath(stage)
    X = gpn.plan()
    E = staged_entries(stage)
    crews = {c["name"]: c for c in X["crews"]}
    new_blocks, changes, edb, add, setx, sounds, table = [], {}, [], [], [], {"Handgunners": [], "NE Cannon": []}, []
    files = os.path.join(stage, "files")

    def put(rel, src=None, img=None):
        dst = os.path.join(files, *rel.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if img is not None:
            fg.save_card(img, dst)
        else:
            shutil.copy2(src, dst)
        return rel

    for u in X["units"]:
        B = gpn.blocks()
        row = {k: u.get(k) for k in ("key", "kind", "status", "faction", "people", "type", "dictionary", "name", "model",
                                     "source_dac", "source_model", "template", "recruit_template")}
        if u["status"] == "remodel":
            before = norm(B[u["type"]])
            after = _set_models(before, u["crew"] if u["kind"] == "crew" else u["model"])
            changes[u["type"]] = {"before": before, "after": after}
            row["officers"] = re.findall(r"(?m)^officer[ \t]+(\S+)", after)
            row["stats"] = "kept"
            if u["name"] != u["old_name"]:
                setx += [[u["dictionary"], u["name"]],
                         [u["dictionary"] + "_descr", DESC[u["kind"]].format(noun=noun(u["faction"]), people=u["people"])]]
        else:
            cf = crews[u["crew"]].get("from_type") if u["kind"] == "crew" else None
            b, offs, how = new_block(u, cf)
            new_blocks.append(b)
            row["officers"], row["stats"] = offs, how
            edb += recruit_lines(u)
            add += [[u["dictionary"], u["name"]],
                    [u["dictionary"] + "_descr", DESC[u["kind"]].format(noun=noun(u["faction"]), people=u["people"])],
                    [u["dictionary"] + "_descr_short", SHORT[u["kind"]]]]
            sounds["NE Cannon" if u["kind"] == "crew" else "Handgunners"].append(u["type"])
        # cards
        cards = []
        dic, fac = u["dictionary"], u["faction"]
        if u["kind"] != "crew":
            img = card_image(E[u["model"]], stage)
            cards += [put(f"ui/units/{fac}/#{dic}.tga", img=img), put(f"ui/units/mercs/#{dic}.tga", img=img)]
            if u["status"] == "new":
                d = di.dac_unit(u["source_dac"])
                info = mi.card_paths(di.DAC_MOD, d["dictionary"], d["slot"])[1]
                if info:
                    cards.append(put(f"ui/unit_info/{fac}/{dic}_info.tga", info))
        elif u["status"] == "new":
            tdic = gpn._get(B[gpn.CANNON_TEMPLATE], "dictionary")
            for sub, pat, dsts in (("units", f"#{tdic}.tga", (fac, "mercs")), ("unit_info", f"{tdic}_info.tga", (fac,))):
                src = next((os.path.join(SD, "ui", sub, d, pat) for d in ("mercs", "uruks", "commonwealth", "merc")
                            if os.path.exists(os.path.join(SD, "ui", sub, d, pat))), None)
                for d in dsts:
                    if src:
                        cards.append(put(f"ui/{sub}/{d}/{pat.replace(tdic, dic)}", src))
        row["cards"] = cards
        if u["kind"] == "crew":
            c = crews[u["crew"]]
            row["crew_source"] = f"{c['origin']}: {c['model']} ({c.get('from_type') or 'DaC siege crew'})"
        table.append(row)
    for r in X["recrew"]:
        before = norm(gpn.blocks()[r["type"]])
        changes[r["type"]] = {"before": before, "after": _set_models(before, r["new_crew"])}
    rows = texture_rows(new_blocks + [v["after"] for v in changes.values()], E)
    os.makedirs(stage, exist_ok=True)
    w = lambda n, s: open(os.path.join(stage, n), "w", encoding="utf-8", newline="\n").write(s)
    w("texture_rows.json", json.dumps(rows, indent=1))
    w("edu_new.txt", "\n".join(new_blocks))
    w("edu_changes.json", json.dumps(changes, indent=1, ensure_ascii=False))
    w("edb_lines.json", json.dumps(edb, indent=1, ensure_ascii=False))
    w("recruit_lines.txt", "\n".join(f"[{e['key'][0]} #{e['key'][1]}] after: {e['after']}\n    + {e['line'].strip()}" for e in edb) + "\n")
    w("text.json", json.dumps({"add": add, "set": setx}, indent=1, ensure_ascii=False))
    w("sound_names.json", json.dumps(sounds, indent=1))
    w("fief_resources.json", json.dumps(gpn.fief_provinces(), indent=1))   # static region tags (user 2026-11-25)
    w("units.json", json.dumps({"units": table, "recrew": X["recrew"]}, indent=1, ensure_ascii=False))
    built = {}                                           # plan 4b's input (me_build/guns_built.json after install)
    for t in table:
        built.setdefault(t["key"], []).append(t["type"])
    w("guns_built.json", json.dumps(built, indent=1))
    md = ["# ME gun units (plan 2, staged)", "", "| People | Faction | Kind | Status | EDU type | Display name | Model | Source | Stats | Officers |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for t in table:
        src = t.get("source_model") or t.get("crew_source")
        md.append(f"| {t['people']} | {t['faction']} | {t['kind']} | {t['status']} | `{t['type']}` | {t['name']} | `{t['model']}` | "
                  f"{t.get('source_dac') or ''} `{src}` | {t['stats']} | {', '.join(t['officers'])} |")
    md += ["", "## Existing artillery re-crewed", "", "| Unit | Old crew | New crew |", "|---|---|---|"]
    md += [f"| {r['type']} | `{r['old_crew']}` | `{r['new_crew']}` |" for r in X["recrew"]]
    w("names.md", "\n".join(md) + "\n")
    print(f"new blocks {len(new_blocks)}, changed blocks {len(changes)}, recruit lines {len(edb)}, text add {len(add)} set {len(setx)}")


if __name__ == "__main__":
    main(sys.argv[1])
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
