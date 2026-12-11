"""Dunland's own banner (user, 2026-12-02: their image = a black crow on brown). Until now Dunland showed Eriador's tree
(UI shield + disc, strat symbol / army flag cell 9 shared with Eriador) and its units carried no faction banner.
Dry run by default; --apply writes.

  * flag source: unit_models/flag_sources/factions/dunland.png (the user's image) + sources.tsv line
  * banner bearer banner_dunland: Eriador's grafted bearer (banner_eriador: mesh, body) with the crow flag pasted into
    the cloth rect of a copy of its attachment sheet, like build_faction_banners.py does (that tool is not rerun: it
    would drop rows later tools added). Dunland + Commonwealth (Enedwaith protectorate = the people's banner) + merc
    rows show the flag, every other owner the hidden-flag sheet. FIRST officer on every Dunland unit that can hold
    officers (no ships, no mixed units, no elephant-class mounts; a 4th officer drops the last).
  * identity: UI shields/disc = the crow on the brown field inside Dunland's own shield shapes (faction_symbols.py);
    strat symbol models_strat/symbol_dunland.cas (Angmar's cloth recoloured brown + the crow); own army-flag cell 37
    (symbols10.tga, next to Rhudaur's 36); loading logo symbol128_dunland.tga.
Backup: SS6.3/_backup_dunland_banner_2026-12-02 (+ created.txt). usage: python dunland_banner.py [--apply]
"""
import os
import re
import shutil
import tempfile
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
D = os.path.join(SS, "data")
sys.path[:0] = [os.path.join(HERE, "unit_models"), os.path.join(HERE, "me_build")]
import texio  # noqa: E402
from modeldb import parse, emit  # noqa: E402
import officer_flags_compose as compose  # noqa: E402
from build_officer_flags_lib import save_tc, rs, shade  # noqa: E402
import faction_symbols as FS  # noqa: E402
import faction_identity as FI  # noqa: E402
import engine_rules  # noqa: E402

FAC = "dunland"
SRC_IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dunland_banner_src.png")  # the source picture (not in the repository)
FLAG = os.path.join(HERE, "unit_models", "flag_sources", "factions", FAC + ".png")
FLAG_READ = FLAG
BROWN, BLACK = (147, 73, 0), (16, 12, 8)
STD_INDEX = 37
BODY = "banner_eriador"
OUT = "unit_models/_Units/ss63_banners/dunland"
CR, RING, CLOTH_ASPECT = (144, 1036, 1904, 2036), 12, 1.748 / 0.994
BK = os.path.join(SS, "_backup_dunland_banner_2026-12-02")
EDU = os.path.join(D, "export_descr_unit.txt")
MDB = os.path.join(D, "unit_models", "battle_models.modeldb")
FACS_TXT = os.path.join(D, "descr_sm_factions.txt")
writes, notes = [], []          # (abs path, kind, payload)


def rd(p):
    return open(p, "rb").read().decode("latin-1")


def crow(size):
    """The crow alone (black, alpha from darkness) fitted into size."""
    a = np.asarray(Image.open(FLAG_READ).convert("RGB")).astype(np.float32)
    lum = a.mean(2)
    bg = float(np.median(lum[:8, :8]))
    alpha = np.clip((bg - lum) / max(1.0, bg - 20), 0, 1)
    ys, xs = np.where(alpha > 0.5)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    rgba = np.zeros(a.shape[:2] + (4,), np.uint8)
    rgba[..., :3] = BLACK
    rgba[..., 3] = (alpha * 255).round().astype(np.uint8)
    em = Image.fromarray(rgba, "RGBA").crop(box)
    em.thumbnail(size, Image.LANCZOS)
    return em


