"""Task 4 gate (user note officer_changes.md, plan ruling 10). usage: python -m dec03.test_officers"""
import sys, collections
from dec03.common import *
from modeldb import parse

LAST = {"kievan_rus": "ataman", "venice": "doge", "florence": "doge", "genoa": "doge", "milan": "doge", "papal": "doge",
        "sicily": "doge", "pskov": "don_general", "vladimir_suzdal": "don_general", "georgia": "gruzin",
        "cilicia": "gruzin", "poland": "hetman_general", "france": "loui", "tatars": "tat_gen",
        "toulouse": "loui", "croatia": "doge"}   # user 2026-12-03: Toulouse = French regional; Ragusa = Croatia nation
HOLDER = {"pskov": "don", "vladimir_suzdal": "don", "georgia": "gru", "cilicia": "gru", "tatars": "tat"}


def officers(b):
    return re.findall(r"(?m)^officer[ \t]+(\S+)", b)


def main():
    t, edb = rd(EDU), rd(EDB)
    ents = parse(rd(MODDB))[2]
    E = {e["name"].lower(): e for e in ents}
    nat = collections.defaultdict(set)
    for m in re.finditer(r'recruit_pool\s+"([^"]+)"[^\r\n]*?hidden_resource (prot_[a-z_]+)', edb):
        nat[m.group(2)[5:]].add(m.group(1))
    brit = set(re.findall(r'recruit_pool\s+"([^"]+)"[^\r\n]*?hidden_resource school_britonus', edb))
    bad = []
    blocks = {n: t[s:e] for n, s, e in edu_blocks(t)}
    for n, last in LAST.items():
        for u in sorted(nat[n]):
            o = officers(blocks[u])
            if len(o) != 3 or o[2] != P + last:
                bad.append(f"{u} ({n}): last officer {o[2:] } != {P + last}")
            if n in HOLDER and not o[0].startswith(f"bearer_{HOLDER[n]}_"):
                bad.append(f"{u} ({n}): banner holder {o[:1]} not bearer_{HOLDER[n]}_*")
    for u in sorted(brit):
        b = blocks[u]
        if " Legion " in u or re.search(r"(?m)^soldiers\b", b):
            continue
        for o in officers(b):
            if (o.startswith(("flag_", "bearer_")) and not o.startswith("bearer_enk_")) and o != "banner_europa":
                bad.append(f"{u} (Britonus): flag officer {o} not on English_Knights_ug1 (bearer_enk_*)")
    for u, b in blocks.items():
        if " Legion " not in u:
            continue
        o = officers(b)
        # foot lines take the foot-only copy (user 2026-12-03: the horse-first general rode underground)
        rg = P + "roman_general" + ("" if re.search(r"(?m)^mount\b", b) else "_foot")
        if len(o) != 3 or not o[0].startswith("bearer_rc_") or o[2] != rg:
            bad.append(f"{u} (Legion): officers {o}")
    # every officer model exists, has texture rows for the unit's owners and a mount for the unit's kind
    for u, b in blocks.items():
        own = [x.strip() for x in (get_line(b, "ownership") or "").split(",") if x.strip()]
        mounted = bool(re.search(r"(?m)^mount\b", b))
        for o in officers(b):
            if not o.startswith((P, "bearer_rc_", "bearer_enk_", "bearer_don_", "bearer_gru_", "bearer_tat_")):
                continue
            e = E.get(o.lower())
            if not e:
                bad.append(f"{u}: officer {o} not in modeldb"); continue
            rows = {r[0] for r in e["tex"]}
            miss = [f for f in own if f not in rows]
            if miss:
                bad.append(f"{u}: officer {o} has no texture row for {miss}")
            kinds = {m["type"].lower() for m in e["mounts"]}
            if ("horse" not in kinds) if mounted else ("none" not in kinds):
                bad.append(f"{u}: officer {o} has no {'horse' if mounted else 'foot'} mount ({sorted(kinds)})")
    print("\n".join(bad[:40]) + (f"\n... {len(bad)} problems" if bad else "test_officers: OK"))
    return not bad


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
