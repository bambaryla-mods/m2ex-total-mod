"""Secondary castles' Keep (2026-11-26; docs/features/2026-11-26-secondary-castles-design.md 6.2).
usage: python castle_keep.py [--check | --apply]
STALE (2026-12-18), do not run: later tools edit the Keep in place. Since the outposts a Commonwealth castle also builds smiths,
towers and its own Keep levels (the walls), and artillery sits in the foundry only; a re-run would undo that. After ANY tool
that rewrites the building file run `python -m outposts --apply` last.

One EDB chain `castle_keep` (keep_motte keep_wooden keep_castle keep_fortress keep_citadel) that nobody can build;
ss63/castles.nut plants it in every castle and swaps its level in step with the castle. It carries EVERY castle recruit
line:
  - the Commonwealth's volunteers (today's cw_noschool lines, school gate dropped), pools growing with the level;
  - every regional (protectorate, prot_<nation>) line, MOVED off barracks / castle_barracks / equestrian / missiles /
    siege, each needing region_full; tier -> first keep level: militia keep_motte, prof keep_castle, elite keep_citadel;
    pools grow on the levels after that;
  - each other faction's castle garrison units (castle_data.nut), with the ESC_* gate its own lines have.
Every other chain (temples and this one excepted) gets `and not building_present_min_level castle_keep keep_motte` on
its level requirements, and the recruit / income lines of core_castle_building and the temples get it too, so a castle
builds only temples and recruits only from its Keep. Main towns never get a Keep, so nothing changes there.

Idempotent: the chain sits between ;### CASTLE KEEP markers and is replaced on re-run; the clause is added once. The
moved regional lines are kept in castle_keep_lines.json: a re-run takes regional lines still found outside the Keep
(e.g. after protectorate_build.py rewrote them) as the new source, else the stored ones.
Backup: data/_backup_castles_2026-11-26/ (made once). Images: tinted wooden_castle cards per culture.
"""
import json, os, re, shutil, sys

from PIL import Image, ImageEnhance, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
DATA = os.path.join(MOD, "data")
EDB = os.path.join(DATA, "export_descr_buildings.txt")
TXT = os.path.join(DATA, "text", "export_buildings.txt")
BACKUP = os.path.join(DATA, "_backup_castles_2026-11-26")
STORE = os.path.join(HERE, "castle_keep_lines.json")
CDATA = os.path.join(MOD, "script", "ss63", "castle_data.nut")
CULTURES = ["eastern_european", "northern_european", "southern_european", "middle_eastern", "greek"]
START = ";######################## CASTLE KEEP (castle_keep.py) ########################"
END = ";######################## END CASTLE KEEP ########################"
CHAIN = "castle_keep"
CLAUSE = "not building_present_min_level castle_keep keep_motte"
LEVELS = [  # level, name, short text, tint, brightness
    ("keep_motte", "Bailey Keep", "A palisaded mound and a hall: the castle's last ditch.", (120, 100, 70), 0.85),
    ("keep_wooden", "Timber Keep", "A timber keep over a wide bailey.", (130, 110, 80), 0.9),
    ("keep_castle", "Stone Keep", "A stone keep that the province's own soldiery calls home.", (140, 140, 140), 0.95),
    ("keep_fortress", "Fortress Keep", "Curtain walls and towers around the old keep.", (150, 150, 160), 1.0),
    ("keep_citadel", "Citadel Keep", "The province's citadel, seat of its best regiments.", (170, 160, 120), 1.05),
]
TIER_START = {"militia": 0, "prof": 2, "elite": 4, "royal": 4}   # royal: tier rebalance 2026-12-07 (tier_rebalance/edb.py)
SLOTS = [1, 2, 3, 4, 5]      # recruitment slots by keep level = core castle chain (founded castles have no core building)
SLOTS_CW = [4, 4, 5, 6, 9]   # the Commonwealth extra, as on core_castle_building
UPKEEP = [200, 300, 400, 600, 800]   # gold a turn the Commonwealth pays per castle, by keep level (2026-11-26)
REGIONAL_FROM = {"barracks", "castle_barracks", "equestrian", "missiles", "siege", "castle_siege", "professional_military"}
POOL = re.compile(r'^(\s*)recruit_pool\s+"([^"]+)"\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(\d+)\s+requires\s+(.*?)\s*$')