def disc(size, ring=True):
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.ellipse((1, 1, size - 2, size - 2), fill=BROWN + (255,), outline=(40, 25, 10, 255) if ring else None,
              width=max(1, size // 32))
    em = crow((int(size * 0.8), int(size * 0.8)))
    out.alpha_composite(em, ((size - em.width) // 2, (size - em.height) // 2))
    return out


def flag_piece(pw, ph):
    img = Image.open(FLAG_READ).convert("RGBA")
    fa = img.width / img.height
    fw, fh = (pw, round(pw / fa)) if fa >= pw / ph else (round(ph * fa), ph)
    a = np.asarray(shade(compose.render({"kind": "flag"}, img, fw, fh, 0.0))).copy()
    a = np.pad(a, ((0, ph - fh), (0, pw - fw), (0, 0)), mode="edge")
    a[fh:, :, 3] = 0
    a[:, fw:, 3] = 0
    return Image.fromarray(a, "RGBA")


def put_cloth(sheet, piece, rect, ring=RING):
    x0, y0, x1, y1 = rect
    p = rs(piece, (x1 - x0, y1 - y0))
    a = np.pad(np.asarray(p), ((ring, ring), (ring, ring), (0, 0)), mode="edge")
    sheet.paste(Image.fromarray(a, "RGBA"), (x0 - ring, y0 - ring))


def main(apply):
    global FLAG_READ
    if not os.path.exists(FLAG):
        writes.append((FLAG, "copy", SRC_IMG))
        FLAG_READ = SRC_IMG
    build(apply)


def build(apply):
    # ---------------- bearer ----------------
    mdb_t = rd(MDB)
    count, _c, entries = parse(mdb_t)
    E = {e["name"].lower(): e for e in entries}
    assert "banner_dunland" not in E, "banner_dunland exists already"
    be = E[BODY]
    att_e = next(x for x in be["att"] if x[0] == "eriador")
    hidden = next(x for x in be["att"] if x[0] == "slave")[1]
    sheet, ahdr = texio.load(os.path.join(D, *att_e[1].split("/")))
    sheet = sheet.convert("RGBA")
    ph = 600
    put_cloth(sheet, flag_piece(round(ph * CLOTH_ASPECT), ph), CR)
    att_rel = f"{OUT}/att_dunland.texture"
    writes.append((os.path.join(D, *att_rel.split("/")), "texture", (sheet, ahdr)))
    show = {FAC, "commonwealth", "merc"}
    ne = {"name": "banner_dunland", "flag": be["flag"], "lods": [tuple(x) for x in be["lods"]],
          "tex": [tuple(x) for x in be["tex"]],
          "att": [(x[0], att_rel if x[0] in show else hidden, x[2], x[3]) for x in be["att"]],
          "mounts": [dict(x) for x in be["mounts"]], "torch": be["torch"]}
    body = mdb_t
    c2, (d0, d1), _ = parse(body)
    body = body[:d0] + str(c2 + 1) + body[d1:]
    if not body.endswith("\r\n"):
        body += " \r\n"
    body += emit(ne)
    c3, _, E3 = parse(body)
    assert c3 == count + 1 and len(E3) == len(entries) + 1
    notes.append(f"banner_dunland: {BODY} body, crow flag on {att_rel}; rows showing it: {sorted(show)}")

    # EDU: first officer on Dunland units
    edu = rd(EDU)
    eleph = {m.lower() for m in engine_rules.elephant_mounts()}
    out, pos, n, dropped, skipped, swapped = [], 0, 0, [], [], []
    for m in re.finditer(r"(?ms)^type[ \t]+[^\r\n]+\r?\n.*?(?=^type[ \t]|\Z)", edu):
        b = m.group(0)
        own = [x.strip() for x in (re.search(r"(?m)^ownership[ \t]+([^\r\n;]+)", b) or [None, ""])[1].split(",")]
        if FAC not in own or [o for o in own if o not in ("slave", "commonwealth")][:1] != [FAC]:
            continue
        typ = b.split("\n", 1)[0].split(None, 1)[1].strip()
        mnt = (re.search(r"(?m)^mount[ \t]+([^\r\n;]+)", b) or [None, ""])[1].strip().lower()
        if re.search(r"(?m)^category[ \t]+ship", b) or re.search(r"(?m)^soldiers\s", b) or mnt in eleph:
            skipped.append(typ)
            continue
        offs = re.findall(r"(?m)^officer[ \t]+(\S+)[ \t]*\r?\n", b)
        if "banner_dunland" in offs:
            continue
        nl = "\r\n" if "\r\n" in b else "\n"
        b2 = re.sub(r"(?m)^officer[ \t]+[^\r\n]*\r?\n", "", b)
        if offs and offs[0] == "banner_eriador":         # Eriador's flag stood in for Dunland's (FLAG_ALIAS)
            keep = ["banner_dunland"] + offs[1:]
            swapped.append(typ)
        else:
            keep = (["banner_dunland"] + offs)[:3]
            if len(offs) >= 3:
                dropped.append(f"{typ}: {offs[-1]}")
        sm = re.search(r"(?m)^soldier[ \t]+[^\r\n]*\r?\n", b2)
        b2 = b2[:sm.end()] + "".join(f"officer          {o}{nl}" for o in keep) + b2[sm.end():]
        out.append(edu[pos:m.start()] + b2)
        pos = m.end()
        n += 1
    edu = "".join(out) + edu[pos:]
    notes.append(f"EDU: banner_dunland first officer on {n} units ({len(swapped)} replaced banner_eriador); skipped {skipped}; dropped 4th {dropped}")

    # ---------------- identity ----------------
    FS.FLAGS[FAC] = (FAC, None, BROWN)

    def emblem(fac, size):                       # crow on the brown field (faction_symbols' _emblem contract)
        em = Image.new("RGBA", size, BROWN + (255,))
        c = crow((int(size[0] * 0.92), int(size[1] * 0.92)))
        em.alpha_composite(c, ((size[0] - c.width) // 2, (size[1] - c.height) // 2))
        return em, BROWN
    FS._emblem = emblem
    for rel in FS.targets(FAC):
        p = os.path.join(D, *(rel % FAC).split("/"))
        img = FS.disc(FAC) if rel == FS.DISC else FS.shield(FAC, rel)
        writes.append((p, "tga", img))
    # strat symbol: Angmar's cloth recoloured brown/black + the crow on it
    src = Image.open(os.path.join(D, "models_strat", "textures", "#banner_symbol_dominion.tga.dds")).convert("RGBA")
    sym = FI.recolour(src, BROWN, BLACK)
    cx, cy, s = FI.SYMBOL_SPOT
    c = crow((s, s))
    sym.alpha_composite(c, (cx - c.width // 2, cy - c.height // 2))
    base = os.path.join(D, "models_strat", "textures", f"#banner_symbol_{FAC}.tga")
    writes.extend([(base, "tga", sym), (base + ".dds", "dds", sym),
                   (os.path.join(D, "models_strat", f"symbol_{FAC}.cas"), "bytes", FI.cas_clone(FAC)),
                   (os.path.join(D, "loading_screen", "symbols", f"symbol128_{FAC}.tga"), "tga", disc(128))])
    sp = FI.sheet_path(STD_INDEX)
    sh = Image.open(sp + ".dds").convert("RGBA")
    cw, ch = sh.width // 2, sh.height // 2
    k = STD_INDEX % 4
    x0, y0 = (k % 2) * cw, (k // 2) * ch
    used = [int(x) for x in re.findall(r"(?m)^standard_index\s+(\d+)", rd(FACS_TXT))]
    assert STD_INDEX not in used, f"standard_index {STD_INDEX} is used by a faction"
    sh.paste(Image.new("RGBA", (cw, ch), (0, 0, 0, 0)), (x0, y0))   # leftover art in an unused cell
    sh.alpha_composite(disc(min(cw, ch) - 4), (x0 + 2, y0 + 2))
    writes.append((sp + ".dds", "dds", sh))
    if os.path.getsize(sp) > 0:
        writes.append((sp, "tga", sh))
    ft = rd(FACS_TXT)
    m = re.search(r"(?ms)^faction\s+%s\b.*?(?=^;;;;)" % FAC, ft)
    b = m.group(0)
    b2 = re.sub(r"(?m)^(symbol\s+)\S+", lambda x: x.group(1) + f"models_strat/symbol_{FAC}.cas", b, count=1)
    b2 = re.sub(r"(?m)^(loading_logo\s+)\S+", lambda x: x.group(1) + f"loading_screen/symbols/symbol128_{FAC}.tga", b2, count=1)
    b2 = re.sub(r"(?m)^(standard_index\s+)\d+", lambda x: x.group(1) + str(STD_INDEX), b2, count=1)
    assert b2 != b
    ft = ft.replace(b, b2, 1)
    notes.append(f"identity: {len(FS.targets(FAC))} UI symbols, symbol_{FAC}.cas, army flag cell {STD_INDEX} ({os.path.basename(sp)}), loading logo")

    print("\n".join(notes))
    print(f"{len(writes)} files")
    pv = os.path.join(tempfile.gettempdir(), "dunland_pv")
    os.makedirs(pv, exist_ok=True)
    for p, kind, payload in writes:
        if kind in ("tga", "dds"):
            payload.save(os.path.join(pv, os.path.basename(p).replace("#", "") + ".png"))
        elif kind == "texture":
            payload[0].resize((1024, 1024)).save(os.path.join(pv, "att_dunland.png"))
    if not apply:
        print("dry run - previews in", pv)
        return
    os.makedirs(BK, exist_ok=True)
    created = open(os.path.join(BK, "created.txt"), "a", encoding="utf-8")
    for p in [x[0] for x in writes] + [EDU, MDB, FACS_TXT]:
        if os.path.exists(p):
            rel = os.path.relpath(p, SS).replace(os.sep, "__")
            if not os.path.exists(os.path.join(BK, rel)):
                shutil.copy2(p, os.path.join(BK, rel))
        else:
            created.write(p + "\n")
    created.close()
    for p, kind, payload in writes:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if kind == "copy":
            shutil.copy2(payload, p)
        elif kind == "texture":
            save_tc(p, payload[0], payload[1])
        elif kind == "dds":
            save_tc(p, payload, b"")
        elif kind == "tga":
            payload.save(p)
        else:
            open(p, "wb").write(payload)
    with open(os.path.join(os.path.dirname(FLAG), "sources.tsv"), "a", encoding="utf-8") as f:
        f.write("dunland\tuser-supplied 2026-12-02 (Dunland: black crow on brown)\n")
    for p, t in ((EDU, edu), (MDB, body), (FACS_TXT, ft)):
        tmp = p + ".tmp"
        open(tmp, "wb").write(t.encode("latin-1"))
        os.replace(tmp, p)
    print("written; backup in", BK)


if __name__ == "__main__":
    main("--apply" in sys.argv)
