"""Texts and pictures of the outposts' buildings. A copied level wears its source's name, text and picture; the pictures come
from the mod's own ui folder, else out of the base game's packs, and are kept in outposts/art."""
import os, re, shutil, sys
from . import rules as R
HERE = os.path.dirname(os.path.abspath(__file__))
SD = os.path.join(os.path.dirname(os.path.dirname(HERE)), "data")
ART = os.path.join(HERE, "art")
TXT = os.path.join(SD, "text", "export_buildings.txt")
CULTURES = ["eastern_european", "northern_european", "southern_european", "middle_eastern", "greek"]
OURS = "northern_european"                                    # the Commonwealth's culture
SHOTS = (("", ""), ("", "_constructed"), ("construction", ""))
KEEP_OLD = "Only temples can be raised beside it."
KEEP_NEW = "Smiths, towers and a shrine can be raised beside it. The next keep also raises better walls."


def new_levels():
    """[(level, the level whose picture it wears)]"""
    out = [(l, R.PICTURES.get(l, "montesa_encampment")) for l in R.TEXTS]
    return out + list(R.sources().items())


def source_picture(level, sub="", suffix=""):
    """a file in outposts/art, fetched there the first time"""
    src = dict(new_levels())[level]
    kept = os.path.join(ART, f"{src}{'_' + sub if sub else suffix}.tga")
    if not os.path.exists(kept):
        rel = "/".join(x for x in ("ui", OURS, "buildings", sub, f"#{OURS}_{src}{suffix}.tga") if x)
        os.makedirs(ART, exist_ok=True)
        loose = os.path.join(SD, *rel.split("/"))
        if os.path.exists(loose):
            shutil.copyfile(loose, kept)
        else:
            sys.path.insert(0, os.path.join(os.path.dirname(HERE), "settlement_stretch"))
            import packs
            key = next(k for k in ("data/" + rel, rel) if k in packs.index())
            with open(kept, "wb") as f:
                f.write(packs.read(key))
    return kept


def pictures():
    """[(file in art, file in the game)]"""
    return [(source_picture(l, sub, suf), os.path.join(SD, "ui", c, "buildings", sub, f"#{c}_{l}{suf}.tga"))
            for l, _ in new_levels() for sub, suf in SHOTS for c in CULTURES]


def read():
    return open(TXT, "rb").read().decode("utf-16")


def texts(t):
    """{level: (name, description, short)}; a copy reads its source's"""
    out = dict(R.TEXTS)
    get = lambda k: re.search(r"(?m)^\{" + re.escape(k) + r"\}([^\r\n]*)", t)
    for new, old in R.sources().items():
        row = [get(f"{old}_{OURS}{x}") or get(f"{old}{x}") for x in ("", "_desc", "_desc_short")]
        assert all(row), old
        row = [m[1] for m in row]
        if new in R.INN_REFILL:
            pct = f"{R.INN_REFILL[new]}%"
            row = [row[0], row[1] + f" Companies quartered here, legions and knightly orders excepted, regain {pct} of their men every turn.",
                   row[2] + f" Refills troops by {pct} a turn."]
        if new == "v_logging":
            row = [row[0], row[1] + f" It brings in {R.LOGGING_PAY} florins a turn.", row[2] + f" Brings in {R.LOGGING_PAY} a turn."]
        out[new] = tuple(row)
    return out


def lines(t):
    out = [f"{{{c}_name}}{n}" for c, n in R.CHAIN_NAMES.items()]
    for l, (name, desc, short) in texts(t).items():
        for c in ("", *("_" + c for c in CULTURES)):
            out += [f"{{{l}{c}}}{name}", f"{{{l}{c}_desc}}{desc}", f"{{{l}{c}_desc_short}}{short}"]
    return out


def text_keys():
    ks = {m[1] for l in lines(read()) if (m := re.match(r"\{([^}]+)\}.", l))}
    return {(l, c) for l, _ in new_levels() for c in CULTURES if {f"{l}_{c}", f"{l}_{c}_desc", f"{l}_{c}_desc_short"} <= ks}


def strip(t):
    ours = {m[1] for l in lines(t) if (m := re.match(r"\{([^}]+)\}", l))}
    return "".join(l for l in t.splitlines(True) if not ((m := re.match(r"\{([^}]+)\}", l)) and m[1] in ours)).replace(KEEP_NEW, KEEP_OLD)


def _write(t):
    with open(TXT + ".tmp", "wb") as f:
        f.write(b"\xff\xfe" + t.encode("utf-16-le"))
    os.replace(TXT + ".tmp", TXT)
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")


def with_ours(t):
    t = strip(t)
    return t.rstrip("\r\n").replace(KEEP_OLD, KEEP_NEW) + "\r\n" + "\r\n".join(lines(t)) + "\r\n"


def install():
    _write(with_ours(read()))
    for src, dst in pictures():
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)


def uninstall():
    _write(strip(read()))
    for _, dst in pictures():
        if os.path.exists(dst):
            os.remove(dst)
