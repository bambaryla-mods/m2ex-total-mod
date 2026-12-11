"""TEMP in-game preview of a roster proposal in DaC EUR's custom battle (planning aid, touches DaC only).
usage: python dac_preview.py apply <ss_faction> <dac_faction> [--dry]    e.g. apply arnor turks
       python dac_preview.py revert [--dry]
apply: reads the <ss_faction> section of docs/ME_ROSTER_PROPOSAL.md. Every DaC unit proposed there (Replace or Add as
new) is given to <dac_faction> (ownership + era 0-2). Replacements are renamed to the SS6.3 unit they would become, new
units get " (new)". Every other unit loses <dac_faction>. Originals of every touched EDU block and text line go to
dac_preview.json; revert puts back only those (run it before dac_hide_known / dac_ownership_trim reverts)."""
import os, re, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.abspath(os.path.join(HERE, ".."))
D = os.path.join(os.path.dirname(SS), "Divide_and_Conquer_EUR", "data")
EDU, TXT = os.path.join(D, "export_descr_unit.txt"), os.path.join(D, "text", "export_units.txt")
DOC = os.path.join(SS, "docs", "ME_ROSTER_PROPOSAL.md")
STORE = os.path.join(HERE, "dac_preview.json")
OWN = re.compile(r"(?m)^ownership[ \t]+([^\r\n;]*)([^\r\n]*)")
ERA = re.compile(r"(?m)^era \d[^\r\n]*\r?\n")


def proposal(fac):
    sec = re.search(rf"(?ms)^## [^\n]*\(`{fac}`\)\n(.*?)(?=^## )", open(DOC, encoding="utf-8").read()).group(1)
    ren = {}
    for m in re.finditer(r"(?m)^\| ([^|]+?) \| [^|]+ \| [^|]+ \| (?:Replace model|CLONE with model) -> \*\*[^*]+\*\* \(DaC [^,]+, `([^`]+)`", sec):
        ren[m.group(2).split(";")[0].strip()] = m.group(1).strip()  # group 1 = SS6.3 name
    new = sec.split("### DaC units to add as new")[1].split("### DaC units skipped")[0]
    for m in re.finditer(r"(?m)^\| ([^|]+?) \| ([^|]+?) \| ", new):
        if m.group(1) not in ("DaC unit", "---"):
            ren.setdefault(m.group(2).split(";")[0].strip(), m.group(1).strip() + " (new)")
    return ren


def apply(fac, dfac, dry):
    if os.path.exists(STORE):
        sys.exit("a preview is already applied: revert it first")
    ren = proposal(fac)
    raw = open(EDU, encoding="latin-1", newline="").read()
    parts = re.split(r"(?=^type\s)", raw, flags=re.M)
    store, dicts, found = {"blocks": {}, "text": {}}, {}, set()
    for i, b in enumerate(parts):
        m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
        om = OWN.search(b)
        if not m or not om:
            continue
        ty = m.group(1)
        own = [x.strip() for x in om.group(1).split(",") if x.strip()]
        eras = ERA.findall(b)
        nl = "\r\n" if "\r\n" in b else "\n"
        if ty in ren:
            found.add(ty)
            new_own = own + ([dfac] if dfac not in own else [])
            new_era = [f"era {k}\t\t\t\t{dfac}{nl}" for k in range(3)]
            dicts[(re.search(r"(?m)^dictionary\s+(\S+)", b).group(1)).lower()] = ren[ty]
        elif dfac in own or any(dfac in e for e in eras):
            new_own = [x for x in own if x != dfac] or ["slave"]
            new_era = []
            for e in eras:
                fs = [x.strip() for x in re.sub(r"^era \d[ \t]+", "", e).split(";")[0].split(",") if x.strip() and x.strip() != dfac]
                if fs:
                    new_era.append(e[:5] + "\t\t\t\t" + ", ".join(fs) + nl)
        else:
            continue
        store["blocks"][ty] = b
        b = ERA.sub("", b)
        om = OWN.search(b)
        parts[i] = b[:om.start()] + "ownership        " + ", ".join(new_own) + om.group(2) + nl + "".join(new_era) + b[om.end():].lstrip("\r\n") \
            if False else b[:om.start()] + "ownership        " + ", ".join(new_own) + om.group(2) + b[om.end():om.end() + len(nl)] + "".join(new_era) + b[om.end() + len(nl):]
    txt = open(TXT, encoding="utf-16", newline="").read()
    lines = txt.split("\n")
    for j, l in enumerate(lines):
        m = re.match(r"\{([^}]+)\}", l)
        if m and m.group(1).lower() in dicts:
            store["text"][str(j)] = l
            lines[j] = "{" + m.group(1) + "}" + dicts[m.group(1).lower()] + ("\r" if l.endswith("\r") else "")
    print(f"preview {fac} -> {dfac}: {len(found)}/{len(ren)} units found, {len(store['blocks'])} EDU blocks, {len(store['text'])} text lines",
          "(dry)" if dry else "")
    for ty in sorted(set(ren) - found):
        print("  NOT FOUND in DaC EDU:", ty)
    for ty in sorted(found):
        print(f"  {ty} -> {ren[ty]}")
    if not dry:
        open(EDU, "w", encoding="latin-1", newline="").write("".join(parts))
        open(TXT, "w", encoding="utf-16", newline="").write("\n".join(lines))
        json.dump(store, open(STORE, "w", encoding="utf-8"), ensure_ascii=False)


def _restored(store, raw, txt):
    parts = re.split(r"(?=^type\s)", raw, flags=re.M)
    n = 0
    for i, b in enumerate(parts):
        m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
        if m and m.group(1) in store["blocks"]:
            parts[i] = store["blocks"][m.group(1)]
            n += 1
    lines = txt.split("\n")
    for j, l in store["text"].items():
        lines[int(j)] = l
    return "".join(parts), "\n".join(lines), n


def originals():
    """(EDU text, export_units text) as they were before the applied preview; the files as they are if none is applied."""
    raw = open(EDU, encoding="latin-1", newline="").read()
    txt = open(TXT, encoding="utf-16", newline="").read()
    if not os.path.exists(STORE):
        return raw, txt
    edu, txt, _ = _restored(json.load(open(STORE, encoding="utf-8")), raw, txt)
    return edu, txt


def revert(dry):
    store = json.load(open(STORE, encoding="utf-8"))
    edu, txt, n = _restored(store, open(EDU, encoding="latin-1", newline="").read(), open(TXT, encoding="utf-16", newline="").read())
    print("revert:", n, "EDU blocks,", len(store["text"]), "text lines", "(dry)" if dry else "")
    if not dry:
        open(EDU, "w", encoding="latin-1", newline="").write(edu)
        open(TXT, "w", encoding="utf-16", newline="").write(txt)
        os.remove(STORE)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--dry"]
    apply(a[1], a[2], "--dry" in sys.argv) if a[0] == "apply" else revert("--dry" in sys.argv)
