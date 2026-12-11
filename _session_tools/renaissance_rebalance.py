"""Renaissance unit rebalance (2026-11-18; RETARGETED 2026-11-22 by the power pass: reference = Dale + Rohan at the same rank,
no gamma/clamp, prices untouched - docs/features/2026-11-21-cw-power-pass.md). Replaces the build's "every stat = max(source, European pair)" rule,
which made levies (Chude Militia, Irish Kerns, Sami Axemen...) as strong as Gondor elites because several European
pairs are Gondor-elite anchors.

Rule: percentile mapping, per source mod (MEDM, CRPFR and Tsardoms use different scales).
  Buckets: (infantry|cavalry, missile|melee), generals left out of every population.
  q = the unit's overall rank in its own mod's bucket = mean(its stat ranks) averaged with its price rank.
  Each stat: p = 0.5*q + 0.5*(own rank in that stat); SS6.3 value = the reference quantile at p**GAMMA, clamped
  to [P_LO, P_HI] (shield lower). The reference = non-Renaissance units of the human factions (REF_FACTIONS).
  - melee attack + charge (the melee weapon: pri for melee units, sec for missile units; missile units' melee is
    ranked against ALL infantry/cavalry with no q pull, so crossbowmen don't fight like Citadel Guard)
  - armour, defence skill, shield (0 shield stays 0)
  - morale
  - recruit price = reference cost at q (snapped to the mod's price tiers, max 1800); upkeep/custom cost scale with it
Missile attack: thrown weapons back to the source value; bows/crossbows/guns unchanged (already vanilla-scale 9-23).
Squad size, health, attributes, projectiles, models: untouched.

usage: python renaissance_rebalance.py [--apply]       (dry run writes renaissance_rebalance.md only)
Undo: copy data/_backup_ren_rebalance_2026-11-18/export_descr_unit.txt back.
Tsardoms-3.0 is no longer installed: its EDU is read from TSAR_EDU (extracted from Downloads/Tsardoms-3.0.15.rar).
"""
import os, re, sys, json, shutil, bisect, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE); MODS = os.path.join(os.path.dirname(os.path.dirname(SS)), "UnitLibrary")
EDU = os.path.join(SS, "data", "export_descr_unit.txt")
BK = os.path.join(SS, "data", "_backup_cw_power_2026-11-21", "ren")
TSAR_EDU = os.environ.get("TSAR_EDU", os.path.join(HERE, "_src_edu", "Tsardoms-3.0_export_descr_unit.txt"))
APPLY = "--apply" in sys.argv

REF_FACTIONS = {"dale", "rohan"}   # power pass 2026-11-22 (user): Renaissance units at Dale/Rohan level
PRICE_TIERS = [200, 300, 450, 750, 1200, 1800]

rd = lambda p: open(p, encoding="latin-1", errors="replace", newline="").read()


def blocks(text):
    out = {}
    for b in re.split(r"(?m)^(?=type\s)", text):  # raw: this EDU mixes CRLF and LF lines, keep them as they are
        if b.startswith("type"):
            out[b.split("\n", 1)[0].split(None, 1)[1].split(";")[0].strip()] = b
    return out


def field(b, k):
    m = re.search(r"(?m)^%s\s+([^\r\n]*)" % re.escape(k), b)
    return m.group(1).split(";")[0].strip() if m else None


nums = lambda s: [x.strip() for x in s.split(",")]


def is_missile(stat):
    v = nums(stat or "")
    return len(v) > 5 and v[5] in ("missile", "thrown", "siege_missile")


def profile(b):
    """-> dict of comparable stats or None for non-combat/odd units"""
    cat = field(b, "category")
    if cat not in ("infantry", "cavalry"):
        return None
    hp = field(b, "stat_health")
    if not hp or int(nums(hp)[0]) > 1:
        return None
    pri, sec = field(b, "stat_pri"), field(b, "stat_sec")
    melee = sec if is_missile(pri) else pri
    if not melee or nums(melee)[0] == "0":
        return None
    arm = nums(field(b, "stat_pri_armour"))
    try:
        return {"cat": (cat, is_missile(pri)), "gen": "general_unit" in (field(b, "attributes") or ""), "atk": int(nums(melee)[0]), "chg": int(nums(melee)[1]), "arm": int(arm[0]),
                "def": int(arm[1]), "shd": int(arm[2]), "mor": int(nums(field(b, "stat_mental"))[0]),
                "cost": int(nums(field(b, "stat_cost"))[1])}
    except (ValueError, IndexError, TypeError):
        return None


