"""Gondor Militia swaps (user 2026-11-27: "swap gondor militia for a gondor unit"; then the cavalry too: "yep").
The Commonwealth's Dol Amroth fief (prot_amroth) carried two Dol Amroth units named after Gondor ("Gondor Militia" and
"Gondor Cavalry Militia") that wear Dol Amroth's look. A unit can sit in only ONE regional nation
(castle_keep.regional_lines keeps one line set per unit) and Gondor's own units are already in the Gondorian fief, so
the CW gets a CW-only COPY of the Gondor unit each was once made from, shown under the old name, on the old unit's
Dol Amroth Keep lines. Dol Amroth (the AI faction) keeps its own units untouched.
Per swap (OLD Dol Amroth unit, SRC Gondor unit, NEW CW copy):
- EDU: new block NEW (ownership commonwealth, no era/merc); `commonwealth` dropped from OLD.
- castle_keep_lines.json: OLD's stored prot_amroth lines renamed to NEW (castle_keep.py rebuilds the Keep from it).
- me_protectorates_manifest.json: OLD out of owned_added, OLD's CW card copies out of cards_copied (and deleted);
  me_prot_roster._excluded keeps OLD out of the roster on a re-run (EXCLUDED there).
- text (name = OLD's display name) + CW cards copied from SRC.
usage: python gondor_militia.py [--apply]      backup: data/_backup_tw_phase3_2026-11-27/gondor_militia/[<NEW>/]
Swaps already applied are skipped. After --apply: the EDB re-run order (castle_keep.py --apply first)."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
MOD = os.path.dirname(TOOLS)
SD = os.path.join(MOD, "data")
EDU = os.path.join(SD, "export_descr_unit.txt")
TXT = os.path.join(SD, "text", "export_units.txt")
STORE = os.path.join(TOOLS, "castle_keep_lines.json")
MAN = os.path.join(TOOLS, "me_build", "me_protectorates_manifest.json")
BK = os.path.join(SD, "_backup_tw_phase3_2026-11-27", "gondor_militia")
# ("Gondor Militia", "gondor light swordsmen", "cw_gondor_militia") was the first swap (backup at BK); that unit was deleted
# on 2026-12-18 with the limited protectorate rosters (prot_trim.py)
SWAPS = [("Gondor Cavalry Militia", "Gondor Cavalry", "cw_gondor_cavalry_militia")]
rd = lambda p: open(p, encoding="latin-1", newline="").read()


def block_span(edu, typ):
    m = re.search(r"(?m)^type\s+%s\s*(;[^\r\n]*)?\r?$" % re.escape(typ), edu)
    end = re.search(r"(?m)^type\s", edu[m.end():])
    return m.start(), m.end() + (end.start() if end else len(edu) - m.end())


def dictionary(edu, typ):
    return re.search(r"(?m)^dictionary\s+(\S+)", edu[slice(*block_span(edu, typ))]).group(1)


def edu_text(edu, old, src, new):
    s, e = block_span(edu, src)
    nl = "\r\n" if "\r\n" in edu else "\n"
    b = edu[s:e].rstrip("\r\n")
    out = []
    for l in b.splitlines():                     # the source block may be LF inside a CRLF file
        if re.match(r"(era \d|info_pic_dir|card_pic_dir)\b", l):
            continue
        if l.startswith("type "):
            l = f"type             {new}"
        elif l.startswith("dictionary "):
            l = f"dictionary       {new}      ; CW copy of '{src}' for the Dol Amroth fief (tw_build/gondor_militia.py 2026-11-27)"
        elif l.startswith("ownership "):
            l = "ownership        commonwealth"
        elif l.startswith("attributes "):
            at = [a.strip() for a in l.split(None, 1)[1].split(";")[0].split(",") if a.strip() and a.strip() != "mercenary_unit"]
            l = "attributes       " + ", ".join(at)
        out.append(l)
    s2, e2 = block_span(edu, old)
    blk = re.sub(r"(?m)^(ownership\s+)([^;\r\n]*)", lambda m: m.group(1) + ", ".join(
        x.strip() for x in m.group(2).split(",") if x.strip() and x.strip() != "commonwealth"), edu[s2:e2], count=1)
    edu = edu[:s2] + blk + edu[e2:]
    return edu.rstrip("\r\n") + nl + nl + nl.join(out) + nl


def swap(old, src, new, apply):
    edu = rd(EDU)
    if re.search(r"(?m)^type\s+%s\s*\r?$" % re.escape(new), edu):
        print(f"{new}: already applied"); return
    new_edu = edu_text(edu, old, src, new)
    store = json.load(open(STORE))
    moved = 0
    for r in store:
        if r["unit"] == old and "prot_amroth" in r["cond"] and "commonwealth" in r["cond"]:
            r["unit"] = new
            moved += 1
    man = json.load(open(MAN, encoding="utf-8"))
    t = open(TXT, encoding="utf-16", newline="").read()
    src_dic, old_dic = dictionary(edu, src), dictionary(edu, old)
    get = lambda k: (re.search(r"(?m)^\{%s\}([^\r\n]*)" % re.escape(k), t) or [None, ""])[1]
    text = [(new, get(old_dic) or old), (new + "_descr", get(src_dic + "_descr")), (new + "_descr_short", get(src_dic + "_descr_short"))]
    cards = [c for c in man.get("cards_copied", []) if re.search(r"[#\\/]%s(_info)?\.tga$" % re.escape(old_dic), c)]
    print(f"{new}: copy of {src}, shown '{text[0][1]}'; commonwealth out of {old}; stored keep lines renamed {moved}; "
          f"manifest owned_added had it: {old in man['owned_added']}; CW card copies to drop {len(cards)}", "" if apply else "(dry)")
    if not apply:
        return
    bk = os.path.join(BK, new)
    os.makedirs(bk, exist_ok=True)
    for f in (EDU, TXT, STORE, MAN):
        if not os.path.exists(os.path.join(bk, os.path.basename(f))):
            shutil.copy2(f, bk)
    open(EDU, "w", encoding="latin-1", newline="").write(new_edu)
    json.dump(store, open(STORE, "w"), indent=0)
    man["owned_added"] = [u for u in man["owned_added"] if u != old]
    man["cards_copied"] = [c for c in man.get("cards_copied", []) if c not in cards]
    json.dump(man, open(MAN, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for c in cards:
        if os.path.exists(c) and os.sep + "commonwealth" + os.sep in os.path.normpath(c):
            os.remove(c)
    nl = "\r\n" if "\r\n" in t else "\n"
    open(TXT, "w", encoding="utf-16", newline="").write(t.rstrip("\r\n") + nl + "".join("{%s}%s%s" % (k, v, nl) for k, v in text))
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    for sub, pat in (("units", "#%s.tga"), ("unit_info", "%s_info.tga")):
        s = os.path.join(SD, "ui", sub, "commonwealth", pat % src_dic)
        d = os.path.join(SD, "ui", sub, "commonwealth", pat % new)
        if os.path.exists(s) and not os.path.exists(d):
            shutil.copy2(s, d)
    print(f"{new}: applied")


def main(apply):
    for old, src, new in SWAPS:
        swap(old, src, new, apply)


if __name__ == "__main__":
    main("--apply" in sys.argv)
