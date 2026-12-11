"""Viewer-comment batch 3 (user's comments.json + marks, 2026-12-02 evening). Data side only; meshes (shields on the
back, shield swaps, new upgrade looks) come from comments_models3.py. Dry run by default; --apply writes.

  * DELETE the 65 units marked to delete + Serbian Archers (its ug1 look goes to Serbian Heavy Archers). Army slots get
    a same-role unit of the slot's faction; their regional lines leave castle_keep_lines.json (castle_keep.py re-run).
  * Tiers (user tags), ME factions (rhun, rhudaur = Angmar): each tagged unit's own chains get the tier's start level
    (barracks/castle_barracks militia 1, prof 2, elite 3, elite-st 4; missiles/equestrian 0/1/2/3), religion 20/35/65/80
    (Angmar's cavalry lines leave 'rhun' for 'angmari'), militia lose their ESC gate; stats scaled to the tier median
    of the faction when outside its band; "elite-st" = the faction's best of its kind x1.15 (user: elite, strongest).
  * Tiers, European protectorates: the unit's Keep lines (castle_keep_lines.json) are replaced by its nation's lines of
    the new tier; stats = Gondor's stat for its role at that tier (regional_batch.stats rule); name word Light/Medium/
    Heavy follows the tier. Renames per comment (weapon word, damage type follows the weapon).
  * Model orders per comment; Riders of the Westfold's 2nd look -> first look of Riddermark Cavalry.
  * Helm's Hammers -> Eriador's elite "Tharbad Hammerguard" (Tharbad Warhammers' lines, Eriador officers, prot_eriador).
  * gun_amroth_rifle -> "Polish-Gondor Rifles": Commonwealth professional, prot_gondor only (no Polonus lines).
Backup: SS6.3/_backup_comments3_2026-12-02 (+ created.txt). usage: python comments_batch3.py [--apply]
"""
import json
import os
import re
import shutil
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from adunaim_batch import (FILES, rd, blocks, get, set_line, set_officers, officers, models_of,  # noqa: E402
                           scale, D, CAMP, SS, parse, emit)
from ep_common import score, scale_to  # noqa: E402
from regional_batch import stats as rstats  # noqa: E402

BK = os.path.join(SS, "_backup_comments3_2026-12-02")
TK = os.path.join(os.path.dirname(SS), "Medieval2-GUI-Toolkit", "config")
STORE = os.path.join(HERE, "castle_keep_lines.json")
AUTO = "AUTO"

EXTRA_DELETE = ["Serbian Archers"]
AVOID = {"Beorning", "me_beorning_axemen"}
KEEP_SOLDIER = {"me_blackshield_halberds", "Albanian Heavy Swords"}     # the new first look's mount is doubtful

ME_TAGS = {
    "rhun": {
        "aum Rhun Cavalry": "prof", "aum Rhun Halberd": "prof", "aum Rhun Heavy Archer": "prof", "aum Rhun Inf Sword": "elite",
        "Balchoth Horde": "militia", "Dismounted Variags": "prof", "Easterling Archers": "militia",
        "Easterling Clansmen": "prof", "gun_rhun_arq": "prof", "gun_rhun_rifle": "elite", "Halberdiers": "prof",
        "Kataphracts": "elite", "me_claw_guard": "elite", "me_daruk_khazarn": "elite-st",
        "me_dragon_wrath_crossbowmen": "elite-st", "me_dragon_wrath_swiftblades": "elite",
        "me_dragons_wrath_guardians": "elite", "me_fang_guard": "prof", "me_kar_s_chosen": "elite",
        "me_khamuls_shadow_rangers": "prof", "me_khamuls_shadowguard": "prof", "me_khamuls_shadowknights": "elite",
        "me_kholad_emberguard": "elite", "me_loke_scion_rim": "elite", "me_rhalkhun_dragonpikes": "elite",
        "me_rhunnic_spears": "elite", "me_rhunnic_warriors": "prof", "me_thulkar_ironbound": "elite",
        "me_zaghur_hammerlance": "elite", "me_zarkhura_fangs": "elite", "Mounted Clanguard": "elite",
        "Rhunnic Crossbowmen": "prof", "Rhunnic Elite Archers": "prof", "Rhunnic Elite Infantry": "prof",
        "Rhunnic Flamethrower": "elite", "Rhunnic Pikemen": "prof", "Rhunnic Swordsmen": "prof",
        "Variag Lancers": "prof", "Variag Raiders": "militia",
    },
    "rhudaur": {
        "me_angmar_shadowguards": "elite-st", "me_angmar_shadowmaces": "elite", "me_angmar_shadowswords": "elite",
        "me_angmarim_archers": "elite", "me_angmarim_levies": "militia", "me_angmarim_pikes": "prof",
        "me_angmarim_warriors": "prof", "me_black_hammerguard_of_angmar": "elite",
        "me_black_pikeguard_of_angmar": "elite", "me_dreadguard": "elite", "me_guardians_of_carn_dum": "elite",
        "me_hillmen": "militia", "me_morholt_chosen": "elite", "me_rhudaur_huscarles": "prof",
        "me_rhudaur_savages": "militia", "me_rhudaur_spearmen": "prof", "me_rhudaur_swordsmen": "prof",
        "me_rhudaur_warriors": "prof", "me_witch_realm_inquisitors": "elite-st",
    },
}
ME_REL = {"rhun": "rhun", "rhudaur": "angmari", "eriador": "northmen"}
REL_N = {"militia": 20, "prof": 35, "elite": 65, "elite-st": 80}
TIER_ORDER = ["militia", "prof", "elite", "elite-st"]
START = {"barracks": [1, 2, 3, 4], "castle_barracks": [1, 2, 3, 4], "missiles": [0, 1, 2, 3], "equestrian": [0, 1, 2, 3]}
POOL = {"militia": (1, 0.11, 3), "prof": (1, 0.1, 2), "elite": (1, 0.08, 2), "elite-st": (1, 0.06, 1)}
KIND_CHAINS = {"inf": ["barracks", "castle_barracks"], "mis": ["missiles"], "cav": ["equestrian"]}
SKIP_CHAINS = {"castle_keep", "core_building", "core_castle_building"}

