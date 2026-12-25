"""Traits and ancillaries go by kind (spec: rewards that name an enemy go by kind). export_descr_character_traits.txt and
export_descr_ancillaries.txt name `forest` / `undead` in trigger conditions and `Combat_V_Faction_FOREST/UNDEAD` effects;
after the split those must reach every beast / dead faction.

Conditions have no "or", so per trigger block:
  * a condition that needs ONE faction of the kind (GeneralFoughtFaction / FactionType / OriginalFactionType /
    I_NumberOfHeirs X, and `not I_NumberOfSettlements X = 0` = X is alive) -> the trigger is cloned once per other
    member, every X in the clone replaced (clones sit between ';hs_split clone' / ';hs_split end' comment lines);
  * a condition that needs ALL of them (`not GeneralFoughtFaction X`, `not FactionType X`, `I_NumberOfSettlements X = 0`)
    -> one more line per other member right after it;
  * `Effect Combat_V_Faction_X n` -> the same effect for every other member.
Triggers about named settlements (I_SettlementOwner) are left alone. Everything added names a new faction, so
unplan() removes exactly that."""
import os, re
from . import common as C

FILES = [os.path.join(C.SD, "export_descr_character_traits.txt"), os.path.join(C.SD, "export_descr_ancillaries.txt")]
KINDS = {"forest": [f for f in C.BEASTS if f != "forest"], "undead": [f for f in C.DEAD if f != "undead"]}
NEW = [f for f in C.FACTIONS if f not in KINDS]
COND = r"(GeneralFoughtFaction|FactionType|OriginalFactionType|I_NumberOfHeirs|I_NumberOfSettlements)"
OPEN, CLOSE = ";hs_split clone", ";hs_split end"


def _cond_re(fac):
    return re.compile(r"\b%s\s+%s\b" % (COND, fac))


def _mode(lines, fac):
    """'clone', 'and' or None for this trigger and template faction"""
    if any(re.search(r"I_SettlementOwner\s+\S+\s*=\s*%s\b" % fac, l) for l in lines):
        return None
    mode = None
    for l in lines:
        m = _cond_re(fac).search(l)
        if not m:
            continue
        neg = re.search(r"\bnot\s+$", l[:m.start()]) is not None
        dead_test = m.group(1) == "I_NumberOfSettlements" and re.search(r"=\s*0\b", l[m.end():])
        if m.group(1) == "I_NumberOfSettlements" and not dead_test:
            return "clone"
        all_of = (neg and not dead_test) or (dead_test and not neg)
        if not all_of:
            return "clone"
        mode = "and"
    return mode


def _expand_block(lines, nl):
    blocks = [lines]
    for fac, others in KINDS.items():
        out = []
        for b in blocks:
            mode = _mode(b, fac)
            if mode == "clone":
                out.append(b)
                for o in others:
                    c = [_cond_re(fac).sub(lambda m: f"{m.group(1)} {o}", l) for l in b]
                    c[0] = c[0].rstrip() + f"_hs_{o}"
                    out.append(c)
            elif mode == "and":
                nb = []
                for l in b:
                    nb.append(l)
                    if _cond_re(fac).search(l):
                        ind = re.match(r"\s*", l).group(0)
                        if l.lstrip().startswith("Condition"):
                            ind += "      "
                        body = re.sub(r"^\s*(Condition|and)\s+", "", l)
                        for o in others:
                            nb.append(ind + "and " + _cond_re(fac).sub(lambda m: f"{m.group(1)} {o}", body))
                out.append(nb)
            else:
                out.append(b)
        blocks = out
    first, clones = blocks[0], blocks[1:]
    res = list(first)
    for c in clones:
        res += [OPEN] + c + [CLOSE]
    return res


def unplan(text):
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    out, skip = [], False
    new_cond = re.compile(r"^\s*and\s+(not\s+)?%s\s+(%s)\b" % (COND, "|".join(NEW)))
    new_eff = re.compile(r"^\s*Effect\s+Combat_V_Faction_(%s)\b" % "|".join(f.upper() for f in NEW))
    for l in lines:
        if l == OPEN:
            skip = True; continue
        if l == CLOSE:
            skip = False; continue
        if skip or new_cond.match(l) or new_eff.match(l):
            continue
        out.append(l)
    return nl.join(out)


def plan(text):
    base = unplan(text)
    nl = "\r\n" if "\r\n" in base else "\n"
    lines = base.split(nl)
    out, i = [], 0
    while i < len(lines):
        l = lines[i]
        m = re.match(r"^(\s*)Effect\s+Combat_V_Faction_(FOREST|UNDEAD)\b(.*)$", l)
        if m:
            out.append(l)
            for o in KINDS[m.group(2).lower()]:
                out.append(f"{m.group(1)}Effect Combat_V_Faction_{o.upper()}{m.group(3)}")
            i += 1; continue
        if l.startswith("Trigger "):
            j = i + 1
            while j < len(lines) and not lines[j].startswith(("Trigger ", ";---", "Trait ", "Ancillary ")):
                j += 1
            k = j                                    # the block's last content line
            while k > i + 1 and (not lines[k - 1].strip() or lines[k - 1].lstrip().startswith(";")):
                k -= 1
            out += _expand_block(lines[i:k], nl) + lines[k:j]
            i = j; continue
        out.append(l)
        i += 1
    return nl.join(out)


def apply(dry=False):
    res = []
    for p in FILES:
        cur = C.rd(p)
        new = plan(cur)
        if dry:
            res.append(f"{os.path.basename(p)}: {'would change' if new != cur else 'unchanged'}"); continue
        if new != cur:
            C.backup(p); C.wr(p, new)
        res.append(f"{os.path.basename(p)}: applied")
    return "traits: " + ", ".join(res)


def remove():
    for p in FILES:
        cur = C.rd(p)
        new = unplan(cur)
        if new != cur:
            C.wr(p, new)
    return "traits: removed"