def pct(pop, v):
    lo, hi = bisect.bisect_left(pop, v), bisect.bisect_right(pop, v)
    return (lo + 0.5 * (hi - lo)) / len(pop)


def quant(pop, p):
    x = p * (len(pop) - 1); i = int(x); f = x - i
    return pop[i] if i + 1 >= len(pop) else pop[i] * (1 - f) + pop[i + 1] * f


def population(profs, cat, key, nonzero=False):
    """cat = (category, is_missile) bucket, or a bare category string for all units of that category.
    General bodyguards are left out of every population (they are looked up, never ranked against)."""
    ok = (lambda c: c == cat) if isinstance(cat, tuple) else (lambda c: c[0] == cat)
    return sorted(p[key] for p in profs if ok(p["cat"]) and not p["gen"] and (not nonzero or p[key] > 0))


# ---------- load ----------
ss_text = rd(EDU)
ss = blocks(ss_text)
src_paths = {"CRPFR": os.path.join(MODS, "CRPFR", "data", "export_descr_unit.txt"),
             "MEDM_1185": os.path.join(MODS, "MEDM_1185", "data", "export_descr_unit.txt"),
             "Tsardoms-3.0": TSAR_EDU}
src = {m: blocks(rd(p)) for m, p in src_paths.items()}
src_prof = {m: [p for p in map(profile, B.values()) if p] for m, B in src.items()}

ren = {n: b for n, b in ss.items() if (field(b, "dictionary") or "").startswith("ren_")}
ref = [p for n, b in ss.items() if n not in ren
       for p in [profile(b)] if p and REF_FACTIONS & {x.strip() for x in (field(b, "ownership") or "").split(",")}]

resolved = json.load(open(os.path.join(HERE, "renaissance_resolve.json"), encoding="utf-8"))
fold = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
by_disp = {fold(r["disp"]): r for r in resolved}

STATS = ("atk", "chg", "arm", "def", "shd", "mor")
P_LO, P_HI = 0.0, 1.0   # power pass: plain same-rank mapping onto Dale+Rohan (was 0.02, 0.85)   # the reference tail above ~85% is Fountain Guard / dwarf / bodyguard territory
P_HI_STAT = {}   # power pass (was {"shd": 0.72})
GAMMA = 1.0  # power pass (was 1.4)  # p**GAMMA: pulls the middle down (source mods are levy-heavy, so their regulars rank ~0.75), guards stay on top  # cavalry shields run to 44-56 at the top of the reference; ~28 = Knights of Minas Tirith


def stat_pct(mod, cat, key, v):
    nz = key == "shd"
    return None if nz and v == 0 else pct(population(src_prof[mod], cat, key, nz), v)


def quality(mod, cat, sp):
    """overall rank of a source unit inside its own mod + bucket: mean of its stat ranks, averaged with its price rank"""
    ps = [x for x in (stat_pct(mod, cat, k, sp[k]) for k in STATS) if x is not None]
    return 0.5 * (sum(ps) / len(ps)) + 0.5 * pct(population(src_prof[mod], cat, "cost"), sp["cost"])


def ref_value(cat, key, p):
    return int(round(quant(population(ref, cat, key, key == "shd"), min(P_HI_STAT.get(key, P_HI), max(P_LO, p ** GAMMA)))))


def snap_price(v):
    return min(PRICE_TIERS, key=lambda t: abs(t - v))