def rd(p):
    return open(p, encoding="latin-1", newline="").read()


def split_lines(s):
    return s.splitlines(keepends=True)


def body_eol(line):
    if line.endswith("\r\n"):
        return line[:-2], "\r\n"
    if line.endswith("\n"):
        return line[:-1], "\n"
    return line, ""


def chains(lines):
    """[(name, first index, last index)] of every `building X` block (by brace depth)."""
    out, i, n = [], 0, len(lines)
    while i < n:
        m = re.match(r"^building\s+(\S+)", lines[i])
        if not m:
            i += 1
            continue
        depth, j, opened = 0, i, False
        while j < n:
            depth += lines[j].count("{") - lines[j].count("}")
            if "{" in lines[j]:
                opened = True
            if opened and depth <= 0:
                break
            j += 1
        out.append((m.group(1), i, j))
        i = j + 1
    return out


def tier_of(cond):
    if "hidden_resource region_cap" in cond:
        return "elite"
    if "hidden_resource region_noncap" in cond:
        return "prof"
    return "militia"


def strip_gates(cond, gates):
    for g in gates:
        cond = re.sub(r"\s*and\s+hidden_resource " + g + r"\b", "", cond)
        cond = re.sub(r"\bhidden_resource " + g + r"\s+and\s+", "", cond)
    return cond.strip()


def castle_garrisons():
    t = open(CDATA, encoding="utf-8").read()
    g = t[t.index("garrison = {"):]
    return {m.group(1): re.findall(r'"([^"]+)"', m.group(2)) for m in re.finditer(r"(?m)^    ([a-z_]+) = \[([^\]]*)\]", g)}


def fnum(x):
    s = f"{x:.2f}".rstrip("0").rstrip(".")
    return s or "0"


def transform(edb):
    edb = re.sub(re.escape(START) + r".*?" + re.escape(END) + r"\r?\n?", "", edb, flags=re.S)
    lines = split_lines(edb)
    rep = {"moved": 0, "gated_levels": 0, "gated_caps": 0, "volunteer_src": 0}
    regional, volunteers, drop = [], {}, set()
    all_pools = []   # (chain, unit, cond)
    for name, a, b in chains(lines):
        levels = []
        for k in range(a, b + 1):
            m = re.match(r"^\s*levels\s+(.*)$", lines[k])
            if m:
                levels = m.group(1).split()
                break
        for k in range(a, b + 1):
            body, eol = body_eol(lines[k])
            pm = POOL.match(body)
            if pm:
                ind, unit, ini, rep_, mx, xp, cond = pm.groups()
                all_pools.append((name, unit, cond))
                if "hidden_resource prot_" in cond and name in REGIONAL_FROM:
                    regional.append(dict(unit=unit, ini=float(ini), gain=float(rep_), max=float(mx), xp=int(xp), cond=cond,
                                         tier=tier_of(cond), chain=name))
                    drop.add(k)
                    continue
                if "hidden_resource cw_noschool" in cond and "commonwealth" in cond:
                    rep["volunteer_src"] += 1
                    pri = 0 if name == "castle_barracks" else 1
                    if unit not in volunteers or pri < volunteers[unit][0]:
                        volunteers[unit] = (pri, dict(unit=unit, ini=float(ini), gain=float(rep_), max=float(mx), xp=int(xp),
                                                      cond=strip_gates(cond, ["cw_noschool"])))
                if (name == "core_castle_building" or name.startswith("temple_")) and CLAUSE not in cond:
                    lines[k] = f"{body} and {CLAUSE}{eol}"
                    rep["gated_caps"] += 1
                continue
            if name == CHAIN or name.startswith("temple_"):
                continue
            # a level header: "<level> [city|castle] requires ..." (or no requires) followed by "{"
            st = body.strip()
            first = st.split()[0] if st else ""
            if first in levels and not st.startswith("levels"):
                nxt = next((lines[j].strip() for j in range(k + 1, b + 1) if lines[j].strip()), "")
                if nxt == "{" and CLAUSE not in body:
                    lines[k] = (f"{body} and {CLAUSE}" if " requires " in f" {st} " else f"{body} requires {CLAUSE}") + eol
                    rep["gated_levels"] += 1
        if name == "core_castle_building":
            for k in range(a, b + 1):
                body, eol = body_eol(lines[k])
                if re.match(r"^\s*(income_bonus|trade_base_income_bonus)\b", body) and CLAUSE not in body:
                    lines[k] = (f"{body} and {CLAUSE}" if " requires " in body else f"{body} requires {CLAUSE}") + eol
                    rep["gated_caps"] += 1
    lines = [l for i, l in enumerate(lines) if i not in drop]
    rep["moved"] = len(regional)
    return "".join(lines), regional, [v for _p, v in sorted(volunteers.values(), key=lambda x: x[1]["unit"])], all_pools, rep


