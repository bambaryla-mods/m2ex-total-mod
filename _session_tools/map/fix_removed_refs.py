"""ME plan 4, Task 3: references to the 112 removed provinces in files no generator rebuilds (2026-11-24).
- campaign_script.txt:
  - the Hell pit (monitor on 'I_SettlementOwner Olinda = hell') is commented out: the Hell Host is landless until its
    plan-3 arrival, which gives it a new pit on its southern provinces;
  - the undead wave sub-block 'if I_SettlementOwner Porto_Velho = undead ... end_if' is removed (that land is gone);
  - the Hell turn-555 surge and the Adunaim turn-280 surge are left to plan 3 / place_factions.py (they only fire while
    the faction owns a settlement).
- script/ss63/evil_sets_data.nut: ambush stacks that stood in a removed province are dropped.
- script/ss63/realm_words.nut, region_genitive.nut: entries naming a removed province are dropped.
- _session_tools/start_garrison_overrides.json: keys of removed settlements are dropped.
usage: python fix_removed_refs.py [--dry]      backups: data/_backup_me_map_2026-11-24/refs/"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(MOD, "data")
CAMP = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign")
SCRIPT = os.path.join(MOD, "script", "ss63")
BACKUP = os.path.join(SD, "_backup_me_map_2026-11-24", "refs")
STATE = os.path.join(SD, "_backup_me_map_2026-11-24", "state.json")
REMOVED = os.path.join(HERE, "me_stage", "me_removed.json")
rd = lambda p: open(p, "rb").read().decode("latin-1")


def removed_names():
    R = json.load(open(REMOVED, encoding="utf-8"))
    return {e["prov"] for e in R["new"]} | {e["sett"] for e in R["new"]}


def _word(names):
    return re.compile(r"(?<![\w])(" + "|".join(sorted((re.escape(n) for n in names), key=len, reverse=True)) + r")(?![\w])")


def fix_script(t):
    lines = t.split("\n")
    out, i, n_pit, n_wave = [], 0, 0, 0
    while i < len(lines):
        l = lines[i]
        if re.match(r"\s*monitor_event\b", l):                       # a whole monitor naming Olinda -> commented out
            j = i
            while j < len(lines) and not re.match(r"\s*end_monitor\b", lines[j]):
                j += 1
            block = lines[i:j + 1]
            if any(re.search(r"\bOlinda\b", b) for b in block):
                out.append("; ME plan 4 (2026-11-24): Olinda is gone with South America; the Hell pit returns with the")
                out.append("; Hell Host's plan-3 arrival on its new southern provinces. Old monitor kept for reference:")
                out += [";" + b if b.strip() else b for b in block]
                n_pit += 1
                i = j + 1
                continue
        if re.match(r"\s*if I_SettlementOwner Porto_Velho = undead\b", l):   # its sub-block, by if/end_if depth
            depth, j = 0, i
            while j < len(lines):
                if re.match(r"\s*if\b", lines[j]):
                    depth += 1
                elif re.match(r"\s*end_if\b", lines[j]):
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            n_wave += 1
            i = j + 1
            continue
        out.append(l)
        i += 1
    return "\n".join(out), n_pit, n_wave


def apply(dry):
    names = removed_names()
    W = _word(names)
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    gone = {(x, y + 100) for w, x, y, _ in st.get("removed_area_coords", []) if w == "evil_sets"}
    out = {}
    p = os.path.join(CAMP, "campaign_script.txt")
    t, n_pit, n_wave = fix_script(rd(p))
    out[p] = t
    p = os.path.join(SCRIPT, "evil_sets_data.nut")
    keep, n_sets = [], 0
    for l in rd(p).split("\n"):
        m = re.search(r"x = (\d+), y = (\d+)", l)
        if m and (int(m.group(1)), int(m.group(2))) in gone:
            n_sets += 1
            continue
        keep.append(l)
    out[p] = "\n".join(keep)
    n_words = 0
    for f in ("realm_words.nut", "region_genitive.nut"):
        p = os.path.join(SCRIPT, f)
        keep = []
        for l in rd(p).split("\n"):
            if W.search(l):
                n_words += 1
                continue
            keep.append(l)
        out[p] = "\n".join(keep)
    po = os.path.join(MOD, "_session_tools", "start_garrison_overrides.json")
    ov = json.load(open(po, encoding="utf-8"))
    ov2 = {k: v for k, v in ov.items() if k not in names}
    print(f"hell pit monitors {n_pit}, Porto_Velho waves {n_wave}, ambush stacks {n_sets}, word lines {n_words}, "
          f"garrison overrides {len(ov) - len(ov2)}", "(dry)" if dry else "")
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    for p in list(out) + [po]:
        bk = os.path.join(BACKUP, os.path.basename(p))
        if not os.path.exists(bk):
            shutil.copy2(p, bk)
    for p, t in out.items():
        open(p, "wb").write(t.encode("latin-1"))
    json.dump(ov2, open(po, "w", encoding="utf-8"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    apply("--dry" in sys.argv)
