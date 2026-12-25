"""Rendered unit cards for every unit whose card is doubled (find_doubles.py).

Run with the GUI Toolkit's python:
    runtime/python.exe build_cards.py export [--only TYPE,TYPE]   # glbs + jobs.json
    runtime/python.exe build_cards.py render                      # Blender, headless
    runtime/python.exe build_cards.py stage                       # fit -> _stage/, contact sheet
    runtime/python.exe build_cards.py install                     # backup + write TGAs

Ships are left alone. One render per (model, texture, mount, engine, pose);
each card file gets the render made with the texture of the faction folder it
sits in (mercs -> the merc texture).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD = HERE.parents[1]
sys.path.insert(0, str(HERE))
from export_posed import (ExportFail, export_posed, export_mount, groups_for, skin_png,  # noqa: E402
                          find_action, read_action, pick_set, modelexport, mesh, factions,
                          animview)

WORK = HERE / "_work"
STAGE = HERE / "_stage"
BACKUP = MOD / "_session_tools" / "fixtures" / "rendered_cards_2026-12-01"
BLENDER = r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"

FRAME_VERSION = {"foot": 1, "cav": 1, "siege": 4}
MISSILE_ACTS =["attack_missile_hold", "attack_missile_ready", "ready", "stand_a_idle", "default"]
MELEE_ACTS = ["ready", "stand_a_idle", "default"]
RIDE_ACTS = ["stand_a_idle", "ready", "default"]
# foot polearms (user 2026-12-05: Line Pikemen cards read as musketeers): in "ready" the pole lies level across the
# waist and the bust crop cuts its head off, so these stand at idle with the pole upright
POLE_ACTS = ["stand_a_idle", "ready", "default"]
POLE_RE = re.compile(r"pike|halberd|spear|bill|glaive|partisan", re.I)
STAND = {"tuskarr_longtusks", "orc_skeletons"}          # bent so low in "ready" that the weapon hides the face
CREW_ACTS = ["crew_stand", "stand_a_idle", "ready", "default"]
# siege cards (user 2026-12-03, picked from rendered variants): the whole gun with its two front crewmen, alternating
# per unit (stable hash of the type name) between two looks:
#   work  = "K2": the crew at their drill (left stokes, right loads), camera on the muzzle quarter
#   guard = "P":  the two men standing either side of the gun, closer crop
SIEGE_PRESETS = {
    "work": {"yaw": 35, "pitch": 18, "pose": "work", "frame": {"mode": "fit", "margin": 0.04, "anchor": 1.0,
                                                               "zoom": 1.35, "shift_x": -0.05}},
    "guard": {"yaw": 40, "pitch": 10, "pose": "stand", "frame": {"mode": "fit", "margin": 0.04, "anchor": 1.0,
                                                                 "zoom": 2.1, "shift_x": -0.12}},
}
# Warhammer orcs (Tanarukk; user 2026-12-11 "need zooming out, they look samey"): short, hunched, very bulky bodies
# with huge heads - the man-sized bust showed only a face, so their crop is this much wider
WIDE_SKEL = re.compile(r"^(warhammer_orc(?!_botet)|special_orc|botet_blackorc)", re.I)
WIDE_SCALE = 1.8
STATION_ACTS = {"left": ["crew_left_stoke_2", "crew_left"], "right": ["crew_right_load_2", "crew_right"]}


def siege_preset(type_name):
    import hashlib
    return "work" if hashlib.sha1(type_name.encode()).digest()[0] % 2 == 0 else "guard"


def weapon_type(pri):
    f = [x.strip() for x in pri.split(",")]
    return f[5] if len(f) > 5 else ""


def plan_of(u):
    """How a unit is shown: kind (foot/cav/siege), gear, actions, frac, yaw."""
    missile = weapon_type(u["pri"]) in ("missile", "thrown")
    if u["category"] == "siege":
        pr = siege_preset(u["type"])
        return {"kind": "siege", "gear": "melee", "acts": CREW_ACTS, "frac": 0.0, "yaw": SIEGE_PRESETS[pr]["yaw"],
                "preset": pr}
    if u["category"] == "cavalry" and u.get("mount"):
        return {"kind": "cav", "gear": "missile" if missile else "melee",
                "acts": (MISSILE_ACTS if missile else []) + RIDE_ACTS, "frac": 0.5 if missile else 0.0,
                "yaw": 35}
    if u["type"] in STAND:
        return {"kind": "foot", "gear": "melee", "acts": POLE_ACTS, "frac": 0.3, "yaw": -20, "pose": "stand"}
    if not missile and POLE_RE.search(u["type"]):
        return {"kind": "foot", "gear": "melee", "acts": POLE_ACTS, "frac": 0.3, "yaw": -30, "pose": "pole"}
    return {"kind": "foot", "gear": "missile" if missile else "melee",
            "acts": MISSILE_ACTS if missile else MELEE_ACTS, "frac": 0.5 if missile else 0.3, "yaw": -30}


def faction_of(card_rel):
    f = Path(card_rel).parent.name.lower()
    return "merc" if f == "mercs" else f


def safe(s):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", s)[:80]


def units():
    G = json.loads((HERE / "doubles.json").read_text(encoding="utf-8"))
    seen = {}
    for g in G:
        for u in g["units"]:
            seen[u["dict"].lower()] = u
    return [u for u in seen.values() if u["category"] != "ship"]


def siege_units():
    """every siege unit with an engine and a card file, doubled or not (user 2026-12-03: all guns get K2/P cards)"""
    import find_doubles as fd
    out = []
    for u in fd.units():
        if u["category"] != "siege" or not u["engine"]:
            continue
        files = fd.card_files(u)
        if files:
            u["files"] = [str(p.relative_to(MOD)) for p in files]
            out.append(u)
    return out


def named_units(types):
    """these unit types (doubled or not), e.g. imports whose donor card shows another weapon"""
    import find_doubles as fd
    out = []
    for u in fd.units():
        if u["type"] in types and u["category"] != "ship":
            files = fd.card_files(u)
            if files:
                u["files"] = [str(p.relative_to(MOD)) for p in files]
                out.append(u)
    return out


def cmd_export(only=None, siege=False, extra=None):
    from unittransfer.mod import Mod
    from unittransfer import engines
    mod = Mod(MOD)
    WORK.mkdir(exist_ok=True)
    db = mod.modeldb.by_name()
    renders, cards, fails = {}, [], []
    pool = siege_units() if siege else units()
    if extra:
        have = {u["type"] for u in pool}
        pool += [u for u in named_units(extra) if u["type"] not in have]
    for u in pool:
        if only and u["type"] not in only:
            continue
        p = plan_of(u)
        for card in u["files"]:
            fac = faction_of(card)
            try:
                entry = db.get(u["soldier"].lower())
                if entry is None:
                    raise ExportFail(f"no modeldb entry {u['soldier']}")
                _png, _us, tex = skin_png(mod, entry, fac)
                key = "|".join([u["soldier"].lower(), tex.lower(), p["kind"], p["gear"],
                                u.get("mount", "").lower(), u.get("engine", "").lower()]
                               + ([p["preset"]] if p.get("preset") else [])
                               + ([p["pose"]] if p.get("pose") else []))
                if key not in renders:
                    # named by content, so `render` (which skips existing PNGs) never reuses a stale one;
                    # bump FRAME_VERSION[kind] when a kind's framing/pose rules change
                    import hashlib
                    h = hashlib.sha1(f"{key}|{FRAME_VERSION[p['kind']]}".encode()).hexdigest()[:10]
                    rid = f"r_{h}_{safe(u['soldier'])}"
                    renders[key] = build_render(mod, engines, u, fac, p, rid)
                cards.append({"card": card, "type": u["type"], "render": renders[key]["out"]})
            except Exception as exc:  # noqa: BLE001 - report and keep going
                fails.append({"type": u["type"], "card": card, "error": f"{type(exc).__name__}: {exc}"})
    jobs = [r["job"] for r in renders.values() if r.get("job")]
    (WORK / "jobs.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")
    (WORK / "cards.json").write_text(json.dumps(cards, indent=1), encoding="utf-8")
    (WORK / "export_fails.json").write_text(json.dumps(fails, indent=1), encoding="utf-8")
    print(f"{len(renders)} renders for {len(cards)} card files; {len(fails)} failures")
    for f in fails[:40]:
        print("  FAIL", f["type"], f["card"], f["error"][:160])


def build_render(mod, engines, u, fac, p, rid):
    out_png = str(WORK / f"{rid}.png")
    rider_glb = str(WORK / f"{rid}_man.glb")
    parts = []
    if p["kind"] == "cav":
        horse_glb = str(WORK / f"{rid}_mount.glb")
        h = export_mount(mod, u["soldier"], u["mount"], fac, RIDE_ACTS, horse_glb, frac=0.0)
        r = export_posed(mod, u["soldier"], fac, p["acts"], rider_glb, mount=h["class"] or "horse",
                         gear=p["gear"])
        parts = [{"glb": horse_glb, "action": h["action"], "frac": 0.0},
                 {"glb": rider_glb, "action": r["action"], "frac": p["frac"], "carry": h["carry"],
                  "focus": True}]
        if u["soldier"].lower() in ("frost_giant_rider", "mire_colossus_rider"):     # nobody sits on it: the giant is the unit
            parts = [dict(parts[0], focus=True)]
    elif p["kind"] == "siege":
        sc = engines.crew_scene(mod, u.get("engine", ""))
        if not sc.get("mesh_exists"):
            raise ExportFail(f"engine {u.get('engine')} has no mesh")
        eng_glb = str(WORK / f"{rid}_engine.glb")
        src = factions.read_path(mod, sc["mesh"])
        m = mesh.read_mesh(src)
        tsrc = factions.read_path(mod, sc["main"]) if sc.get("main") else None
        from export_posed import icons
        png = icons().png_bytes(tsrc, 0, strict=True) if tsrc is not None and tsrc.is_file() else None
        Path(eng_glb).write_bytes(modelexport.export_glb(m, name=u.get("engine", "engine"),
                                                         groups=groups_for(m, "melee"),
                                                         texture_png=png, uscale=1.0))
        # the gun and its two front crewmen (the rear gunner stands 2.5 m back and would shrink the card)
        pre = SIEGE_PRESETS[p["preset"]]
        # no crew stations known (rocket launcher): one man at each side, not in front of the engine
        crew = sc.get("crew") or [{"name": "", "pos": [-1.6, 0.0, 0.0], "yaw": 0.0},
                                  {"name": "", "pos": [1.6, 0.0, 0.0], "yaw": 0.0}]
        front = [c for c in crew if "rear" not in c.get("name", "").lower()]
        crew = (front + [c for c in crew if c not in front])[:2]
        poses = {}
        parts = [{"glb": eng_glb}]
        for i, c in enumerate(crew):
            side = next((s for s in STATION_ACTS if s in c.get("name", "").lower()), "") if pre["pose"] == "work" else ""
            if side not in poses:
                glb = str(WORK / f"{rid}_man{('_' + side) if side else ''}.glb")
                acts = STATION_ACTS[side] + p["acts"] if side else p["acts"]
                poses[side] = (glb, export_posed(mod, u["soldier"], fac, acts, glb, gear="melee")["action"])
            glb, act = poses[side]
            parts.append({"glb": glb, "action": act, "frac": 0.0, "offset": c["pos"], "yaw": c.get("yaw", 0.0),
                          "focus": i == 0})
    else:
        r = export_posed(mod, u["soldier"], fac, p["acts"], rider_glb, gear=p["gear"])
        parts = [{"glb": rider_glb, "action": r["action"], "frac": p["frac"], "focus": True}]
    frame = {"foot": {"mode": "bust", "H": 1.25, "above": 0.3},
             "cav": {"mode": "bust", "H": 1.9, "above": 0.35},
             "siege": SIEGE_PRESETS[p["preset"]]["frame"] if p.get("preset") else None}[p["kind"]]
    if p["kind"] in ("foot", "cav") and WIDE_SKEL.match(r.get("skeleton", "")):
        frame = dict(frame, H=frame["H"] * WIDE_SCALE, above=frame["above"] * WIDE_SCALE)
    if p["kind"] == "foot" and r.get("skeleton", "").lower().startswith("warhammer_dwarf"):
        frame = dict(frame, H=1.45, above=0.5)                     # tall hats over a low head bone: they were cut off
    if u["soldier"].lower() == "orc_skeletons":      # horns and shoulder plates as wide as a warhammer orc
        frame = dict(frame, H=1.85, above=0.62)
    if u["soldier"].lower() in ("risen_elf_swords", "qt_foot_knights", "brightwing_vindicators"):   # tall crests and horns
        frame = dict(frame, H=1.75, above=0.55)
    if u["soldier"].lower() == "drowned_ghouls":       # the bent back stands above the head
        frame = dict(frame, H=1.6, above=0.5)
    own = {"frost_giant_rider": (1.55, 0.5), "mire_colossus_rider": (1.9, 0.75), "barrow_trolls": (1.7, 0.6), "icebound_wraiths": (1.75, 0.6),    # barrow_batch.py
           "frostborn_bear_riders": (3.1, 0.55), "iron_stoneguards": (1.6, 0.4),
           **dict.fromkeys(("dwf_ref_ram_riders", "dwf_ref_ram_guard", "dwf_ref_ram_hammerers"), (2.7, 0.6))}.get(u["soldier"].lower())
    if own:
        frame = dict(frame, H=own[0], above=own[1])
        if p["kind"] == "cav" and len(parts) == 2:
            frame["shift"] = [-0.35, -0.35, 0]                     # the bear's head hangs out in front
    if u["soldier"].lower() == "pit_lords":
        frame = dict(frame, H=3.3, above=1.25)                     # twice a rider's height, with wings above the head
    job = {"out": out_png, "yaw": p["yaw"], "parts": parts, "frame": frame, "res": [480, 640]}
    if p.get("preset"):
        job["pitch"] = SIEGE_PRESETS[p["preset"]]["pitch"]
    return {"out": out_png, "job": job}


def cmd_render(batch=25):
    jobs = json.loads((WORK / "jobs.json").read_text(encoding="utf-8"))
    todo = [j for j in jobs if not Path(j["out"]).is_file()]
    print(f"{len(todo)} of {len(jobs)} renders to do")
    for i in range(0, len(todo), batch):
        chunk = WORK / f"_chunk.json"
        chunk.write_text(json.dumps(todo[i:i + batch]), encoding="utf-8")
        res = subprocess.run([BLENDER, "-b", "-P", str(HERE / "render_card.py"), "--", str(chunk)],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        ok = res.stdout.count("CARD_OK")
        bad = [l for l in res.stdout.splitlines() if l.startswith("CARD_FAIL")]
        print(f"  {i + len(todo[i:i + batch])}/{len(todo)}: ok {ok}, failed {len(bad)}", flush=True)
        for l in bad:
            print("   ", l[:200])


def cmd_stage():
    from PIL import Image
    from fit_card import fit_frame
    cards = json.loads((WORK / "cards.json").read_text(encoding="utf-8"))
    if STAGE.exists():
        shutil.rmtree(STAGE)
    done, missing = {}, []
    for c in cards:
        src = Path(c["render"])
        if not src.is_file():
            missing.append(c)
            continue
        orig = Image.open(MOD / c["card"])
        W, H = orig.size
        key = (str(src), W, H)
        if key not in done:
            done[key] = fit_frame(str(src), W, H)
        dst = STAGE / c["card"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        done[key].save(dst.with_suffix(".png"))
    print(f"staged {len(cards) - len(missing)} cards, {len(missing)} without a render")
    # contact sheet: one tile per unit type (first card), original | new, on a dark ground
    seen, tiles = set(), []
    for c in cards:
        if c["type"] in seen or not Path(c["render"]).is_file():
            continue
        seen.add(c["type"])
        tiles.append(c)
    cols, sc = 12, 2
    tw, th = (48 * 2 + 6) * sc, 64 * sc + 14
    rows = (len(tiles) + cols - 1) // cols
    for page in range(0, rows, 20):
        sub = tiles[page * cols:(page + 20) * cols]
        sheet = Image.new("RGBA", (cols * tw, ((len(sub) + cols - 1) // cols) * th), (34, 30, 26, 255))
        for i, c in enumerate(sub):
            x, y = (i % cols) * tw, (i // cols) * th
            o = Image.open(MOD / c["card"]).convert("RGBA").resize((48 * sc, 64 * sc), Image.NEAREST)
            n = Image.open((STAGE / c["card"]).with_suffix(".png")).convert("RGBA").resize((48 * sc, 64 * sc), Image.NEAREST)
            sheet.alpha_composite(o, (x, y))
            sheet.alpha_composite(n, (x + 48 * sc + 6, y))
        sheet.save(STAGE / f"sheet_{page // 20:02d}.png")
    (STAGE / "tiles.json").write_text(json.dumps([t["type"] for t in tiles], indent=0), encoding="utf-8")
    print(f"{len(tiles)} unit types on {((rows + 19) // 20)} sheet(s) in {STAGE}")


INSTALLED = HERE / "installed"      # the raw (unstyled) rendered cards, kept for orders_build and re-styling
STYLE_BK = MOD / "_session_tools" / "fixtures" / "card_style"


def cmd_install():
    """Write the staged cards. Backs up each card AND the CW styler's clean original + manifest
    (so an undo restores the styler's state too), keeps the raw render in installed/, stamps
    knightly-order cards (the styler skips Ord_*), then re-runs card_weapon_icons.py --apply,
    which takes every other replaced Commonwealth/mercs card as its new clean original."""
    from PIL import Image
    sys.path.insert(0, str(HERE.parent / "unit_models"))
    import card_weapon_icons as cw
    cw.SKEL.update(cw.load_skeletons())
    edu = (MOD / "data" / "export_descr_unit.txt").read_text(encoding="latin-1")
    blocks = {}
    for b in re.split(r"\n(?=type\s)", edu):
        m = re.search(r"^dictionary\s+(\S+)", b, re.M)
        if m:
            blocks[m.group(1).lower()] = b
    cards = json.loads((WORK / "cards.json").read_text(encoding="utf-8"))
    sb = BACKUP / "_backup_card_style"
    if STYLE_BK.joinpath("manifest.json").exists() and not sb.joinpath("manifest.json").exists():
        sb.mkdir(parents=True, exist_ok=True)
        shutil.copy2(STYLE_BK / "manifest.json", sb / "manifest.json")
    n, orders = 0, 0
    for c in cards:
        staged = (STAGE / c["card"]).with_suffix(".png")
        if not staged.is_file():
            continue
        dst = MOD / c["card"]
        bak = BACKUP / c["card"]
        if not bak.exists():
            bak.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dst, bak)
        folder, fname = dst.parent.name, dst.name
        keep = STYLE_BK / folder / fname
        if keep.exists() and not (sb / folder / fname).exists():
            (sb / folder).mkdir(parents=True, exist_ok=True)
            shutil.copy2(keep, sb / folder / fname)
        raw = Image.open(staged).convert("RGBA")
        store = (INSTALLED / c["card"]).with_suffix(".png")
        store.parent.mkdir(parents=True, exist_ok=True)
        raw.save(store)
        cw.save_card(raw, str(dst))
        dic = fname[1:-4].lower()
        if dic.startswith("ord_") and folder.lower() in ("commonwealth", "mercs") and dic in blocks:
            cw.stamp(str(dst), cw.weapon(blocks[dic]), "orders")
            orders += 1
        n += 1
    print(f"installed {n} cards ({orders} knightly-order cards stamped); originals in {BACKUP}")
    res = subprocess.run([sys.executable, str(HERE.parent / "unit_models" / "card_weapon_icons.py"), "--apply"],
                         capture_output=True, text=True, cwd=str(HERE.parent / "unit_models"))
    print(res.stdout[-800:], res.stderr[-800:])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))
    extra = None
    if "--types" in sys.argv:       # a file with one unit type per line, rendered even when not doubled
        extra = {l.strip() for l in Path(sys.argv[sys.argv.index("--types") + 1]).read_text(encoding="utf-8").splitlines()
                 if l.strip()}
    {"export": lambda: cmd_export(only, "--siege" in sys.argv, extra), "render": cmd_render, "stage": cmd_stage,
     "install": cmd_install}[cmd]()
