"""Undead units speak no words (user 2026-12-01).

How: every undead EDU unit gets `accent French` - an accent no faction and no unit uses - and every voice file
the French accent plays (and no other accent plays) is shadowed by a silent loose .wav at its exact path under
data/sounds/... (Medieval II takes a loose sound file before the SND.PACK copy). The compiled events.dat is NOT
touched (rebuilding it from text breaks SS6.3: see editing-unit-models reference).

usage:  python silent_accent.py            # dry run: report
        python silent_accent.py --apply    # write silent files + EDU accent lines (backup first)
        python silent_accent.py --remove   # delete the silent files written + restore EDU accent lines

Undead = every EDU type in RD.undead of script/ss63/battle_roster_data.nut (the undead faction's roster,
the same set undead_collapse.nut uses).
"""
import json, os, re, shutil, struct, sys, wave
from pathlib import Path

MOD = Path(__file__).resolve().parents[1]
DATA = MOD / "data"
ACCENT = "French"
TEXTS = ["export_descr_sounds_units_voice.txt", "export_descr_sounds_soldier_voice.txt"]
BK = MOD / "_backup_silent_undead_2026-12-01"
MANIFEST = BK / "manifest.json"


def accent_files():
    """{accent: set(data-relative file path, lower case)} from the voice texts (folder + file lines)."""
    out = {}
    for name in TEXTS:
        acc, folder = None, None
        for line in (DATA / name).read_text(encoding="latin-1").splitlines():
            s = line.split(";")[0].strip()
            m = re.match(r"(?i)accent\s+(\S+)", s)
            if m:
                acc = m.group(1)
                continue
            m = re.match(r"(?i)folder\s+(\S+)", s)
            if m:
                folder = m.group(1).replace("\\", "/")
                continue
            if acc and folder and re.search(r"(?i)\.(wav|mp3)$", s):
                out.setdefault(acc, set()).add(f"{folder}/{s}".lower())
    return out


def undead_types():
    t = (MOD / "script" / "ss63" / "battle_roster_data.nut").read_text(encoding="utf-8")
    m = re.search(r"undead\s*=\s*\{(.*?)\n\s*\}", t, re.S)
    return set(re.findall(r'\["([^"]+)"\]|"([^"]+)"\s*[:=]', m.group(1))) if m else set()


def undead_names():
    raw = undead_types()
    return {a or b for a, b in raw}


def silent_wav(path, ref=None):
    """0.05 s of silence, 16-bit mono 22050 Hz (what the game's voice wavs are, roughly)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(b"\x00\x00" * 1102)


def edu_blocks(text):
    return re.split(r"(\n)(?=type\s)", text)


def main():
    files = accent_files()
    mine = files.get(ACCENT, set())
    others = set().union(*(v for k, v in files.items() if k != ACCENT))
    only = sorted(f for f in mine if f not in others)
    shared = sorted(mine & others)
    names = undead_names()
    edu_p = DATA / "export_descr_unit.txt"
    edu = open(edu_p, encoding="latin-1", newline="").read()  # keep CRLF/LF exactly as they are
    hit, missing = [], set(names)
    for b in re.split(r"\n(?=type\s)", edu):
        m = re.match(r"type\s+(.+?)\s*$", b, re.M)
        if m and m.group(1) in names:
            missing.discard(m.group(1))
            acc = re.search(r"^accent\s+(\S+)", b, re.M)
            hit.append((m.group(1), acc.group(1) if acc else None))
    print(f"{ACCENT}: {len(mine)} files, {len(only)} only {ACCENT}, {len(shared)} shared (left alone)")
    print(f"undead types: {len(names)}; in EDU {len(hit)}; not in EDU {sorted(missing)[:5]}")
    print("current accents:", {a: sum(1 for _, x in hit if x == a) for a in {x for _, x in hit}})
    if "--remove" in sys.argv:
        return remove()
    if "--apply" not in sys.argv:
        return
    BK.mkdir(parents=True, exist_ok=True)
    if not (BK / "export_descr_unit.txt").exists():
        shutil.copy2(edu_p, BK / "export_descr_unit.txt")
    # re-run (new undead units): keep what earlier runs wrote, so --remove still undoes all of it
    man = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {"files": [], "edu": {}}
    for f in only:
        p = MOD / f  # paths in the texts start with data/
        if p.exists():
            continue  # never overwrite a real loose file
        silent_wav(p)
        man["files"].append(f)
    # EDU: set/replace the accent line of every undead type (remember the old one)
    out = []
    for b in re.split(r"(?=\ntype\s)", edu):
        m = re.search(r"^\s*type\s+(.+?)\s*$", b, re.M)
        if m and m.group(1) in names:
            # [^\r\n]: the EDU mixes CRLF and LF lines - each line keeps its own ending
            old = re.search(r"^accent[ \t]+(\S+)[^\r\n]*", b, re.M)
            if m.group(1) not in man["edu"]:          # the ORIGINAL line, not our own from a previous run
                man["edu"][m.group(1)] = old.group(0) if old else None
            if old:
                b = b[:old.start()] + f"accent           {ACCENT}" + b[old.end():]
            else:
                vt = re.search(r"^voice_type[^\r\n]*(\r?\n)", b, re.M)
                b = b[:vt.end()] + f"accent           {ACCENT}" + vt.group(1) + b[vt.end():]
        out.append(b)
    edu_p.write_text("".join(out), encoding="latin-1", newline="")
    MANIFEST.write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(f"wrote {len(man['files'])} silent files, accent {ACCENT} on {len(man['edu'])} undead units")


def remove():
    if not MANIFEST.exists():
        print("nothing to remove")
        return
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for f in man["files"]:
        p = MOD / f
        if p.exists():
            p.unlink()
    edu_p = DATA / "export_descr_unit.txt"
    edu = open(edu_p, encoding="latin-1", newline="").read()  # keep CRLF/LF exactly as they are
    out = []
    for b in re.split(r"(?=\ntype\s)", edu):
        m = re.search(r"^\s*type\s+(.+?)\s*$", b, re.M)
        if m and m.group(1) in man["edu"]:
            line = re.search(rf"^accent[ \t]+{ACCENT}[ \t]*(\r?\n)", b, re.M)
            old = man["edu"][m.group(1)]
            if line:
                b = b[:line.start()] + (old + line.group(1) if old else "") + b[line.end():]
        out.append(b)
    edu_p.write_text("".join(out), encoding="latin-1", newline="")
    MANIFEST.unlink()
    print(f"removed {len(man['files'])} silent files, restored accents of {len(man['edu'])} units")


if __name__ == "__main__":
    main()