def regional_lines(regional):
    """unit -> its line from the lowest-tier / fewest-condition source, gates normalised."""
    best = {}
    for r in regional:
        key = r["unit"]
        score = (TIER_START[r["tier"]], r["cond"].count(" and "))
        if key not in best or score < best[key][0]:
            best[key] = (score, r)
    out = []
    for _k, (_s, r) in sorted(best.items()):
        cond = strip_gates(r["cond"], ["cw_mil", "region_cap", "region_noncap", "region_full"]) + " and hidden_resource region_full"
        out.append(dict(r, cond=cond))
    return out


def ai_lines(all_pools):
    out = []
    for f, units in sorted(castle_garrisons().items()):
        for u in dict.fromkeys(units):
            conds = [c for ch, un, c in all_pools if un == u and re.search(r"factions\s*\{[^}]*\b" + f + r"\b", c)]
            esc = ""
            if conds:
                c = min(conds, key=lambda c: len(re.findall(r"event_counter ESC_\w+", c)))
                esc = "".join(f" and event_counter {e} 1" for e in re.findall(r"event_counter (ESC_\w+) 1", c))
            out.append((f, u, esc))
    return out


def keep_block(regional, volunteers, ai):
    out = [START, "", f"building {CHAIN}", "{", "  levels " + " ".join(l[0] for l in LEVELS), "  {"]
    for L, (lvl, _n, _s, _t, _b) in enumerate(LEVELS):
        out.append(f"    {lvl} castle requires event_counter ss63_keep_never 1")
        out += ["    {", "      capability", "      {"]
        for v in volunteers:
            mx = v["max"] + L // 2
            out.append(f'        recruit_pool "{v["unit"]}"  {fnum(v["ini"])}   {fnum(v["gain"] + 0.05 * L)}   {fnum(mx)}  {v["xp"]}  requires {v["cond"]}')
        for r in regional:
            s = TIER_START[r["tier"]]
            if L < s:
                continue
            up = L - s
            out.append(f'        recruit_pool "{r["unit"]}"  {fnum(r["ini"])}   {fnum(r["gain"] + 0.05 * up)}   {fnum(r["max"] + up)}  {r["xp"]}  requires {r["cond"]}')
        for f, u, esc in ai:
            out.append(f'        recruit_pool "{u}"  1   {fnum(0.25 + 0.05 * L)}   {2 + L // 2}  0  requires factions {{ {f}, }}{esc}')
        # a burden, not a holding (user 2026-11-26): no tax for anyone; the Commonwealth pays upkeep by the keep's size.
        # Farm/trade/mining income is zeroed by castles.nut (stratMap.secondarySettlements multipliers).
        out.append(f"        recruitment_slots {SLOTS[L]} requires not event_counter freeze_recr_pool 1")
        out.append(f"        recruitment_slots {SLOTS_CW[L]} requires factions {{ commonwealth, }} and not event_counter freeze_recr_pool 1")
        out.append("        taxable_income_bonus bonus -100")
        out.append(f"        income_bonus bonus -{UPKEEP[L]} requires factions {{ commonwealth, }}")
        out += ["      }", "      material wooden", "      construction  1", "      cost  100", "      settlement_min village",
                "      upgrades", "      {"]
        if L + 1 < len(LEVELS):
            out.append(f"        {LEVELS[L + 1][0]}")
        out += ["      }", "    }"]
    out += ["  }", "  plugins", "  {", "  }", "}", "", END, ""]
    return "\n".join(out)


