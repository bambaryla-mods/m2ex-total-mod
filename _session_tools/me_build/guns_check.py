"""ME plan 2: static checks of the staged gun units against the engine rules learned in plan 1 (read-only).
usage: python guns_check.py <stage_dir>       prints one line per check: PASS/FAIL name: detail
checks(stage) -> [(name, ok, detail)] is what guns_tests.py asserts."""
import os, re, sys, json, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
import guns_plan as gpn
import guns_people as gp
import guns_mesh
import modeldb as mdb
import dac_import as di
import engine_rules as er
import unit_templates as ut
from build_models import weapon_kind

SD = gpn.SD
SCHOOL_REQ = re.compile(r"(?<!not )hidden_resource school_(polonus|romanus|britonus|burgher|native)\b")


def _stage(stage):
    S = {"dir": stage}
    rdj = lambda n: json.load(open(os.path.join(stage, n), encoding="utf-8"))
    S["units"] = rdj("units.json")
    S["changes"] = rdj("edu_changes.json")
    S["edb"] = rdj("edb_lines.json")
    S["text"] = rdj("text.json")
    S["sounds"] = rdj("sound_names.json")
    S["models"] = rdj("models.json")
    S["rows"] = rdj("texture_rows.json")
    body = open(os.path.join(stage, "modeldb_entries.txt"), encoding="latin-1", newline="").read()
    live = open(gpn.DB, encoding="latin-1", newline="").read()
    c, (c0, c1), E = mdb.parse(live)
    S["live_text"], S["live_count"], S["live_E"] = live, c, E
    S["entries"] = mdb.parse(live[:E[0]["span"][0]] + body)[2]
    S["body"] = body
    nb = open(os.path.join(stage, "edu_new.txt"), encoding="utf-8").read()
    S["new_blocks"] = {re.match(r"type\s+(\S+)", b).group(1): b for b in re.split(r"\n(?=type\s)", nb) if b.startswith("type")}
    return S


def _res(stage, rel):
    p = os.path.join(stage, "files", *rel.split("/"))
    return p if os.path.exists(p) else os.path.join(SD, *rel.split("/"))


def _dims(path):
    h = open(path, "rb").read(256)
    i = h.find(b"DDS ")
    if i < 0:
        return None
    hh, ww = struct.unpack("<II", h[i + 12:i + 20])
    return ww, hh


def _all_models(S):
    out = {}
    for e in S["live_E"]:
        out.setdefault(e["name"].lower(), e)
    for e in S["entries"]:
        out[e["name"].lower()] = e
    return out


def _staged_blocks(S):
    """every block the install writes: new blocks + the 'after' of each changed block."""
    out = dict(S["new_blocks"])
    out.update({t: v["after"] for t, v in S["changes"].items()})
    return out