# European protectorate units: type -> (tier, display name)
CW_RETIER = {
    "Aragonese Light Crossbows": ("prof", "Aragonese Medium Crossbows"),
    "Aragonese Light Horse": ("prof", "Aragonese Medium Horse"),
    "Aragonese Light Swords": ("elite", "Aragonese Heavy Billmen"),
    "Austrian Light Two-Handers": ("elite", "Austrian Heavy Two-Handers"),
    "Bohemian Heavy Lancers": ("prof", "Bohemian Medium Lancers"),
    "Bohemian Light Spears": ("prof", "Bohemian Medium Spears"),
    "Bohemian Medium Horse": ("elite", "Bohemian Heavy Horse"),
    "Bohemian Medium Spears": ("militia", "Bohemian Light Spears"),
    "Danish Heavy Lancers": ("prof", "Danish Medium Lancers"),
    "French Heavy Crossbows": ("prof", "French Medium Crossbows"),
    "Khwarazmian Light Halberds": ("prof", "Khwarazmian Medium Halberds"),
    "Khwarazmian Medium Swords": ("elite", "Khwarazmian Heavy Great Axes"),
    "Romanian Heavy Archers": ("prof", "Romanian Medium Archers"),
    "Bavarian Medium Billmen": ("elite", "Bavarian Heavy Halberdiers"),
    "Bavarian Medium Swords": ("elite", "Bavarian Heavy Poleaxes"),
    "Papal Light Swords": ("prof", "Papal Medium Poleaxes"),
    "Norse Heavy Archers": ("militia", "Norse Light Archers"),
    "Papal Heavy Handgunners": ("militia", "Papal Light Handgunners"),
}
RENAME = {
    "Albanian Heavy Swords": "Albanian Heavy Infantry", "Almohadi Light Swords": "Almohadi Light Infantry",
    "Almohadi Mounted Archers": "Almohadi Mounted Skirmishers", "Bosnian Light Swords": "Bosnian Light Maces",
    "Hungarian Light Swords": "Hungarian Light Axemen", "Hungarian Medium Swords": "Hungarian Medium Spearmen",
    "Kievan Heavy Lancers": "Kievan Heavy Swords", "Kievan Heavy Swords": "Kievan Heavy Great Axes",
    "Lithuanian Light Swords": "Lithuanian Light Axes", "Neapolitan Medium Swords": "Neapolitan Medium Voulgiers",
    "Norse Medium Swords": "Norse Medium Polehammers", "Papal Medium Halberds": "Papal Medium Voulgiers",
    "Pskovian Light Swords": "Pskovian Light Axes", "Pskovian Medium Swords": "Pskovian Medium Great Axes",
    "gun_amroth_rifle": "Polish-Gondor Rifles", "me_helm_s_hammers": "Tharbad Hammerguard",
}
DMG = {  # type -> (damage type, sound) of stat_pri fields 7/8
    "Bosnian Light Swords": ("blunt", "mace"), "Hungarian Light Swords": ("slashing", "axe"),
    "Lithuanian Light Swords": ("slashing", "axe"), "Pskovian Light Swords": ("slashing", "axe"),
    "Hungarian Medium Swords": ("piercing", "spear"), "Kievan Heavy Lancers": ("piercing", "sword"),
    "Kievan Heavy Swords": ("slashing", "axe"), "Norse Medium Swords": ("blunt", "mace"),
    "Papal Light Swords": ("slashing", "axe"), "Bavarian Medium Swords": ("slashing", "axe"),
}
ORDER = {  # type -> (expected models now, new models, new levels or None)
    "Albanian Heavy Swords": (["rg_tsar_paramonai_pezoi_guards_albania", "rg_tsar_tosk_macemen_ug0_albania", "rg_tsar_tosk_macemen_ug1_albania"],
                              ["rg_tsar_tosk_macemen_ug1_albania", "rg_tsar_tosk_macemen_ug0_albania", "rg_tsar_paramonai_pezoi_guards_albania"], None),
    "aum Rohan Royal Horsearcher": (["aum_rohan_royal_horsearcher", "me_rohan_mounted_heavy_archers_upg", "me_fold_riders"],
                                    ["me_rohan_mounted_heavy_archers_upg", "me_fold_riders", "aum_rohan_royal_horsearcher"], None),
    "me_blackshield_halberds": (["me_wolfpike_upg1", "me_gundabad_halberd"], ["me_gundabad_halberd", "me_wolfpike_upg1"], None),
    "Rohan Axemen": (["rohan_axemens", "me_east_mark_axemen", "me_east_mark_axemen_upg2"],
                     ["me_east_mark_axemen", "rohan_axemens", "me_east_mark_axemen_upg2"], None),
    "rohirrim archers": (["rohirrim_archers", "me_rohirrim_archers", "me_helmingas"],
                         ["me_rohirrim_archers", "rohirrim_archers", "me_helmingas"], None),
    "me_swords_of_rath": (["me_morannon_sword", "me_swords_rath", "me_swords_rath_upg", "me_swords_rath_upg"],
                          ["me_swords_rath", "me_swords_rath_upg", "me_morannon_sword"], "2, 3, 14"),
    "aum Rohan Mounted Axemen": (["eorlingas", "aum_rohan_mounted_axemen", "aum_rohan_mounted_axemen"], ["eorlingas"], "0"),
    "me_riddermark_cavalry": (["me_rohan_mounted_axe", "me_rohan_mounted_axe"], ["aum_rohan_mounted_axemen", "me_rohan_mounted_axe"], "2, 3"),
    "Serbian Heavy Archers": (["prot_serbian_bowmen_teutonic_order", "prot_serbian_bowmen_teutonic_order"],
                              ["prot_serbian_bowmen_teutonic_order", "rg_tsar_serbian_bowmen_ug1_serbia"], None),
}
HELM = ("me_helm_s_hammers", "rohan", "eriador", "me_tharbad_warhammer", "prot_rohan", "prot_eriador")
RIFLE = ("gun_amroth_rifle", "gun_gondor_rifle", "prot_gondor")

