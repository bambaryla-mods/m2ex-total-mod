"""Bust renders of model entries for judging armour/helmet. usage: tag_renders.py export <list.json> | render
list.json = [[entry, faction], ...]"""
import sys, os, json, subprocess, hashlib, re, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
UC = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\unit_cards")
sys.path.insert(0, str(UC))
OUT = HERE / "renders"
BLENDER = r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"
ACTS = ["stand_a_idle", "ready", "default"]

def rid(entry):
    return re.sub(r"[^a-z0-9_-]+", "_", entry.lower())[:70] + "_" + hashlib.sha1(entry.lower().encode()).hexdigest()[:6]

def cmd_export(listfile):
    from export_posed import export_posed, ExportFail
    from unittransfer.mod import Mod
    import build_cards
    mod = Mod(build_cards.MOD)
    todo = json.load(open(listfile))
    jobs_p = OUT / "jobs.json"
    jobs = json.load(open(jobs_p)) if jobs_p.is_file() else {}
    fails = {}
    t0 = time.time()
    for i, (entry, fac) in enumerate(todo):
        r = rid(entry)
        if r in jobs: continue
        glb = str(OUT / (r + ".glb"))
        try:
            try:
                res = export_posed(mod, entry, fac, ACTS, glb, gear="melee")
            except Exception:
                res = export_posed(mod, entry, fac, ACTS, glb, mount="horse", gear="melee")
            jobs[r] = {"out": str(OUT / (r + ".png")), "yaw": -25, "res": [360, 480],
                       "frame": {"mode": "bust", "H": 1.25, "above": 0.2},
                       "parts": [{"glb": glb, "action": res["action"], "frac": 0.0, "focus": True}]}
        except Exception as exc:
            fails[entry] = "%s: %s" % (type(exc).__name__, exc)
        if i % 100 == 99:
            print(i + 1, len(todo), "%.0fs" % (time.time() - t0), flush=True)
            json.dump(jobs, open(jobs_p, "w"))
    json.dump(jobs, open(jobs_p, "w"))
    json.dump(fails, open(OUT / "fails.json", "w"), indent=1)
    print(len(jobs), "jobs,", len(fails), "failures", "%.0fs" % (time.time() - t0))
    for e, f in list(fails.items())[:15]: print("  FAIL", e, f[:150])

def cmd_render(batch=40, rev=False):
    jobs = json.load(open(OUT / "jobs.json"))
    todo = [j for j in jobs.values() if not Path(j["out"]).is_file()]
    if rev: todo.reverse()
    print(len(todo), "of", len(jobs), "to render", flush=True)
    t0 = time.time()
    for i in range(0, len(todo), batch):
        part = [j for j in todo[i:i + batch] if not Path(j["out"]).is_file()]      # another pass may have done it
        if not part: continue
        chunk = OUT / ("_chunk_%d.json" % os.getpid())
        chunk.write_text(json.dumps(part), encoding="utf-8")
        res = subprocess.run([BLENDER, "-b", "-P", str(UC / "render_card.py"), "--", str(chunk)],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        bad = [l for l in res.stdout.splitlines() if l.startswith("CARD_FAIL")]
        print("  %d/%d ok %d failed %d  %.0fs" % (i + len(todo[i:i + batch]), len(todo), res.stdout.count("CARD_OK"), len(bad), time.time() - t0), flush=True)
        for l in bad[:5]: print("   ", l[:200])

if __name__ == "__main__":
    if sys.argv[1] == "export": cmd_export(sys.argv[2])
    else: cmd_render(rev="rev" in sys.argv)
