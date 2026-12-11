"""Append base-game text keys the mod's own text files lack (M2EX update 04/12, 2026-12-06).

A mod's data/text/<file> replaces the base file, so keys a new M2EX build adds (HD HUD tooltips, options,
unit attributes) are missing in SS6.3. This copies each missing {KEY} entry, with its English text, from
<game>/data/text/english/<file> to the end of mods/SS6.3/data/text/<file> under one marker comment.
Idempotent: keys already in the mod file are skipped. Run without --apply for a dry run.

    python -I m2ex_text_keys.py [--apply]
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
GAME = os.path.dirname(os.path.dirname(MOD))
FILES = ["battle.txt", "shared.txt", "menu_english.txt"]
MARKER = "¬ ---- M2EX base keys missing from SS6.3 (added by _session_tools/m2ex_text_keys.py) ----"


def read(p):
    b = open(p, "rb").read()
    if b[:2] == b"\xff\xfe":
        return b[2:].decode("utf-16-le"), "utf-16-le"
    return b.decode("utf-8-sig"), "utf-8"


def entries(text):
    """{KEY: raw entry text} - an entry runs from its {KEY} to the next line starting with { or the comment mark."""
    out = {}
    lines = text.replace("\r\n", "\n").split("\n")
    key, buf = None, []
    for line in lines:
        m = re.match(r"\{([A-Za-z0-9_]+)\}", line)
        if m or line.startswith("¬"):
            if key:
                out[key] = "\n".join(buf).rstrip("\n")
            key, buf = (m.group(1), [line]) if m else (None, [])
        elif key:
            buf.append(line)
    if key:
        out[key] = "\n".join(buf).rstrip("\n")
    return out


def main():
    apply = "--apply" in sys.argv
    for f in FILES:
        base_p = os.path.join(GAME, "data", "text", "english", f)
        mod_p = os.path.join(MOD, "data", "text", f)
        if not os.path.exists(mod_p):
            print(f"{f}: mod has no own file (inherits base) - nothing to do")
            continue
        base, _ = read(base_p)
        mod, enc = read(mod_p)
        have = set(re.findall(r"\{([A-Za-z0-9_]+)\}", mod))
        add = [(k, v) for k, v in entries(base).items() if k not in have]
        print(f"{f}: {len(add)} keys to add")
        for k, _ in add:
            print("   ", k)
        if not apply or not add:
            continue
        crlf = "\r\n" in mod
        block = "\n" + MARKER + "\n" + "\n".join(v for _, v in add) + "\n"
        if not mod.endswith("\n"):
            block = "\n" + block
        if crlf:
            block = block.replace("\n", "\r\n")
        raw = open(mod_p, "rb").read()
        open(mod_p, "wb").write(raw + block.encode(enc))
        print(f"  appended to {mod_p}")


main()