notes, created = [], []
MISSILE_SKEL = re.compile(r"bow|crossbow|javelin|pilum|musket|sling|gun|arquebus|throw|pistol|archer|naptha|naphtha|dart|rifle")


def fits(block, old, new):
    """same rule as the toolkit's samefix._fits: may the soldier line (= skeleton) move from `old` to `new`?"""
    if old == new:
        return True
    if not old or not new:
        return False
    pf = [x.strip().lower() for x in get(block, "stat_pri").split(",")]
    missile = len(pf) > 2 and pf[2] not in ("no", "")
    needs_sec = get(block, "stat_sec").split(",")[0].strip() not in ("0", "")
    if ("hr_" in old[0]) != ("hr_" in new[0]) or bool(MISSILE_SKEL.search(new[0])) != missile:
        return False
    return bool(new[1]) or not needs_sec


def main(apply):
    text = {k: rd(k) for k in FILES}
    edu = text["edu"]
    old_edu = edu
    B0 = blocks(edu)
    marked = json.load(open(os.path.join(TK, "to_delete.json"), encoding="utf-8"))["to_delete"]
    DELETE = {m["type"]: AUTO for m in marked if m["source"] == "SS6.3"}
    for t in EXTRA_DELETE:
        DELETE[t] = AUTO
    ALL_TAGS = {t: (f, tr) for f, d in ME_TAGS.items() for t, tr in d.items()}

    def blk(t):
        s, e = blocks(edu)[t]
        return edu[s:e]

    def put(t, nb):
        nonlocal edu
        s, e = blocks(edu)[t]
        edu = edu[:s] + nb + edu[e:]

    def own(t):
        return [o.strip() for o in get(blk(t), "ownership").split(",") if o.strip()]

    need = set(DELETE) | set(ALL_TAGS) | set(CW_RETIER) | set(RENAME) | set(DMG) | set(ORDER) | {HELM[0], HELM[3], RIFLE[0], RIFLE[1]}
    miss = sorted(t for t in need if t not in B0)
    assert not miss, f"EDU types missing: {miss}"
    for t, (now, _n, _l) in ORDER.items():
        cur = [x.strip() for x in get(blk(t), "armour_ug_models").split(",") if x.strip()]
        assert [c.lower() for c in cur] == [n.lower() for n in now], f"{t}: models are {cur}, expected {now}"

    # ---------------- modeldb (Helm's look needs an Eriador texture row) ----------------
    mdb_t = text["mdb"]
    count, _c, entries = parse(mdb_t)
    E = {e["name"].lower(): e for e in entries}
    touched = set()
    for mdl in models_of(blk(HELM[0])):
        e = E[mdl.lower()]
        for key in ("tex", "att"):
            if not any(r[0] == HELM[2] for r in e[key]):
                src = next((r for r in e[key] if r[0] == HELM[1]), e[key][0])
                e[key].append((HELM[2],) + tuple(src[1:]))
                touched.add(mdl.lower())

    def skel(model):
        e = E.get(model.lower())
        return (e["mounts"][0]["pskel"].lower(), (e["mounts"][0]["sskel"] or "").lower()) if e else None

    # ---------------- EDU ----------------
    for t in DELETE:
        put(t, "")
    notes.append(f"EDU: deleted {len(DELETE)} units")
    for t, (_now, new, lv) in ORDER.items():
        b = blk(t)
        if lv:
            b = set_line(b, "armour_ug_levels", lv)
        n = len(get(b, "armour_ug_levels").replace(",", " ").split())
        new_full = (new + [new[-1]] * n)[:n]
        b = set_line(b, "armour_ug_models", ", ".join(new_full))
        sold = get(b, "soldier").split(",")[0].strip()
        if t not in KEEP_SOLDIER and sold.lower() != new[0].lower() and fits(b, skel(sold), skel(new[0])):
            b = re.sub(r"(?m)^(soldier[ \t]+)([^,\r\n]+)", lambda x: x.group(1) + new[0], b, count=1)
        put(t, b)
        notes.append(f"order: {t}: {get(b, 'armour_ug_models')} @ {get(b, 'armour_ug_levels')} (soldier {get(b, 'soldier').split(',')[0]})")
    for t, (dmg, snd) in DMG.items():
        b = blk(t)
        p = [x.strip() for x in get(b, "stat_pri").split(",")]
        p[7], p[8] = dmg, snd
        put(t, set_line(b, "stat_pri", ", ".join(p)))
    # Helm's Hammers -> Eriador
    b = blk(HELM[0])
    b = set_line(b, "ownership", ", ".join(dict.fromkeys(HELM[2] if o == HELM[1] else o for o in own(HELM[0]))))
    b = set_officers(b, officers(blk(HELM[3])))
    put(HELM[0], b)
    notes.append(f"move: {HELM[0]} -> {own(HELM[0])}, officers {officers(blk(HELM[0]))}")

    # ---------------- stats ----------------
    def stats_of(b):
        p, a, m = (get(b, k).split(",") for k in ("stat_pri", "stat_pri_armour", "stat_mental"))
        return {"atk": int(p[0]), "chg": int(p[1]), "arm": int(a[0]), "dfn": int(a[1]), "mor": int(m[0])}

    def put_stats(t, s, why, sec=None):
        b = blk(t)
        old_s = stats_of(b)
        p = [x.strip() for x in get(b, "stat_pri").split(",")]
        a = [x.strip() for x in get(b, "stat_pri_armour").split(",")]
        m = [x.strip() for x in get(b, "stat_mental").split(",")]
        p[0], p[1], a[0], a[1], m[0] = str(s["atk"]), str(s["chg"]), str(s["arm"]), str(s["dfn"]), str(s["mor"])
        b = set_line(b, "stat_pri", ", ".join(p))
        b = set_line(b, "stat_pri_armour", ", ".join(a))
        b = set_line(b, "stat_mental", ", ".join(m))
        if sec is not None:
            q = [x.strip() for x in get(b, "stat_sec").split(",")]
            q[0] = str(sec)
            b = set_line(b, "stat_sec", ", ".join(q))
        f = score(s) / max(1, score(old_s))
        b = set_line(b, "stat_cost", scale(get(b, "stat_cost"), [1, 2, 3, 4, 5, 7], f))
        put(t, b)
        notes.append(f"  stats {t} ({why}): {score(old_s)} -> {score(s)} {s}, cost x{f:.2f}")

    def kind(t):
        b = blk(t)
        if get(b, "category") == "cavalry":
            return "cav"
        return "mis" if get(b, "class") in ("missile", "skirmish") or get(b, "stat_pri").split(",")[2].strip() != "no" else "inf"

    # ---------------- EDB ----------------
    lines = text["edb"].splitlines(keepends=True)
    info, bld, lvl, levels_of = [], None, None, {}
    for ln in lines:
        mb = re.match(r"^building\s+(\w+)", ln)
        if mb:
            bld = mb.group(1)
        mlv = re.match(r"^\s*levels\s+(.*)$", ln)
        if mlv and bld and bld not in levels_of:
            levels_of[bld] = mlv.group(1).split()
        ml = re.match(r"^\s*(\w+)\s+(city|castle)\s+requires", ln)
        if ml:
            lvl = ml.group(1)
        mp = re.match(r'\s*recruit_pool\s+"([^"]+)"', ln)
        fm = re.search(r"factions\s*\{([^}]*)\}", ln) if mp else None
        info.append((bld, lvl, mp.group(1) if mp else None,
                     [f.strip() for f in fm.group(1).split(",") if f.strip()] if fm else []))

    insert_after, drop = {}, set()

    def first_line(chain, level, fac):
        cand = [i for i, (b_, l_, u, fs) in enumerate(info) if b_ == chain and l_ == level and u]
        mine = [i for i in cand if info[i][3] == [fac]]
        return (mine or cand or [None])[0]

    def retier_me(t, fac, tier):
        rel = ME_REL[fac]
        own_idx = [i for i, (b_, _l, u, fs) in enumerate(info) if u == t and fs == [fac]]
        chains = sorted({info[i][0] for i in own_idx if info[i][0] not in SKIP_CHAINS})
        if not chains:
            chains = KIND_CHAINS[kind(t)]
        tpl = next((lines[i] for i in own_idx if info[i][0] in chains), None)
        esc = sorted(set(re.findall(r"event_counter (ESC_\w+) 1", tpl or "")))
        extra = ""
        if tpl:
            mreq = re.search(r"requires (.*)$", tpl.rstrip("\r\n"))
            rest = re.sub(r"factions\s*\{[^}]*\}", "", mreq.group(1))
            rest = re.sub(r"region_religion \w+ \d+", "", rest)
            rest = re.sub(r"event_counter ESC_\w+ 1", "", rest)
            extra = " and ".join(x.strip() for x in rest.split(" and ") if x.strip())
        if tier == "militia":
            esc = []
        cond = f"factions {{ {fac}, }} and region_religion {rel} {REL_N[tier]}" + "".join(f" and event_counter {e} 1" for e in esc)
        if extra:
            cond += " and " + extra
        ini, gain, mx = POOL[tier]
        n_new = 0
        for ch in chains:
            for i in own_idx:
                if info[i][0] == ch:
                    drop.add(i)
            lv = levels_of.get(ch, [])
            if ch in START and not t.startswith("gun_"):       # guns keep their levels (gunpowder comes late)
                s = min(len(lv) - 1, START[ch][TIER_ORDER.index(tier)])
                use = lv[s:]
            else:
                use = list(dict.fromkeys(info[i][1] for i in own_idx if info[i][0] == ch))
            for k, level in enumerate(use):
                at = first_line(ch, level, fac)
                if at is None:
                    continue
                ind = re.match(r"^(\s*)", lines[at]).group(1)
                insert_after.setdefault(at, []).append(
                    f'{ind}recruit_pool "{t}"  {ini}   {round(gain + 0.005 * k, 4):g}   {mx}  {min(3, k)}  requires {cond}\n')
                n_new += 1
        return f"{t} {tier} ({rel} {REL_N[tier]}{', ' + '/'.join(esc) if esc else ''}): {len([i for i in own_idx if i in drop])} lines -> {n_new} in {chains}"

    for t, (fac, tier) in ALL_TAGS.items():
        notes.append("  retier " + retier_me(t, fac, tier))
    # Helm's Hammers: Tharbad Warhammers' Eriador lines (elite), Rohan lines dropped
    for i, (b_, _l, u, fs) in enumerate(info):
        if u == HELM[0] and fs == [HELM[1]]:
            drop.add(i)
        if u == HELM[3] and fs == [HELM[2]]:
            insert_after.setdefault(i, []).append(lines[i].replace(f'"{HELM[3]}"', f'"{HELM[0]}"'))
    # Polish-Gondor Rifles: no Polonus lines (regional prot_gondor lines come from the Keep store)
    pol = [i for i, (b_, _l, u, fs) in enumerate(info) if u == RIFLE[0] and fs == ["commonwealth"]]
    drop.update(pol)
    notes.append(f"{RIFLE[0]}: {len(pol)} Polonus lines dropped")
    out, ndel = [], 0
    for i, ln in enumerate(lines):
        u = info[i][2]
        if u in DELETE:
            ndel += 1
        elif i not in drop:
            out.append(ln)
        for nl_ in insert_after.get(i, []):
            out.append(nl_ if nl_.endswith("\n") else nl_ + "\n")
    eol = "\r\n" if "\r\n" in text["edb"] else "\n"
    text["edb"] = "".join(l if l.endswith(eol) else l.rstrip("\r\n") + eol for l in out)
    notes.append(f"EDB: {ndel} lines of deleted units dropped, {len(drop)} retiered lines dropped, "
                 f"{sum(len(v) for v in insert_after.values())} inserted")

    # ---------------- Keep store (regional lines) ----------------
    store = json.load(open(STORE))
    n0 = len(store)
    store = [r for r in store if r["unit"] not in DELETE]
    nat = lambda r: re.search(r"hidden_resource (prot_\w+)", r["cond"]).group(1)
    tier_of = {}
    for r in store:
        tier_of.setdefault(r["unit"], set()).add(r["tier"])
    cw_tier_now = {}
    for t, (tier, _disp) in CW_RETIER.items():
        mine = [r for r in store if r["unit"] == t]
        assert mine, f"{t}: no Keep lines"
        n = nat(mine[0])
        cw_tier_now[t] = mine[0]["tier"]
        tpls = [r for r in store if r["unit"] != t and r["tier"] == tier and nat(r) == n and r["unit"] not in CW_RETIER]
        if not tpls:      # the nation has no unit of that tier: another nation's, with this nation's resource
            tpls = [r for r in store if r["tier"] == tier and r["chain"] == mine[0]["chain"] and r["unit"] not in CW_RETIER
                    and r["unit"] not in DELETE]
        assert tpls, f"{t}: no {tier} template"
        same = [r for r in tpls if r["chain"] == mine[0]["chain"]] or tpls
        tu = same[0]["unit"]
        new = [dict(r, unit=t, cond=r["cond"].replace(nat(r), n)) for r in store if r["unit"] == tu]
        store = [r for r in store if r["unit"] != t] + new
        notes.append(f"  keep {t}: {cw_tier_now[t]} -> {tier} (lines of {tu}, {n})")
    # Helm's Hammers: prot_rohan elite -> prot_eriador elite; Polish-Gondor Rifles: prot_gondor professional
    for unit, tpl_unit, prot, tier in ((HELM[0], None, HELM[5], "elite"), (RIFLE[0], RIFLE[1], RIFLE[2], "prof")):
        tpls = [r for r in store if nat(r) == prot and r["tier"] == tier and (tpl_unit is None or r["unit"] == tpl_unit)]
        assert tpls, (unit, prot, tier)
        tu = tpls[0]["unit"]
        store = [r for r in store if r["unit"] != unit] + [dict(r, unit=unit) for r in store if r["unit"] == tu]
        notes.append(f"  keep {unit}: {prot} {tier} (lines of {tu})")
    notes.append(f"castle_keep_lines.json: {n0} -> {len(store)} lines")

    # CW retier stats: Gondor's stat for the role at the tier (regional_batch.stats), never above the class top
    rows = {r["type"]: r for r in rstats.read_rows(edu)}
    pools, top = rstats.gondor_pools(list(rows.values())), rstats.class_tops(list(rows.values()))
    for t, (tier, disp) in CW_RETIER.items():
        r = rows[t]
        role = rstats.name_role(disp, r)
        pool, q = pools[role], rstats.QUANT[tier]
        new = {k: max(0 if k == "chg" else 1, rstats._q([x[k] for x in pool], q)) for k in ("atk", "chg", "arm", "dfn", "mor")}
        sec = rstats._q([x["sec"] for x in pool if x["sec"] > 0], q) if r["sec"] > 0 else None
        for k in new:
            cap = top.get((r["cat"], r["cls"], k))
            if cap is not None:
                new[k] = min(new[k], cap)
        put_stats(t, new, f"{role} {tier}", sec)

    # ME tier stats
    edb_t = text["edb"]
    for fac, tags in ME_TAGS.items():
        def tier_u(t):
            if t in tags:
                return "elite" if tags[t] == "elite-st" else tags[t]
            rs = [int(x) for x in re.findall(r'recruit_pool\s+"' + re.escape(t) + r'"[^\r\n]*factions \{ ' + fac
                                             + r', \}[^\r\n]*region_religion \w+ (\d+)', edb_t)]
            return {20: "militia", 35: "prof", 50: "prof"}.get(min(rs), "elite") if rs else None
        units = [t for t in blocks(edu) if fac in [o.strip() for o in get(blk(t), "ownership").split(",")]
                 and get(blk(t), "category") in ("infantry", "cavalry") and "general_unit" not in get(blk(t), "attributes")]
        # tier targets from the faction's whole roster of that kind (the tags sometimes rank a strong unit low, so
        # medians of the tagged units would not be ordered): militia = lower fifth, prof = median, elite = top sixth
        snap = {t: score(stats_of(blk(t))) for t in units}
        allk = {}
        for t in units:
            if tags.get(t) != "elite-st":
                allk.setdefault(kind(t), []).append(score(stats_of(blk(t))))
        Q = {"militia": 0.2, "prof": 0.5, "elite": 0.85}
        med = {(k, tr): rstats._q(v, q) for k, v in allk.items() if len(v) >= 3 for tr, q in Q.items()}
        order = ["militia", "prof", "elite"]

        def tier_med(k, tr):
            if (k, tr) in med:
                return med[(k, tr)]
            return None             # fewer than 3 units of this kind: no reference, stats kept
        notes.append(f"{fac} tier targets: " + ", ".join(f"{k}/{tr} {round(v)}" for (k, tr), v in sorted(med.items())))
        for t, tr in tags.items():
            k, s = kind(t), stats_of(blk(t))
            if tr == "elite-st":
                best = max(snap[u] for u in units if kind(u) == k and tags.get(u) != "elite-st")
                put_stats(t, scale_to(s, round(best * 1.15)), f"{fac} best {k} x1.15")
                continue
            m = tier_med(k, tr)
            if m is None:
                continue
            i = order.index(tr)
            lo = (tier_med(k, order[i - 1]) + m) / 2 if i > 0 and tier_med(k, order[i - 1]) else 0
            hi = (tier_med(k, order[i + 1]) + m) / 2 if i < 2 and tier_med(k, order[i + 1]) else 10 ** 6
            if not (lo <= score(s) <= hi):
                put_stats(t, scale_to(s, round(m)), f"{tr} band {round(lo)}-{round(hi)}")
    text["edu"] = edu

    # modeldb text
    parts, pos = [], 0
    for e in sorted((x for x in entries if x["name"].lower() in touched), key=lambda x: x["span"][0]):
        parts += [mdb_t[pos:e["span"][0]], emit(e).rstrip("\r\n") + " "]
        pos = e["span"][1]
    body = "".join(parts) + mdb_t[pos:]
    c2, _, E2 = parse(body)
    assert c2 == count and len(E2) == len(entries)
    text["mdb"] = body
    notes.append(f"modeldb: {len(touched)} entries got an {HELM[2]} row")

    # ---------------- armies ----------------
    B = blocks(edu)
    recruit = {}
    for ln in text["edb"].splitlines():
        m = re.match(r'\s*recruit_pool\s+"([^"]+)".*factions\s*\{([^}]*)\}', ln)
        if m:
            for f in [x.strip() for x in m.group(2).split(",")]:
                recruit.setdefault(f, set()).add(m.group(1))
    for r in store:
        recruit.setdefault("commonwealth", set()).add(r["unit"])

    def bown(t):
        return [o.strip() for o in get(edu[B[t][0]:B[t][1]], "ownership").split(",")]

    def sc(b):
        return score({"atk": int(get(b, "stat_pri").split(",")[0]), "chg": int(get(b, "stat_pri").split(",")[1]),
                      "arm": int(get(b, "stat_pri_armour").split(",")[0]), "dfn": int(get(b, "stat_pri_armour").split(",")[1]),
                      "mor": int(get(b, "stat_mental").split(",")[0])})
    auto_cache, auto_log = {}, []

    def auto(fac, t):
        if (fac, t) in auto_cache:
            return auto_cache[(fac, t)]
        ob = old_edu[B0[t][0]:B0[t][1]]
        cat, cls, s0 = get(ob, "category"), get(ob, "class"), sc(ob)
        o_own = {o.strip() for o in get(ob, "ownership").split(",")} - {"slave", "merc", "commonwealth", fac}
        w = t.split()
        best_ = None
        for c in B:
            if c in AVOID or fac not in bown(c) or (fac != "slave" and c not in recruit.get(fac, set())):
                continue
            cb = edu[B[c][0]:B[c][1]]
            if get(cb, "category") != cat or "general_unit" in get(cb, "attributes"):
                continue
            try:
                # rebels: a unit of the same people first; then same class, nation word, weapon word, strength
                k = (fac == "slave" and not (o_own & set(bown(c))), c.split()[0] != w[0], get(cb, "class") != cls,
                     c.split()[-1] != w[-1], abs(sc(cb) - s0))
            except ValueError:
                continue
            if best_ is None or k < best_[0]:
                best_ = (k, c)
        auto_cache[(fac, t)] = best_[1] if best_ else None
        auto_log.append(f"{fac}: {t} -> {auto_cache[(fac, t)]}")
        return auto_cache[(fac, t)]

    def swap_for(fac, name):
        if fac is None:
            return None
        if name in DELETE:
            return auto(fac, name)
        if name == HELM[0] and fac == HELM[1]:
            return auto(fac, name)
        return None

    for k, fac_re in (("strat", r"^faction\s+(\w+)"), ("cs", r"^\s*faction\s+(\w+)")):
        res, fac, n = [], None, 0
        for ln in text[k].splitlines(keepends=True):
            mf = re.match(fac_re, ln)
            if mf:
                fac = mf.group(1).rstrip(",")
            mu = re.match(r"(\s*unit\s+)(.+?)(\s+exp\b.*)", ln, re.S)
            if mu:
                new = swap_for(fac, mu.group(2).strip())
                if new:
                    ln = mu.group(1) + new + mu.group(3)
                    n += 1
            res.append(ln)
        text[k] = "".join(res)
        notes.append(f"{k}: {n} unit slots swapped")
    label, cur = {}, None
    for l in open(os.path.join(D, "world", "maps", "base", "descr_regions.txt"), encoding="latin-1"):
        s = l.rstrip("\r\n")
        if not s.strip() or s.lstrip().startswith(";"):
            continue
        if not s[0].isspace():
            cur = s.strip()
        elif cur and cur not in label and not s.strip().startswith("legion:"):
            label[cur] = s.split(";")[0].strip()
    owner, fac = {}, None
    for l in text["strat"].splitlines():
        mf = re.match(r"^faction\s+(\w+)", l)
        if mf:
            fac = mf.group(1)
        mr = re.match(r"^\s+region\s+(\S+)", l)
        if mr and mr.group(1) in label:
            owner[label[mr.group(1)]] = fac
    g = json.loads(text["garrisons"])
    gn = 0
    for k2, v in g.items():
        if isinstance(v, list):
            nv = []
            for u in v:
                new = swap_for(owner.get(k2) or "slave", u)
                gn += bool(new)
                nv.append(new or u)
            g[k2] = nv
    text["garrisons"] = json.dumps(g, indent=1, ensure_ascii=False)
    notes.append(f"start_garrison_overrides: {gn} entries swapped")
    notes.append("auto replacements: " + "; ".join(auto_log))
    if any(x.endswith("-> None") for x in auto_log):
        print("\n".join(notes)); print("ABORT - no replacement found"); sys.exit(1)

    # ---------------- text ----------------
    t = text["txt"]
    nl = "\r\n" if "\r\n" in t else "\n"
    names = dict(RENAME)
    names.update({ty: d for ty, (_tr, d) in CW_RETIER.items()})
    ren = 0
    for ty, name in names.items():
        dic = get(edu[B[ty][0]:B[ty][1]], "dictionary").split(";")[0].strip()
        pat = re.compile(r"(?m)^(\{" + re.escape(dic) + r"\})([^\r\n]*)")
        if pat.search(t):
            t = pat.sub(lambda m: m.group(1) + name, t, count=1)
        else:
            t = t.rstrip("\r\n") + nl + "{" + dic + "}" + name + nl
        ren += 1
    text["txt"] = t
    notes.append(f"text: {ren} names set")

    # ---------------- cards (Helm's Hammers for Eriador) ----------------
    dic = get(edu[B[HELM[0]][0]:B[HELM[0]][1]], "dictionary").split(";")[0].strip()
    for info_ in (False, True):
        sub = "unit_info" if info_ else "units"
        fn = (dic + "_info.tga") if info_ else ("#" + dic + ".tga")
        dst = os.path.join(D, "ui", sub, HELM[2], fn)
        srcd = os.path.join(D, "ui", sub, HELM[1])
        src = next((os.path.join(srcd, f) for f in os.listdir(srcd) if f.lower() == fn.lower()), None)
        if src and not os.path.exists(dst):
            created.append((dst, open(src, "rb").read()))
    notes.append(f"cards: {len(created)} copied")

    # rebel unit lists + mercenaries: drop deleted units
    rebels_p = os.path.join(D, "descr_rebel_factions.txt")
    rebels_t = open(rebels_p, "rb").read().decode("latin-1")
    rl = rebels_t.splitlines(keepends=True)
    kept = [ln for ln in rl if not any(re.match(r"\s*unit\s+" + re.escape(d_) + r"\s*$", ln) for d_ in DELETE)]
    notes.append(f"descr_rebel_factions: {len(rl) - len(kept)} lines dropped")
    rebels_t = "".join(kept)

    # ---------------- gate ----------------
    merc_t = open(os.path.join(CAMP, "descr_mercenaries.txt"), encoding="latin-1").read()
    sm_t = open(os.path.join(D, "descr_sm_factions.txt"), encoding="latin-1").read()
    bad = []
    for d_ in DELETE:
        pat = re.compile(r"(?<![A-Za-z0-9_ ])" + re.escape(d_) + r"(?![A-Za-z0-9_])")
        for k in ("edb", "strat", "cs", "garrisons"):
            if pat.search(text[k]):
                bad.append((d_, k))
        for nm, tt in (("descr_mercenaries", merc_t), ("descr_sm_factions", sm_t)):
            if pat.search(tt):
                bad.append((d_, nm))
        if re.search(r"(?m)^\s*unit\s+" + re.escape(d_) + r"\s*$", rebels_t):
            bad.append((d_, "descr_rebel_factions"))
        if d_ in blocks(text["edu"]):
            bad.append((d_, "edu"))
        if any(r["unit"] == d_ for r in store):
            bad.append((d_, "keep store"))
    print("\n".join(notes))
    print(f"new files: {len(created)}")
    if bad:
        print("ABORT - deleted units still named:", bad)
        sys.exit(1)
    if not apply:
        print("dry run - nothing written")
        return
    os.makedirs(BK, exist_ok=True)
    for k, (p, enc) in FILES.items():
        dst = os.path.join(BK, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    for p in (rebels_p, STORE):
        if not os.path.exists(os.path.join(BK, os.path.basename(p))):
            shutil.copy2(p, os.path.join(BK, os.path.basename(p)))
    with open(os.path.join(BK, "created.txt"), "a", encoding="utf-8") as f:
        for p, data in created:
            assert not os.path.exists(p), f"would overwrite {p}"
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "wb").write(data)
            f.write(p + "\n")
    for k, (p, enc) in list(FILES.items()) + [("rebels", (rebels_p, "latin-1"))]:
        tmp = p + ".tmp"
        with open(tmp, "wb") as f:
            f.write((rebels_t if k == "rebels" else text[k]).encode(enc))
        os.replace(tmp, p)
    json.dump(store, open(STORE + ".tmp", "w"), indent=0)
    os.replace(STORE + ".tmp", STORE)
    print("written; backup in", BK)


if __name__ == "__main__":
    main("--apply" in sys.argv)