rows, new_text, missing = [], ss_text, []
for n, b in ren.items():
    r = by_disp.get(fold(n))
    sb = src[r["mod"]].get(r["type"]) if r else None
    sp = profile(sb) if sb else None
    if not sp:
        missing.append(n); continue
    mod, cat = r["mod"], sp["cat"]
    old = profile(b)
    q = quality(mod, cat, sp)
    new = {}
    for k in STATS:  # half the unit's overall quality, half its own rank in this stat (keeps its shape)
        if cat[1] and k in ("atk", "chg"):  # missile unit's melee: its own rank among ALL infantry/cavalry, no quality pull
            p = stat_pct(mod, cat[0], k, sp[k])
            new[k] = ref_value(cat[0], k, p); continue
        p = stat_pct(mod, cat, k, sp[k])
        new[k] = 0 if p is None else ref_value(cat, k, 0.5 * q + 0.5 * p)
    new["mor"] = max(2, new["mor"])
    new["cost"] = snap_price(ref_value(cat, "cost", q))
    new["q"] = q
    nb = b
    pri, sec = field(b, "stat_pri"), field(b, "stat_sec")
    mkey = "stat_sec" if is_missile(pri) else "stat_pri"
    mv = nums(field(b, mkey)); mv[0], mv[1] = str(new["atk"]), str(new["chg"])
    if is_missile(pri) and nums(pri)[5] == "thrown":  # javelins/bombs: back to source (the Skirmishers pair gave 16);
        pv = nums(pri); spv = nums(field(sb, "stat_pri")); pv[0] = spv[0]  # bows/crossbows/guns keep 9-ish/16-ish
        nb = re.sub(r"(?m)^stat_pri\s[^\r\n]*", lambda _: "stat_pri         " + ", ".join(pv), nb, count=1)
    nb = re.sub(r"(?m)^%s\s[^\r\n]*" % mkey, lambda _: f"{mkey:<17}" + ", ".join(mv), nb, count=1)
    av = nums(field(b, "stat_pri_armour")); av[0], av[1], av[2] = str(new["arm"]), str(new["def"]), str(new["shd"])
    nb = re.sub(r"(?m)^stat_pri_armour\s[^\r\n]*", lambda _: "stat_pri_armour  " + ", ".join(av), nb, count=1)
    me = nums(field(b, "stat_mental")); me[0] = str(new["mor"])
    nb = re.sub(r"(?m)^stat_mental\s[^\r\n]*", lambda _: "stat_mental      " + ", ".join(me), nb, count=1)
    cv = nums(field(b, "stat_cost")); new["cost"] = int(cv[1]); k = 1.0   # power pass: prices are not touched
    for i in (2, 5):  # upkeep, custom-battle cost
        cv[i] = str(max(1, int(round(int(cv[i]) * k))))
    nb = re.sub(r"(?m)^stat_cost\s[^\r\n]*", lambda _: "stat_cost        " + ", ".join(cv), nb, count=1)
    # replace in the CRLF original text
    assert new_text.count(b) == 1, n
    new_text = new_text.replace(b, nb)
    rows.append((n, mod, cat, sp, old, new))

# ---------- report ----------
f = lambda p: f"{p['atk']}/{p['chg']} | {p['arm']}/{p['def']}/{p['shd']} | {p['mor']} | {p['cost']}"
out = ["# Renaissance rebalance (percentile mapping), 2026-11-18", "",
       "Columns: melee atk/chg | armour/defence/shield | morale | price.",
       "Reference: Winged Swordsmen 21/19 | 18/4/0 | 18 | 300; Gondor Infantry 12/1 | 9/11/9 | 13 | 300; "
       "gondor light swordsmen 9/0 | 6/7/6 | 9 | 200; Fountain Guard 23/6 | 25/16/0 | 26 | 3000; "
       "Knights Minas Tirith 30/10 (lance) | 24/15/28 | 32 | 6000", "",
       "| unit | src | cat | q | source | before | after |", "|---|---|---|---|---|---|---|"]
for n, mod, cat, sp, old, new in sorted(rows, key=lambda x: (x[2], -x[5]["atk"] - x[5]["arm"] - x[5]["mor"])):
    out.append(f"| {n} | {mod[:5]} | {cat[0][:3]}{' msl' if cat[1] else ''} | {new["q"]:.2f} | {f(sp)} | {f(old)} | **{f(new)}** |")
if missing:
    out += ["", "Not mapped: " + ", ".join(missing)]
open(os.path.join(HERE, "renaissance_rebalance.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print(f"{len(rows)} units mapped, {len(missing)} missing: {missing}")
print(f"ref pop: inf {len(population(ref,'infantry','atk'))}, cav {len(population(ref,'cavalry','atk'))}")

if APPLY:
    os.makedirs(BK, exist_ok=True)
    bk = os.path.join(BK, "export_descr_unit.txt")
    if not os.path.exists(bk):
        shutil.copy2(EDU, bk)
    open(EDU, "w", encoding="latin-1", newline="").write(new_text)
    print("applied; backup:", bk)