def text_lines():
    lines = ["{castle_keep_name}Castle Keep"]
    for lvl, name, short, _t, _b in LEVELS:
        desc = short + " Only temples can be raised beside it. It pays no taxes and costs its holder upkeep; it raises volunteers and, once the whole region is held, the region's regiments and the foreign legion seated there."
        for k in [lvl] + [f"{lvl}_{c}" for c in CULTURES]:
            lines += [f"{{{k}}}{name}", f"{{{k}_desc}}{desc}", f"{{{k}_desc_short}}{short}"]
    return lines


def tinted(path, tint, dark):
    im = Image.open(path).convert("RGBA")
    alpha = im.getchannel("A")
    rgb = im.convert("RGB")
    col = ImageOps.colorize(ImageOps.grayscale(rgb), black=(0, 0, 0), white=tuple(min(255, int(c * 2.0)) for c in tint), mid=tint)
    out = ImageEnhance.Brightness(Image.blend(rgb, col, 0.45)).enhance(dark).convert("RGBA")
    out.putalpha(alpha)
    return out


def images(apply):
    src_dir = os.path.join(DATA, "ui", "eastern_european", "buildings")
    n = 0
    for lvl, _n, _s, tint, dark in LEVELS:
        for sub, suffix, src in [("", "", "wooden_castle"), ("", "_constructed", "wooden_castle"), ("construction", "", "wooden_castle")]:
            p = os.path.join(src_dir, sub, f"#eastern_european_{src}.tga")
            if not os.path.exists(p):
                p = os.path.join(src_dir, f"#eastern_european_{src}.tga")
            im = tinted(p, tint, dark)
            for c in CULTURES:
                d = os.path.join(DATA, "ui", c, "buildings", sub)
                n += 1
                if apply:
                    os.makedirs(d, exist_ok=True)
                    im.save(os.path.join(d, f"#{c}_{lvl}{suffix}.tga"))
    return n


def main(mode):
    edb = rd(EDB)
    new, regional, volunteers, all_pools, rep = transform(edb)
    # merge: lines stored by an earlier run, plus any regional lines found outside the Keep now (a new nation added by
    # protectorate tooling); a unit found again replaces its stored lines
    old = json.load(open(STORE)) if os.path.exists(STORE) else []
    found_units = {r["unit"] for r in regional}
    stored = [r for r in old if r["unit"] not in found_units] + regional
    source = f"castle_keep_lines.json ({len(old)}) + EDB ({len(regional)})"
    reg = regional_lines(stored)
    ai = ai_lines(all_pools)
    block = keep_block(reg, volunteers, ai)
    new = new.rstrip() + "\n\n" + block
    left = [l for l in split_lines(new) if "hidden_resource prot_" in l and "recruit_pool" in l]
    in_keep = block.count("hidden_resource prot_")
    from collections import Counter
    tiers = Counter(r["tier"] for r in reg)
    print(f"regional lines taken from {source}: {len(stored)} -> {len(reg)} units {dict(tiers)}; volunteers {len(volunteers)} "
          f"({rep['volunteer_src']} source lines); AI lines {len(ai)}; gated levels +{rep['gated_levels']}, caps +{rep['gated_caps']}")
    print(f"prot lines outside the Keep: {len(left) - in_keep}; in the Keep: {in_keep}")
    bad = []
    if len(left) - in_keep != 0:
        bad.append("regional lines left outside the Keep")
    if not reg:
        bad.append("no regional lines")
    if len(volunteers) < 6:
        bad.append("volunteers missing")
    if mode != "--apply":
        print("CHECK", "FAIL " + "; ".join(bad) if bad else "OK", "(dry run)")
        return 1 if bad else 0
    if bad:
        print("refusing:", bad)
        return 1
    if not os.path.isdir(BACKUP):
        os.makedirs(BACKUP)
        shutil.copy2(EDB, BACKUP)
        shutil.copy2(TXT, BACKUP)
    if regional:
        json.dump(stored, open(STORE, "w"), indent=0)
    open(EDB, "w", encoding="latin-1", newline="").write(new)
    raw = open(TXT, "rb").read().decode("utf-16")
    keep = [ln for ln in raw.split("\r\n") if not re.match(r"\{(castle_keep_name|keep_(motte|wooden|castle|fortress|citadel))[}_]", ln)]
    while keep and keep[-1] == "":
        keep.pop()
    open(TXT, "wb").write(("\r\n".join(keep + text_lines()) + "\r\n").encode("utf-16"))
    print(f"images: {images(True)}; applied")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "--check"))
