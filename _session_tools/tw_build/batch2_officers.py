"""Batch 2 (user 2026-12-03) officer / general swaps. Ledger .superpowers/sdd/2026-12-03-batch2/progress.md.
 3. Undead: general (named character + captain battle_model) and the officers of undead units -> tw_worm_cult
    (TESTWUP Worm Cult warlock). Standard bearers (tomb_banner ...) stay.
 5. Hell Host: Dremora-Kynreeve (batch2_units tw_dremora_kynreeve, general_unit) is the generals' unit; Hell Guard and
    Hell Blood Guard lose general_unit (they stay as elite units in the arrival stacks: arrivals.nut then spawns
    the generals with units.generalUnit(hell) = Dremora). Officers of hell units + named character / captain battle
    model -> tw_daedric_general (TESTWUP's Dremora officer/general look). Standard bearers (ban_*) stay.
 6. Champion Knights of Tzeentch: no longer the Uruks' (general unit rotation) -> owned by the Hell Host, not a
    general unit there (Dremora is).
usage: python batch2_officers.py [--apply] | --remove      (state: batch2_officers.json, exact old lines kept)"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tw_common as tc

SD = tc.SD
EDU = os.path.join(SD, "export_descr_unit.txt")
CHAR = os.path.join(SD, "descr_character.txt")
BACKUP = os.path.join(SD, "_backup_tw_batch2_2026-12-03")
STATE = os.path.join(HERE, "batch2_officers.json")
OFFICER = {"undead": "tw_worm_cult", "hell": "tw_daedric_general"}
FOOT_ONLY = {"undead"}      # officer model with only the foot (None) mount entry
NO_GENERAL = ["Hell Guard", "Hell Blood Guard"]
TZEENTCH = "Champion Knights of Tzeentch"


def is_banner(m):
    m = m.lower()
    return "banner" in m or m.startswith("ban_") or m.startswith("flag_")


def owners(b):
    return [f.strip() for f in tc.get(b, "ownership").split(",") if f.strip()]


def plan(edu, char):
    """[(file, old line, new line)] - every changed line, exact (CR kept)"""
    out = []
    for b in re.split(r"\n(?=type\s)", edu):
        typ = (re.match(r"type\s+(.*?)\s*$", b.split("\n")[0]) or [None, None])[1]
        if not typ:
            continue
        own = set(owners(b)) - {"slave", "merc"}
        fac = next((f for f in OFFICER if own == {f}), None)
        if fac in FOOT_ONLY and re.search(r"(?m)^category\s+cavalry", b):
            fac = None              # tw_worm_cult has no mounted modeldb entry: cavalry keep their officers
        for l in b.split("\n"):
            key = (l.split() or [""])[0]
            if fac and key == "officer" and not is_banner(l.split()[1]) and l.split()[1] != OFFICER[fac]:
                out.append(("edu", typ, l, re.sub(r"(officer\s+)\S+", r"\g<1>" + OFFICER[fac], l, count=1)))
            if typ in NO_GENERAL and key == "attributes" and "general_unit" in l:
                out.append(("edu", typ, l, re.sub(r",\s*general_unit\b", "", l)))
            if typ == TZEENTCH and key == "attributes" and "general_unit" in l:
                out.append(("edu", typ, l, re.sub(r",\s*general_unit\b", "", l)))
            if typ == TZEENTCH and key == "ownership" and "uruks" in l:
                out.append(("edu", typ, l, re.sub(r"\buruks\b", "hell", l)))
    # descr_character: the battle_model of the named character + general (captain) blocks of undead and hell
    fac, typ = None, None
    for l in char.split("\n"):
        s = l.strip()
        if s.startswith("type"):
            typ = s.split(None, 1)[1].strip()
        elif s.startswith("faction"):
            fac = s.split(None, 1)[1].strip()
        elif s.startswith("battle_model") and fac in OFFICER and typ in ("named character", "general"):
            new = re.sub(r"(battle_model\s+)\S+", r"\g<1>" + OFFICER[fac], l, count=1)
            if new != l:
                out.append(("char", f"{typ}/{fac}", l, new))
    return out


def edit(text, changes, forward=True):
    """apply line changes inside each unit's own block (the same officer line repeats across units)"""
    if not changes:
        return text
    by_type = {}
    for _f, typ, old, new in changes:
        by_type.setdefault(typ, []).append((old, new) if forward else (new, old))
    parts = re.split(r"(\n)(?=type\s)", text)
    for i, p in enumerate(parts):
        m = re.match(r"type\s+(.*?)\s*$", p.split("\n")[0])
        if m and m.group(1) in by_type:
            lines = p.split("\n")
            for old, new in by_type[m.group(1)]:
                j = lines.index(old)          # ValueError: the file changed since the plan
                lines[j] = new
            parts[i] = "\n".join(lines)
    return "".join(parts)


