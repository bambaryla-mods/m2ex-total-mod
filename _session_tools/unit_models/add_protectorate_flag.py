"""Add flags the user sends for Native Protectorates (user 2026-11-23: flags sent are for the protectorates only).

usage: python add_protectorate_flag.py <nation_id>=<image> [<nation_id>=<image> ...] [--note "<nation_id>=description" ...]
  nation_id: a key of country_flags.PROTECTORATES (e.g. norway, portugal, france, georgia)

Per flag: saves flag_sources/countries/<nation_id>_user.png (+ a copy in flag_sources/officers/), records it in
USER_PICKS.md, sources.tsv and user_flags.json (which re-points PROTECTORATES only), re-composes the officer flags,
builds flag_knightfit_<nation_id>_user and redraws the contact sheet. Backup of the modeldb: data/_backup_country_flags_2026-11-23
(taken before the first flag build). A previous <nation_id>_user model is rebuilt in place."""
import os, sys, json, subprocess
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FS = os.path.join(HERE, "flag_sources")
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
MODS = os.path.dirname(SS)
sys.path.insert(0, HERE)
import country_flags as cf

note_idx = {i + 1 for i, x in enumerate(sys.argv) if x == "--note"}
args = [a for i, a in enumerate(sys.argv) if i and i not in note_idx and "=" in a and not a.startswith("--")]
notes = dict(sys.argv[i].split("=", 1) for i in note_idx)
uf_path = os.path.join(FS, "countries", "user_flags.json")
uf = json.load(open(uf_path, encoding="utf-8")) if os.path.exists(uf_path) else {}
keys = []
for a in args:
    nid, img = a.split("=", 1)
    assert nid in cf.PROTECTORATES, f"not a protectorate: {nid}"
    key = f"{nid}_user"
    im = Image.open(img).convert("RGB")
    im.save(os.path.join(FS, "countries", key + ".png")); im.save(os.path.join(FS, "officers", key + ".png"))
    uf[nid] = key; keys.append(key)
    desc = notes.get(nid, "user-sent flag")
    with open(os.path.join(FS, "countries", "USER_PICKS.md"), "a", encoding="utf-8") as f:
        f.write(f"- {key}.png: {nid} protectorate ({desc}). Sent by the user; protectorate only.\n")
    tsv = os.path.join(FS, "officers", "sources.tsv")
    rows = [r for r in open(tsv, encoding="utf-8").read().splitlines() if r and not r.startswith(key + "\t")]
    rows.append(f"{key}\tflag\tuser pick: {nid} ({desc})\tuser supplied\t-")
    open(tsv, "w", encoding="utf-8").write("\n".join(rows) + "\n")
    print(f"{nid}: {img} -> {key} {im.size}")
json.dump(uf, open(uf_path, "w", encoding="utf-8"), indent=1)

py = sys.executable
run = lambda *c: subprocess.run([py, *c], cwd=HERE, check=True)
run("officer_flags_compose.py", os.path.join(FS, "officers"), os.path.join(FS, "officers_composed"))
run("build_officer_flags.py", SS, os.path.join(MODS, "1648_2"), os.path.join(MODS, "DBM"),
    os.path.join(FS, "officers_composed"), "--only", "knightfit", "--flags", ",".join(keys))
run("country_flags.py", "--missing", "--sheet", os.path.join(FS, "countries", "_sheet.png"))
