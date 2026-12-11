"""Knightly orders, edb area (2026-11-29): the Montesa encampment.
Chain `order_montesa`, one level `montesa_encampment`: happiness_bonus bonus 4 (+20% public order, 5% a point as the
Sejm's order motion). Nobody can build it (the guard needs an event counter nothing sets, as dark_lair); ss63/orders.nut
plants it with Settlement.createBuilding while a Montesa company stands in the province and removes it otherwise.
Card art: CRPFR's minor chapter house picture. Between markers in the EDB; text in export_buildings.txt (UTF-16, CRLF)."""
import os, re, shutil
from orders_build.common import SD, EDB, rd, wr, backup, load_manifest, save_manifest
import medm_import as mi

CHAIN, LEVEL = "order_montesa", "montesa_encampment"
START = ";######################## KNIGHTLY ORDERS (orders_build) ########################"
END = ";######################## END KNIGHTLY ORDERS ########################"
TXT = os.path.join(SD, "text", "export_buildings.txt")
CULTURES = ["eastern_european", "northern_european", "southern_european", "middle_eastern", "greek"]
ART = os.path.join(mi.MODS, "CRPFR", "data", "ui", "northern_european", "buildings")
NAME = "Montesa Encampment"
DESC = ("Knights of the Order of Montesa have pitched their tents by the town. Their patrols keep the roads and the "
        "markets quiet, and the townsfolk mind their tempers while the white mantles are about. The camp moves on when "
        "the knights do.")
SHORT = "Montesa knights camp here: +20% public order while a Montesa company stands in the province."


def block():
    return "\n".join([START, "", f"building {CHAIN}", "{", f"  levels {LEVEL}", "  {",
                      f"    {LEVEL} requires event_counter ss63_order_never 1", "    {", "      capability", "      {",
                      "        happiness_bonus bonus 4", "      }", "      material wooden", "      construction  1",
                      "      cost  100", "      settlement_min village", "      upgrades", "      {", "      }", "    }",
                      "  }", "  plugins", "  {", "  }", "}", "", END, ""])


def text_lines():
    out = [f"{{{CHAIN}_name}}Knightly Orders", f"{{{LEVEL}}}{NAME}", f"{{{LEVEL}_desc}}{DESC}", f"{{{LEVEL}_desc_short}}{SHORT}"]
    for c in CULTURES:
        out += [f"{{{LEVEL}_{c}}}{NAME}", f"{{{LEVEL}_{c}_desc}}{DESC}", f"{{{LEVEL}_{c}_desc_short}}{SHORT}"]
    return out


def _strip_edb(t):
    return re.sub(re.escape(START) + r".*?" + re.escape(END) + r"\r?\n?", "", t, flags=re.S)


def _strip_txt(t):
    return "".join(l for l in t.splitlines(True) if not re.match(r"\{(%s_name|%s)[}_]" % (CHAIN, LEVEL), l))


def images():
    """(src, dst) pairs: card, constructed and construction pictures for every culture."""
    out = []
    for sub, suffix in (("", ""), ("", "_constructed"), ("construction", "")):
        src = os.path.join(ART, sub, f"#northern_european_dobrzyn_minor_ch{suffix}.tga")
        assert os.path.exists(src), src
        for c in CULTURES:
            out.append((src, os.path.join(SD, "ui", c, "buildings", sub, f"#{c}_{LEVEL}{suffix}.tga")))
    return out


def apply(dry):
    if dry:
        return f"edb block {len(block())} chars, {len(text_lines())} text lines, {len(images())} images (dry)"
    backup(EDB, "edb"); backup(TXT, "edb")
    e = rd(EDB)
    base = _strip_edb(e)
    nl = "\r\n" if "\r\n" in base else "\n"
    M = load_manifest()
    old = M.get("edb", {})
    edb_tail = old.get("edb_tail", base[len(base.rstrip("\r\n")):])
    wr(EDB, base.rstrip("\r\n") + nl + nl + block().replace("\n", nl))
    t = _strip_txt(rd(TXT, "utf-16"))
    txt_tail = old.get("txt_tail", t[len(t.rstrip("\r\n")):])
    wr(TXT, t.rstrip("\r\n") + "\r\n" + "\r\n".join(text_lines()) + "\r\n", "utf-16")
    files = []
    for src, dst in images():
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        files.append(os.path.relpath(dst, SD).replace("\\", "/"))
    M["edb"] = {"files": files, "edb_tail": edb_tail, "txt_tail": txt_tail}
    save_manifest(M)
    return f"chain {CHAIN} written, {len(files)} images"


def remove():
    M = load_manifest()
    me = M.get("edb")
    if not me:
        return "nothing to remove"
    e = _strip_edb(rd(EDB))
    wr(EDB, e.rstrip("\r\n") + me.get("edb_tail", ""))
    t = _strip_txt(rd(TXT, "utf-16"))
    wr(TXT, t.rstrip("\r\n") + me.get("txt_tail", ""), "utf-16")
    for rel in me["files"]:
        p = os.path.join(SD, rel)
        if os.path.exists(p):
            os.remove(p)
    M.pop("edb")
    save_manifest(M)
    return "removed"