def edit_char(text, changes, forward=True):
    lines = text.split("\n")
    for _f, _k, old, new in changes:
        a, b = (old, new) if forward else (new, old)
        j = lines.index(a)
        lines[j] = b
    return "\n".join(lines)


MDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
# review 2026-12-03: the Tzeentch knights' rider + horse models had texture rows for merc/uruks only -> hell row
HELL_ROWS = {"champion_knights_of_tzeentch": "uruks", "tzeentch_champion_armoured_horse": "uruks"}


def hell_rows(add):
    """add (or take back) a hell texture/attachment row, copied from the uruks row, on the HELL_ROWS models"""
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "unit_models"))
    from modeldb import parse, emit
    st = tc.rd(MDB)
    count, _c, E = parse(st)
    done = 0
    for e in sorted([e for e in E if e["name"].lower() in HELL_ROWS], key=lambda e: -e["span"][0]):
        src = HELL_ROWS[e["name"].lower()]
        has = any(r[0] == "hell" for r in e["tex"])
        if add == has:
            continue
        for k in ("tex", "att"):
            if add:
                row = next((r for r in e[k] if r[0] == src), None)
                if row:
                    e[k] = list(e[k]) + [("hell",) + tuple(row[1:])]
            else:
                e[k] = [r for r in e[k] if r[0] != "hell"]
        s, t = e["span"]
        st = st[:s] + emit(e) + st[t:]
        done += 1
    c2, _, E2 = parse(st)
    assert c2 == count and len(E2) == len(E), (c2, count)
    if done:
        open(MDB, "w", encoding="latin-1", newline="").write(st)
    print("hell rows", "added" if add else "removed", done)


def main():
    if "--remove" in sys.argv:
        hell_rows(False)
        st = json.load(open(STATE))
        edu, char = tc.rd(EDU), tc.rd(CHAR)
        new_edu = edit(edu, [c for c in st if c[0] == "edu"], forward=False)
        new_char = edit_char(char, [c for c in st if c[0] == "char"], forward=False)
        open(EDU, "w", encoding="latin-1", newline="").write(new_edu)
        open(CHAR, "w", encoding="latin-1", newline="").write(new_char)
        os.remove(STATE)
        print("reverted", len(st))
        return
    edu, char = tc.rd(EDU), tc.rd(CHAR)
    P = plan(edu, char)
    from collections import Counter
    print(Counter((c[0], c[3].split()[0], c[3].split()[1] if len(c[3].split()) > 1 else "") for c in P).most_common(12))
    if "--apply" not in sys.argv:
        for c in P[:6]:
            print(c)
        return
    os.makedirs(BACKUP, exist_ok=True)
    hell_rows(True)
    for p in (EDU, CHAR):
        dst = os.path.join(BACKUP, "pre_officers_" + os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    new_edu = edit(edu, [c for c in P if c[0] == "edu"])
    new_char = edit_char(char, [c for c in P if c[0] == "char"])
    open(EDU, "w", encoding="latin-1", newline="").write(new_edu)
    open(CHAR, "w", encoding="latin-1", newline="").write(new_char)
    old = json.load(open(STATE)) if os.path.exists(STATE) else []
    json.dump(old + [list(c) for c in P], open(STATE, "w"), indent=1)
    print("applied", len(P))


if __name__ == "__main__":
    main()
