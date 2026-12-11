"""Dec-03 unit batch (plan docs/superpowers/plans/2026-12-03-unit-batch.md): shared paths and helpers."""
import os, sys, re, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
sys.path[:0] = [ST, os.path.join(ST, "unit_models"), os.path.join(ST, "me_build")]
SS = os.path.abspath(os.path.join(ST, ".."))
SD = os.path.join(SS, "data")
BK = os.path.join(SD, "_backup_dec03_2026-12-03")
DEST = "unit_models/_Units/ss63_dec03"
MODDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
EDU = os.path.join(SD, "export_descr_unit.txt")
EDB = os.path.join(SD, "export_descr_buildings.txt")
UNITS_TXT = os.path.join(SD, "text", "export_units.txt")
FACS = ["commonwealth", "slave", "merc"]
P = "d3_"      # prefix of every model this batch adds


def backup(path):
    """Copy `path` into the batch backup once (the first touch wins)."""
    os.makedirs(BK, exist_ok=True)
    dst = os.path.join(BK, os.path.relpath(path, SD).replace(os.sep, "__"))
    if not os.path.exists(dst):
        shutil.copy2(path, dst)


def rd(path, enc="latin-1"):
    with open(path, encoding=enc, newline="") as f:
        return f.read()


def wr(path, text, enc="latin-1"):
    """Write after reading (never truncate before the read: tooling-truncate-before-read)."""
    assert text, path
    backup(path)
    with open(path, "w", encoding=enc, newline="") as f:
        f.write(text)


# ---- EDU blocks -------------------------------------------------------------------------------------------------
def edu_blocks(t):
    """[(name, start, end)] of every `type` block (end = start of the next block or EOF)."""
    starts = [m for m in re.finditer(r"(?m)^type[ \t]+([^\r\n;]+?)[ \t]*(?:;[^\r\n]*)?\r?$", t)]
    out = []
    for i, m in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(t)
        out.append((m.group(1).strip(), m.start(), end))
    return out


def edu_block(t, name):
    for n, s, e in edu_blocks(t):
        if n == name:
            return s, e
    raise KeyError(name)


def set_line(block, key, value):
    """Replace the first `key` line of a block (keeps the block's line ending and the key's column padding)."""
    m = re.search(r"(?m)^(" + re.escape(key) + r"[ \t]+)([^\r\n]*)", block)
    assert m, (key, block[:60])
    return block[:m.start(2)] + value + block[m.end(2):]


def get_line(block, key):
    m = re.search(r"(?m)^" + re.escape(key) + r"[ \t]+([^\r\n]*)", block)
    return m.group(1).split(";")[0].strip() if m else None


def nl(block):
    return "\r\n" if "\r\n" in block else "\n"