def checks(stage):
    stage = os.path.abspath(stage)
    S = _stage(stage)
    R = []
    add = lambda n, ok, d: R.append((n, bool(ok), d))
    U = S["units"]["units"]
    kinds = {k: sum(1 for u in U if u["kind"] == k) for k in ("crew", "arq", "rifle")}
    add("counts", kinds == {"crew": 22, "arq": 22, "rifle": 12} and len(U) == 56 and len(S["new_blocks"]) == 42
        and len(S["changes"]) == 30, f"{kinds}, total {len(U)}, new blocks {len(S['new_blocks'])}, changed blocks {len(S['changes'])}")
    names = [e["name"] for e in S["entries"]]
    live_names = {e["name"].lower() for e in S["live_E"]}
    clash = [n for n in names if n.lower() in live_names]
    body = S["live_text"]
    c0, c1 = mdb.parse(body)[1]
    merged = body[:c0] + str(S["live_count"] + len(names)) + body[c1:] + ("" if body.endswith("\r\n") else " \r\n") + S["body"]
    c2, _, E2 = mdb.parse(merged)
    add("modeldb_append", not clash and len(set(names)) == len(names) and c2 == S["live_count"] + len(names)
        and len(E2) + 1 == c2, f"{len(names)} entries, clashes {clash}, merged count {c2} / parsed {len(E2) + 1}")
    # files exist, meshes round-trip, DDS headers, sides multiple of 4
    missing, bad_mesh, bad_dds, bad_side, nfiles = [], [], [], [], 0
    for e in S["entries"]:
        paths = [p for p, _ in e["lods"]] + [x for r in e["tex"] for x in r[1:3]] + [x for r in e["att"] for x in r[1:3]]
        for p in set(paths):
            q = _res(stage, p)
            if not os.path.exists(q):
                missing.append(f"{e['name']}: {p}")
                continue
            nfiles += 1
            if p.endswith(".mesh"):
                try:
                    m = guns_mesh.Mesh(q)
                    if m.tobytes() != open(q, "rb").read() or max(max(t) for g in m.groups for t in g.tris) >= m.N:
                        bad_mesh.append(p)
                except Exception as ex:
                    bad_mesh.append(f"{p}: {ex}")
            elif p.endswith(".texture"):
                prob = di.check_dds(q)
                if prob:
                    bad_dds.append(prob)
                d = _dims(q)
                if d and (d[0] % 4 or d[1] % 4):
                    bad_side.append(f"{p} {d}")
    add("files_exist", not missing, f"{nfiles} referenced files found; missing {missing[:5]}")
    add("meshes_roundtrip", not bad_mesh, f"bad {bad_mesh[:5]}")
    add("dds_headers", not bad_dds, f"bad {bad_dds[:5]}")
    add("texture_sides_multiple_of_4", not bad_side, f"bad {bad_side[:5]}")
    # skeletons: exact spelling for pskel/sskel, attachment skeletons exist
    exact = set(di.ss_skeleton_case().values())
    lower = {x.lower() for x in exact}
    bad_sk, bad_att = [], []
    for e in S["entries"]:
        for q in e["mounts"]:
            for s in (q["pskel"], q["sskel"]):
                if s and s not in exact:
                    bad_sk.append(f"{e['name']}: {s}")
            for s in q["pri"] + q["sec"]:
                if s and s.lower() not in lower:
                    bad_att.append(f"{e['name']}: {s}")
    add("skeleton_exact_spelling", not bad_sk, f"bad {bad_sk[:5]}")
    add("attachment_skeletons_exist", not bad_att, f"bad {bad_att[:5]}")
    # texture rows for every owner (+ merc for mercenary_unit) on soldier, looks AND officers
    M = _all_models(S)
    for r in S["rows"]:                                  # rows the install adds to existing models (texture_rows.json)
        e = M[r["model"].lower()]
        src = next(x for x in e["tex"] if x[0] == r["from"])
        e["tex"] = e["tex"] + [(r["faction"],) + tuple(src[1:])]
        if e["att"]:
            a = next(x for x in e["att"] if x[0] == r["from"])
            e["att"] = e["att"] + [(r["faction"],) + tuple(a[1:])]
    B = _staged_blocks(S)
    gaps, unknown = [], []
    for t, b in B.items():
        own = gpn._lst(b, "ownership")
        need = own + (["merc"] if "mercenary_unit" in gpn._get(b, "attributes") else [])
        ms = [gpn._lst(b, "soldier")[0]] + gpn._lst(b, "armour_ug_models") + re.findall(r"(?m)^officer[ \t]+(\S+)", b)
        for m in ms:
            e = M.get(m.lower())
            if not e:
                unknown.append(f"{t}: {m}")
                continue
            have = {r[0] for r in e["tex"]}
            lack = [f for f in need if f not in have]
            if lack:
                gaps.append(f"{t}: {m} lacks {lack}")
            if e["att"] and [f for f in need if f not in {r[0] for r in e["att"]}]:
                gaps.append(f"{t}: {m} attachment rows lack {[f for f in need if f not in {r[0] for r in e['att']}]}")
    add("models_exist", not unknown, f"unknown {unknown[:5]}")
    add("texture_rows_every_owner_incl_officers", not gaps, f"gaps {gaps[:5]}")
    el = er.elephant_mounts()
    eo = [t for t, b in B.items() if gpn._get(b, "mount").lower() in el and re.search(r"(?m)^officer[ \t]", b)]
    add("no_officers_on_elephant_mounts", not eo, f"bad {eo}")
    unfit = []
    for t, b in B.items():
        offs = re.findall(r"(?m)^officer[ \t]+(\S+)", b)
        need = er.mount_classes().get(gpn._get(b, "mount").lower(), "none") if gpn._get(b, "mount") else "none"
        for o in offs:
            if need not in {q["type"].lower() for q in M[o.lower()]["mounts"]}:
                unfit.append(f"{t}: {o}")
    add("officers_fit_the_mount", not unfit, f"bad {unfit[:5]}")
    # soldier skeleton matches the weapon
    wrong = []
    by_type = {u["type"]: u for u in U}
    recrew_old = {r["type"]: r for r in S["units"]["recrew"]}
    for t, b in B.items():
        sol = gpn._lst(b, "soldier")[0]
        q = M[sol.lower()]["mounts"][0]
        pri, sec = gpn._lst(b, "stat_pri"), gpn._lst(b, "stat_sec")
        u = by_type.get(t)
        kind = u["kind"] if u else "crew"
        if kind in ("arq", "rifle"):
            if weapon_kind(q["pskel"]) != "gun" or "musket_bullet" not in pri or "missile_gunpowder" not in pri:
                wrong.append(f"{t}: primary {q['pskel']} / {pri[2:7]}")
            want = "pike" if kind == "rifle" else "?"
            if kind == "rifle" and (weapon_kind(q["sskel"]) != "pike" or sec[8] != "spear"):
                wrong.append(f"{t}: rifle secondary {q['sskel']} / {sec[8]}")
            if kind == "arq" and ("non_shield" not in q["sskel"].lower() or sec[8] not in ("sword", "axe", "mace", "knife")):
                wrong.append(f"{t}: arquebus secondary {q['sskel']} / {sec[8]}")
            if sec and sec[0].isdigit() and int(sec[0]) > 0 and not q["sskel"]:
                wrong.append(f"{t}: secondary weapon without a secondary skeleton")
        else:
            if not q["pskel"].startswith("MTW2_Crew_"):
                wrong.append(f"{t}: crew skeleton {q['pskel']}")
            if t in recrew_old:
                old = M[recrew_old[t]["old_crew"].lower()]["mounts"][0]
                if (old["pskel"], old["pri"]) != (q["pskel"], q["pri"]):
                    wrong.append(f"{t}: crew mount {q['pskel']} differs from the replaced crew's {old['pskel']}")
    add("soldier_skeleton_matches_weapon", not wrong, f"bad {wrong[:6]}")
    # looks are the new gun models (no DaC placeholder look)
    looks = [t for t, b in B.items() if not all(m.startswith("gun_") for m in gpn._lst(b, "armour_ug_models") + gpn._lst(b, "soldier")[:1])]
    add("looks_are_gun_models", not looks, f"bad {looks[:5]}")
    # EDU sanity
    live_types = set(gpn.blocks())
    dup = [t for t in S["new_blocks"] if t in live_types]
    me_ = [t for t in S["new_blocks"] if t.startswith("me_")]
    bad_lv, fused = [], []
    facs = set(re.findall(r"(?m)^faction\s+([A-Za-z_]+)", gpn.rd(os.path.join(SD, "descr_sm_factions.txt"))))
    bad_own = []
    for t, b in B.items():
        lv, lm = gpn._lst(b, "armour_ug_levels"), gpn._lst(b, "armour_ug_models")
        if lm and (len(lv) != len(lm) or len(lv) > 4):
            bad_lv.append(t)
        for l in b.split("\n"):
            if l and not l.startswith((";", " ", "\t", "{", "}")) and not re.match(r"[A-Za-z_]+(?: [a-z]+)?[ \t]+\S", l):
                fused.append(f"{t}: {l[:40]}")
        bad_own += [f"{t}: {f}" for f in gpn._lst(b, "ownership") if f not in facs]
    add("edu_types_new_and_not_me_prefixed", not dup and not me_, f"dup {dup}, me_ {me_}")
    add("edu_armour_levels_match_models", not bad_lv, f"bad {bad_lv}")
    add("edu_lines_well_formed", not fused, f"bad {fused[:5]}")
    add("edu_owners_are_factions", not bad_own, f"bad {bad_own[:5]}")
    owners = [f"{t}: {gpn._lst(b, 'ownership')}" for t, b in S["new_blocks"].items() if gpn._lst(b, "ownership") != [by_type[t]["faction"]]]
    add("new_units_owned_by_their_faction_only", not owners, f"bad {owners[:5]}")
    # EDB: template line present at its level, new line absent, never behind a school boon run
    lines = gpn.rd(gpn.EDB).split("\n")
    sl = ut.slots(lines)
    by_key = {}
    for key, ty, l in sl:
        by_key.setdefault(key, []).append(l)
    bad_edb, dup_edb, behind = [], [], []
    for x in S["edb"]:
        key = tuple(x["key"])
        lv = [l.strip() for l in by_key.get(key, [])]
        if x["after"] not in lv:
            bad_edb.append(x["line"].strip()[:60])
            continue
        if x["line"].strip() in lv:
            dup_edb.append(x["line"].strip()[:60])
        k = len(lv)
        while k > 0 and "commonwealth" in lv[k - 1] and SCHOOL_REQ.search(lv[k - 1]):
            k -= 1
        if lv.index(x["after"]) >= k:
            behind.append(x["line"].strip()[:60])
    new_types = {u["type"] for u in U if u["status"] == "new"}
    no_line = sorted(new_types - {re.search(r'"([^"]+)"', x["line"]).group(1) for x in S["edb"]})
    add("edb_every_new_unit_recruitable", not no_line, f"{len(S['edb'])} lines; without a line {no_line}")
    add("edb_template_lines_present", not bad_edb and not dup_edb, f"missing template {bad_edb[:3]}, already present {dup_edb[:3]}")
    add("edb_never_behind_school_boon_runs", not behind, f"bad {behind[:3]}")
    # text
    live_txt = gpn.texts()
    keys = {k for k, _ in S["text"]["add"]}
    need = {f"{d}{s}" for t in S["new_blocks"] for d in [gpn._get(S["new_blocks"][t], "dictionary")] for s in ("", "_descr", "_descr_short")}
    add("text_keys_complete_and_new", need <= keys and not [k for k in keys if k.lower() in live_txt]
        and all(k.lower() in live_txt for k, _ in S["text"]["set"]), f"{len(keys)} new keys, {len(S['text']['set'])} renames")
    # cards
    bad_card = []
    for u in U:
        if u["kind"] == "crew" and u["status"] != "new":
            continue
        for rel in (f"ui/units/{u['faction']}/#{u['dictionary']}.tga", f"ui/units/mercs/#{u['dictionary']}.tga"):
            p = os.path.join(stage, "files", *rel.split("/"))
            if not os.path.exists(p):
                bad_card.append(f"missing {rel}")
                continue
            with open(p, "rb") as f:
                d = f.read(18)
            w, h = struct.unpack("<HH", d[12:16])
            rendered = u["kind"] != "crew"              # rendered cards are RLE (make_cards' format); cannon cards
            if d[2] not in ((10,) if rendered else (2, 10)) or (w, h) != (48, 64) or d[16] != 32:   # copy the template's
                bad_card.append(f"{rel}: type {d[2]} {w}x{h} {d[16]}bpp")
    add("cards_48x64_in_faction_and_mercs", not bad_card, f"bad {bad_card[:5]}")
    snd = set(S["sounds"]["Handgunners"]) | set(S["sounds"]["NE Cannon"])
    add("sound_names_cover_new_units", snd == new_types, f"missing {sorted(new_types - snd)}")
    return R


if __name__ == "__main__":
    for n, ok, d in checks(sys.argv[1]):
        print(f"{'PASS' if ok else 'FAIL'} {n}: {d}")
