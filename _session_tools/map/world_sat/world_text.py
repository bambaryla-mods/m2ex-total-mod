"""Text side of the satellite world map (after world_regions.py): writes ws_stage/camp/*, ws_stage/base/descr_regions.txt,
descr_sounds_music_types.txt and ws_stage/names.txt. Reads only the frozen old files (ws_stage/old_*), so it can be re-run.
Every stored tile moves with its province: same offset from the town, nearest valid tile of that province."""
import os, sys, json, re, collections
HERE = os.path.dirname(os.path.abspath(__file__)); MOD = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(MOD, "_session_tools")]; os.chdir(MOD)
import numpy as np
from scipy import ndimage
import worldlib as wl
from worldlib import *
import new_provinces as N, proj as P, settlement_presets as SP, towns as TWN
ST = os.path.join(HERE, "ws_stage"); OB, OC, NB_, NC = (os.path.join(ST, d) + "/" for d in ("old_base", "old_camp", "base", "camp"))
os.makedirs(NC, exist_ok=True); rng = np.random.default_rng(11)
J = json.load(open(ST + "/places.json")); names, TW_, ports, prov_of = J["names"], J["towns"], J["ports"], J["prov_of"]
prov = np.load(ST + "/prov.npy").astype(int); H, W = prov.shape; idx = {n: i for i, n in enumerate(names)}
oreg, ohei = (wl.tga_read(OB + f)[0] for f in ("map_regions.tga", "map_heights.tga")); OH = oreg.shape[0]
hei, gro, fea, reg = (wl.tga_read(NB_ + f)[0] for f in ("map_heights.tga", "map_ground_types.tga", "map_features.tga", "map_regions.tga"))
me = np.load(ST + "/me_mask.npy"); sea = ((hei[..., 0] == 0) & (hei[..., 1] == 0))[1::2, 1::2]; g = gro[1::2, 1::2]
valid = ~sea & ~fea.any(-1) & ~is_(reg, SETTLE) & ~is_(reg, PORT) & (prov >= 0)
for c in IMPG + (SWAMP,):
    valid &= ~is_(g, c)
k = (oreg[..., 0].astype(int) << 16) | (oreg[..., 1].astype(int) << 8) | oreg[..., 2]
kk = lambda c: (c[0] << 16) | (c[1] << 8) | c[2]
old_col = {kk(TW_[n]["col"]): n for n in names if not TW_[n].get("new")}
import setts
_, oregs, opos = setts.load(OB); old_col.update({kk(c): v[1] for c, v in oregs.items()})
known = np.isin(k, list(old_col)); _, (iy, ix) = ndimage.distance_transform_edt(~known, return_indices=True)
town_at = {tuple(v): n for n, v in opos.items()}
MOVE = {  # factions whose home moved: old town -> new town
    "uruks": dict(Kjipuktuk="Ilheus", Patuxet="Pindorama", Stadacona="Tejuco", Hochelaga="Goitaca", Ossossane="Piratininga",
                  Onondaga="Vila_Rica", Manahatta="Guanabara", Werowocomoco="Kirimure"),
    "dominion": dict(Athabasca="Aonikenk", Tinde="Chonk"),
    "saurians": dict(Minneapolis="Tenochtitlan", Kansas_City="Iximche"),
    "deadelves": dict(Chihuahua="Pueblo_Bonito")}
used = set()
# faction moves (2026-12-18, faction_moves.py): a moved faction's characters go to its home towns (capital first, then in
# turn); a character of another faction standing on a town it lost goes to its nearest own town. A town tile takes one
# character; the next one stands beside it.
FM = N.MOVES or {"moved": [], "home": {}, "capital": {}, "owner": {}}
HOME = {f: [FM["capital"][f]] + [s for s in h if s != FM["capital"][f]] for f, h in FM["home"].items()}
_seat, town_taken = {}, set()


def move_to(fac, n):
    if fac in HOME:
        a = _seat.setdefault(fac, {})
        if n not in a:
            a[n] = HOME[fac][len(a) % len(HOME[fac])]
        return a[n]
    if fac and n in FM["owner"] and hold.get(n) != fac:
        mine = [q for q, o in hold.items() if o == fac]
        if mine:
            return min(mine, key=lambda q: (TW_[q]["x"] - TW_[n]["x"]) ** 2 + (TW_[q]["y"] - TW_[n]["y"]) ** 2)
    return n


def near_valid(i, x, y, rmax=60, free=True):
    for R in (4, 10, 25, rmax):
        ys, xs = np.mgrid[max(0, y - R):min(H, y + R + 1), max(0, x - R):min(W, x + R + 1)]; m = valid[ys, xs] & (prov[ys, xs] == i)
        if free:
            for ux, uy in used:
                if abs(ux - x) <= R and abs(uy - y) <= R:
                    m &= ~((xs == ux) & (ys == uy))
        if m.any():
            d = np.hypot(xs - x, ys - y); d[~m] = 1e9; q = np.unravel_index(d.argmin(), d.shape); return int(xs[q]), int(ys[q])
    raise AssertionError((names[i], x, y))


def remap(x, gy, fac=None, what=""):
    """old game tile -> new game tile"""
    y = OH - 1 - gy
    if not (0 <= y < OH and 0 <= x < oreg.shape[1]):
        return None
    n = town_at.get((x, y)); exact = n is not None or tuple(oreg[y, x]) == SETTLE; n = n or old_col[int(k[iy[y, x], ix[y, x]])]
    tgt = MOVE.get(fac, {}).get(n, n)
    if tgt in TWN.REMOVED:                       # a province dropped on 2026-12-18: its neighbour takes what stood there
        tgt = TWN.REMOVED[tgt]
    tgt = move_to(fac, tgt) if what in ("char", "spawn") else tgt     # spawn: campaign_script armies follow the faction moves
    if tgt in N.REMOVED or tgt not in idx:
        return None
    if tgt == n and me[y, x]:
        q = (x + P.MDX, y + P.MDY)
        if exact or valid[q[1], q[0]]:
            return q[0], H - 1 - q[1]
        q = near_valid(prov[q[1], q[0]] if prov[q[1], q[0]] >= 0 else idx[tgt], *q)
        used.add(q); return q[0], H - 1 - q[1]
    t = TW_[tgt]
    if n in TWN.REMOVED:
        q = near_valid(idx[tgt], t["x"] + (3 if exact else x - opos[n][0]), t["y"] + (3 if exact else y - opos[n][1])); used.add(q); return q[0], H - 1 - q[1]
    if exact and n in opos and not (what == "char" and tgt in town_taken):
        town_taken.add(tgt) if what == "char" else None
        return t["x"], H - 1 - t["y"]
    if exact and n in opos:                      # the town is taken: beside it
        q = near_valid(idx[tgt], t["x"], t["y"]); used.add(q); return q[0], H - 1 - q[1]
    ox, oy = opos[n]; q = near_valid(idx[tgt], t["x"] + x - ox, t["y"] + y - oy); used.add(q); return q[0], H - 1 - q[1]


rd = lambda p, e="latin-1": open(p, "rb").read().decode(e)
def wr(p, t, e="latin-1"): open(p, "wb").write(t.encode(e))


new_by = {e["sett"]: e for e in N.NEW}
log = collections.Counter()
# ------------------------------------------------------------------ descr_strat
t = rd(OC + "descr_strat.txt"); assert "\r\n" not in t
RH = "faction\trhudaur, balanced smith random\nai_label\t\trhudaur\ndead_until_resurrected\ndenari\t10000\ndenari_kings_purse\t5000\n"
if "rhudaur" in HOME:
    assert t.count(RH) == 1; t = t.replace(RH, RH.replace("dead_until_resurrected\n", "") + "@@rhudaur@@\n@@CHARS-rhudaur@@\n")
for f in ("numeriil", "sudmerigo"):                       # the two new realms: not in the frozen file (new_realms, 2026-12-18)
    if f in HOME and f"faction\t{f}," not in t:
        nm = re.search(r"(?ms)^nonplayable\n(.*?)^end", t); t = t[:nm.end(1)] + f"\t{f}\n" + t[nm.end(1):]
        t = t.replace("faction\tslave,", f"faction\t{f}, balanced smith random\nai_label\t\t{f}\ndenari\t10000\ndenari_kings_purse\t5000\n@@{f}@@\n@@CHARS-{f}@@\n\nfaction\tslave,", 1)
i = t.index(";;; WATCHTOWERS begin"); t = t[:i].rstrip("\n") + "\n"      # gen_watchtowers.py writes the block again
# settlements out of their sections
old_owner, blocks = {}, {}
fac = None; out = []; L = t.split("\n"); a = 0; seclast = {}
while a < len(L):
    m = re.match(r"faction\s+(\w+)\b", L[a])
    if m:
        fac = m.group(1)
    if re.match(r"settlement\b", L[a]) and fac:
        b, depth, seen = a + 1, 0, False
        while True:
            depth += L[b].count("{") - L[b].count("}"); seen |= "{" in L[b]; b += 1
            if seen and depth == 0:
                break
        blk = L[a:b]; p_ = next(re.search(r"region\s+(\S+)", x).group(1) for x in blk if re.match(r"\s*region\s", x))
        blocks[p_] = blk; old_owner[p_] = fac; out.append(f"@@{fac}@@") if fac not in seclast else None; seclast[fac] = 1; a = b; continue
    out.append(L[a]); a += 1
s2p = {n: prov_of[n] for n in names if n in prov_of}; p2s = {v: n for n, v in s2p.items()}; extra_p = [p_ for p_ in blocks if p_ not in p2s]
print("settlement blocks without a town on the map:", extra_p)
order = collections.defaultdict(list)
LV = {"village": 0, "town": 1, "large_town": 2, "city": 3, "large_city": 4, "huge_city": 5}
DOWN = {"Athabasca": "town", "Tinde": "village", "Minneapolis": "city"}


def block(p_, owner, castle, level, pop, has_port, creator):
    b = ["settlement castle" if castle else "settlement", "{", f"\tlevel {level}", f"\tregion {p_}", "", "\tyear_founded 0", f"\tpopulation {pop}", "\tplan_set default_set", f"\tfaction_creator {creator}"]
    for x in SP.presets(castle, level, owner, has_port):
        b += ["\tbuilding", "\t{", f"\t\ttype {x}", "\t}"]
    return b + ["}"]


def strip_port(b):
    o = []; q = 0
    while q < len(b):
        if b[q].strip() == "building":
            e = q
            while b[e].strip() != "}":
                e += 1
            if any(re.search(r"type\s+(castle_)?port\b", x) for x in b[q:e]):
                log["port buildings removed"] += 1; q = e + 1; continue
        o.append(b[q]); q += 1
    return o


hold = {n: N.OWNER.get(n, old_owner.get(s2p.get(n))) for n in names if n in s2p}; hold.update({e["sett"]: e["owner"] for e in N.NEW}); live = [(n, o) for n, o in hold.items() if o and o != "slave"]
def nearest(n):
    """the faction whose town is nearest (a rebel province's creator: whom it may revolt to)"""
    t = TW_[n]; return min(live, key=lambda q: (TW_[q[0]]["x"] - t["x"]) ** 2 + (TW_[q[0]]["y"] - t["y"]) ** 2)[1]
for p_, b in blocks.items():
    n = p2s.get(p_)
    if n is None:
        nm = next((v[1] for v in oregs.values() if v[0] == p_), None)
        if nm in N.REMOVED:
            log["removed"] += 1; continue
        order[old_owner[p_]].append(b); continue
    if n not in ports:
        b = strip_port(b)
    own = N.OWNER.get(n, old_owner[p_])
    if own != old_owner[p_]:
        lv = re.search(r"level\s+(\w+)", "\n".join(b)).group(1); lv = DOWN.get(n, lv); castle = "castle" in b[0]
        b = block(p_, own, castle, lv, SP.POP[lv], n in ports and lv != "village", own if own != "slave" else nearest(n)); log["changed owner"] += 1
    order[own].append(b)
first = {"saurians": "Tenochtitlan", "uruks": "Guanabara", "dominion": "Aonikenk"}
first.update(FM["capital"])
for e in N.NEW:
    b = block(e["prov"], e["owner"], e["kind"] == "castle", e["level"], SP.POP[e["level"]] + int(rng.integers(0, 250)), e["sett"] in ports and e["level"] != "village", e["owner"] if e["owner"] != "slave" else nearest(e["sett"]))
    if first.get(e["owner"]) == e["sett"]:
        order[e["owner"]].insert(0, b)
    else:
        order[e["owner"]].append(b)
for f, c in first.items():                       # the capital is the first settlement of its section
    hit = [i for i, b in enumerate(order[f]) if f"\tregion {c}_Province" in b or f"\tregion {s2p.get(c)}" in b]
    if hit:
        order[f].insert(0, order[f].pop(hit[0]))
res = []
for l in out:
    m = re.match(r"@@(\w+)@@$", l)
    if m:
        for b in order.pop(m.group(1), []):
            res += b
        continue
    res.append(l)
assert not order, list(order)
# characters and resources
fac = None; o2 = []; drop_comment = {f";{n}_Province" for n in N.REMOVED}; bad = []
for l in res:
    m = re.match(r"faction\s+(\w+)\b", l); fac = m.group(1) if m else fac
    if l.strip() in drop_comment:
        continue
    m = re.match(r"(resource\s+\w+,\s*)(\d+)(,\s*)(\d+)(.*)$", l)
    if m:
        q = remap(int(m.group(2)), int(m.group(4)))
        if q is None:
            log["resources dropped"] += 1; continue
        l = f"{m.group(1)}{q[0]}{m.group(3)}{q[1]}{m.group(5)}"; log["resources"] += 1
    elif l.startswith("character") and not l.startswith("character_record"):
        m = re.search(r"\bx\s+(\d+),\s*y\s+(\d+)", l)
        if m:
            q = remap(int(m.group(1)), int(m.group(2)), fac, "char")
            if q is None:
                bad.append(l); o2.append(l); continue
            l = l[:m.start()] + f"x {q[0]}, y {q[1]}" + l[m.end():]; log["characters"] += 1
    o2.append(l)
print("characters without a place:", bad)
last = max(i for i, l in enumerate(o2) if re.match(r"resource\s", l)); add = []
for e in N.NEW:
    T = TW_[e["sett"]]; i = idx[e["sett"]]; add += ["", f";{e['prov']}"]; e["res_tiles"] = []
    ys, xs = np.mgrid[max(0, T["y"] - 14):T["y"] + 15, max(0, T["x"] - 14):T["x"] + 15]; d = np.hypot(xs - T["x"], ys - T["y"])
    for r in e["res"]:
        ok = valid[ys, xs] & (prov[ys, xs] == i) & (d >= 3) & (d <= 12)
        for ux, uy in used:
            if abs(ux - T["x"]) < 20 and abs(uy - T["y"]) < 20:
                ok &= np.hypot(xs - ux, ys - uy) >= 3
        if not ok.any():
            print("no tile for", r, e["sett"]); continue
        q = np.argwhere(ok)[rng.integers(ok.sum())]; x, y = int(xs[tuple(q)]), int(ys[tuple(q)]); used.add((x, y)); add.append(f"resource\t{r},\t{x},\t{H - 1 - y}"); log["new resources"] += 1
o2[last + 1:last + 1] = add
COURTS = {  # faction -> bodyguard, rank and file, [(name, role, age, traits, units)], (wife, age, son): one man per home town, in turn
    "rhudaur": ("me_morholt_chosen", ["me_hillmen", "me_rhudaur_spearmen", "me_rhudaur_warriors", "me_angmarim_archers", "me_rhudaur_savages", "me_rhudaur_swordsmen"],
                [("Morholt", "leader, ", 48, "LoyaltyStarter 1 , Factionleader 1 , GoodCommander 2", 6), ("Drangu", "heir, ", 24, "LoyaltyStarter 1 , Factionheir 1 , GoodCommander 1", 4),
                 ("Hunvorn", "", 36, "LoyaltyStarter 1 , GoodCommander 1", 4)], ("Adela", 44, "Drangu")),
    "numeriil": ("num_lancers_bg", ["tw_sejm_levy_infantry", "num_mil_spearmen", "tw_sejm_levy_archers", "num_mil_halberdiers", "tw_sejm_levy_patrolmen", "num_mil_spearmen",
                                    "num_mil_crossbowmen", "tw_sejm_levy_infantry", "tw_sejm_levy_archers", "num_mil_light_cavalry"],
                 [("Bertram", "leader, ", 44, "LoyaltyStarter 1 , Factionleader 1 , GoodCommander 2", 10), ("Forthwin", "heir, ", 23, "LoyaltyStarter 1 , Factionheir 1 , GoodCommander 1", 5),
                  ("Athalward", "", 35, "LoyaltyStarter 1 , GoodCommander 1", 4)], ("Edith", 40, "Forthwin")),
    "sudmerigo": ("sud_knights_bg", ["tw_cascadian_legion_phalanx", "tw_cascadian_legion_swordsmen", "tw_cascadian_legion_archers", "sud_cas_halberdiers", "tw_cascadian_legion_cavalry",
                                     "tw_cascadian_legion_phalanx", "sud_cas_crossbowmen", "tw_cascadian_legion_swordsmen", "tw_cascadian_legion_archers", "sud_cas_light_cavalry"],
                  [("Alric", "leader, ", 46, "LoyaltyStarter 1 , Factionleader 1 , GoodCommander 2", 10), ("Cynefrid", "heir, ", 22, "LoyaltyStarter 1 , Factionheir 1 , GoodCommander 1", 5),
                   ("Bertwald", "", 33, "LoyaltyStarter 1 , GoodCommander 1", 4)], ("Cynwise", 41, "Cynefrid"))}
for f, (bg, rank, men, (wife, wage, son)) in COURTS.items():
    if f not in HOME:
        continue
    h = HOME[f]; C = []
    for k2, (nm, role, age, tr, nu) in enumerate(men):
        tn = TW_[h[k2 % len(h)]]
        C += [f"character\t{nm}, named character, male, {role}age {age}, x {tn['x']}, y {H - 1 - tn['y']} ", f"traits {tr}", "army"]
        C += [f"unit\t\t{u}\t\t\t\texp {1 if i == 0 else 0} armour 0 weapon_lvl 0" for i, u in enumerate([bg] + rank[:nu])] + [""]
    C += ["", f"character_record\t\t{wife}, \tfemale, age {wage}, alive, never_a_leader", "", f"relative \t{men[0][0]},\t{wife},\t{son},\tend", ""]
    i = o2.index(f"@@CHARS-{f}@@"); o2[i:i + 1] = C; log[f + " characters"] = len(men)
wr(NC + "descr_strat.txt", "\n".join(o2))
import contextlib, io, apply_attitudes as AA                    # standings and wars of every pair from attitudes.py (2026-12-18: the two new realms)
AA.P = NC + "descr_strat.txt"
with contextlib.redirect_stdout(io.StringIO()):
    s_ = AA.build()[0]
open(AA.P, "wb").write(s_.encode("latin-1"))
# duplicates on one tile
C = collections.Counter(re.findall(r"(?m)^character\s[^\n]*\bx (\d+), y (\d+)", "\n".join(o2))); print("shared character tiles:", [q for q, n in C.items() if n > 1])
# ------------------------------------------------------------------ campaign_script, events
t = rd(OC + "campaign_script.txt"); nl = "\r\n" if "\r\n" in t else "\n"; fac = None; o = []
used.clear(); same = {}
for l in t.split(nl):
    if not l.strip().startswith(";"):
        if l.startswith("monitor_event"):      # armies of one monitor can stand together: one tile each
            used.clear(); same = {}
        m = re.match(r"\s*faction\s+(\w+)", l); fac = m.group(1) if m else fac
        m = re.search(r"\bx\s+(\d+),\s*y\s+(\d+)", l)
        if m:
            k_ = len(o)                        # one entry per spawn line
            if k_ not in same:
                q = remap(int(m.group(1)), int(m.group(2)), fac, "spawn"); assert q, l
                if q in same.values():         # kept land comes back 1:1 and does not look at `used`
                    r_ = H - 1 - q[1]; used.add((q[0], r_)); q = near_valid(prov[r_, q[0]], q[0], r_); used.add(q); q = (q[0], H - 1 - q[1])
                same[k_] = q
                used.add((q[0], H - 1 - q[1]))
            q = same[k_]
            l = l[:m.start()] + f"x {q[0]}, y {q[1]}" + l[m.end():]; log["script positions"] += 1
        m = re.match(r"(\s*(?:console_command\s+)?reveal_tile\s+)(\d+)\s*,\s*(\d+)(.*)$", l)
        if m:
            q = remap(int(m.group(2)), int(m.group(3))); assert q, l
            l = f"{m.group(1)}{q[0]},{q[1]}{m.group(4)}"; log["reveal tiles"] += 1
    o.append(l)
wr(NC + "campaign_script.txt", nl.join(o))
t = rd(OC + "descr_events.txt")


def ev(m):
    q = remap(int(m.group(2)), int(m.group(3))); assert q, m.group(0); log["events"] += 1; return f"{m.group(1)}{q[0]}, {q[1]}"


wr(NC + "descr_events.txt", re.sub(r"(?m)^(\s*position\s+)(\d+)\s*,\s*(\d+)", ev, t))
# ------------------------------------------------------------------ descr_regions
TMPL = lambda e: e.get("tmpl") or {"saurians": "Culiacan", "forest": "Miami", "uruks": "Manahatta", "dominion": "Athabasca"}.get(e["owner"]) or dict((r[0], {"eneidain": "Veracruz", "orcish": "Miami"}.get(r[5], "Athabasca")) for r in N.REALMS)[e["realm"]]
t = rd(OB + "descr_regions.txt"); nl = "\r\n" if "\r\n" in t else "\n"; rp = {next(v[0] for v in oregs.values() if v[1] == n): n for n in N.REMOVED}
ent = lambda p_: re.search(rf"(?ms)^{re.escape(p_)}[ \t]*\r?$.*?(?=^\S|\Z)", t)
for p_ in rp:
    m = ent(p_); t = t[:m.start()] + t[m.end():]
for n in N.OWNER:
    m = ent(s2p[n]); ls = m.group(0).split(nl); li = 2 if ls[1].strip().startswith("legion") else 1; assert ls[li].strip() == n; ls[li + 1] = "\t" + (N.OWNER[n] if N.OWNER[n] != "slave" else nearest(n)); t = t[:m.start()] + nl.join(ls) + t[m.end():]
add = ""
for e in N.NEW:
    ls = ent(TMPL(e) + "_Province").group(0).rstrip("\r\n").split(nl); li = 2 if ls[1].strip().startswith("legion") else 1
    ls[0] = e["prov"]; ls[li] = "\t" + e["sett"]; ls[li + 1] = "\t" + (e["owner"] if e["owner"] != "slave" else nearest(e["sett"])); ls[li + 3] = "\t" + " ".join(map(str, TW_[e["sett"]]["col"])); 
    if e.get("tmpl"):                             # what belongs to the template's town alone stays there
        k2 = li + 4; ls[k2] = "\t" + ", ".join(q for q in (v.strip() for v in ls[k2].split(",")) if not re.fullmatch(r"wonder\d+|\w*chapter_house\w*|lore_\w+", q))
    add += nl.join(ls) + nl
t = t.rstrip("\r\n") + nl + add
# starting faiths (region_religions.py's rule; that tool does not know the horde factions, so only these provinces here)
FR = dict(re.findall(r"(?m)^faction\s+(\w+)(?:(?!^faction)[\s\S])*?^religion\s+(\w+)", rd("data/descr_sm_factions.txt").replace("\r", "")))
faith = {r[0]: r[5] for r in N.REALMS}; faith.update({e["realm"]: e["nat"] for e in N.NEW if e.get("nat")}); OCC = {"beastmen", "evil"}
for n, own, nat in [(e["sett"], e["owner"], e.get("nat") or faith[e["realm"]]) for e in N.NEW] + [(n, o, None) for n, o in N.OWNER.items()]:
    m = ent(n + "_Province"); r = re.search(r"religions\s*\{([^}]*)\}", m.group(0)); v = {a: int(b) for a, b in re.findall(r"(\w+)\s+(\d+)", r.group(1))}
    if nat is None:
        was = FR.get(old_owner[s2p[n]]); c = {a: b for a, b in v.items() if b and a not in ("heretic", was)}; nat = max(c, key=c.get) if c else was
    v = dict.fromkeys(v, 0)
    if own == "slave":
        v[nat], v["heretic"] = 90, 10
    else:
        h = FR[own]; hi, lo = (55, 40) if h in OCC else (85, 10); v["heretic"] = 5; v[h] += hi; v[nat] += lo
        if h == nat:
            v[h], v["heretic"] = 90, 10
    assert sum(v.values()) == 100, (n, v)
    t = t[:m.start() + r.start(1)] + " " + " ".join(f"{a} {b}" for a, b in v.items()) + " " + t[m.start() + r.end(1):]
wr(NB_ + "descr_regions.txt", t)
# ------------------------------------------------------------------ names, lookup, mercenaries, music
kill = set(rp) | set(N.REMOVED)
t = rd("data/text/imperial_campaign_regions_and_settlement_names.txt", "utf-16"); nl = "\r\n" if "\r\n" in t else "\n"; mine = kill | {e["prov"] for e in N.NEW} | {e["sett"] for e in N.NEW}
t = nl.join(l for l in t.split(nl) if not (re.match(r"\{([^}]+)\}", l) and re.match(r"\{([^}]+)\}", l).group(1) in mine)); an = "{Kastelholm}Kastelholm" + nl; i = t.index(an) + len(an)
t = t[:i] + "".join("{" + e["prov"] + "}" + e["disp"] + nl + "{" + e["sett"] + "}" + e["sett_disp"] + nl for e in N.NEW) + t[i:]
for n, (town, province) in TWN.RENAMED.items():   # other cities than the internal names say (2026-12-18)
    for key, v in ((n, town), (s2p.get(n, n + "_Province"), province)):
        t, c_ = re.subn(r"(?m)^(\{" + re.escape(key) + r"\})[^\r\n]*", lambda m: m.group(1) + v, t); assert c_ == 1, key
wr(ST + "/names.txt", t, "utf-16")
t = rd(OC + "descr_regions_and_settlement_name_lookup.txt"); nl = "\r\n" if "\r\n" in t else "\n"
t = nl.join(l for l in t.split(nl) if l.strip() not in kill).rstrip("\r\n") + nl + "".join(e["prov"] + nl + e["sett"] + nl for e in N.NEW); wr(NC + "descr_regions_and_settlement_name_lookup.txt", t)
for src, dst in ((OC + "descr_mercenaries.txt", NC + "descr_mercenaries.txt"), (OB + "descr_sounds_music_types.txt", NB_ + "descr_sounds_music_types.txt")):
    t = rd(src)
    if "music" in src and "numeriil" not in t:            # the two new realms play what Anduin Vale plays
        t, n = re.subn(r"(?m)^(factions [^\r\n]*\banduin)\b", r"\1 sudmerigo numeriil", t); assert n == 1, "music factions line"
    own_pool = set()
    if "mercenaries" in src:                              # a dropped province's own pool goes to a new one (merc_pool_data.nut: world_towns.py)
        for a_, b_ in TWN.POOLS.items():
            t, n = re.subn(rf"(?m)^(pool \w+__){a_}(_Province[ \t]*\r?\n\s*regions[ \t]+){a_}(?=_Province[ \t]*\r?$)", rf"\g<1>{b_}\g<2>{b_}", t); assert n == 1, a_; own_pool.add(b_)
    for p_ in rp:
        t = re.sub(rf"[ \t]+{re.escape(p_)}(?=[ \t\r\n])", "", t)
    by = collections.defaultdict(list); [by[TMPL(e) + "_Province"].append(e["prov"]) for e in N.NEW if e["sett"] not in own_pool]
    for d, ps in by.items():
        t, n = re.subn(rf"(?<![\w-]){re.escape(d)}(?![\w-])", d + " " + " ".join(ps), t); log[os.path.basename(src) + " " + d] = n
    assert not re.search(r"(?m)^\s*regions\s*$", t), "empty regions line in " + src; wr(dst, t)
# win conditions: a moved faction whose hold_regions was mostly its old home gets its new home instead (2026-12-18)
w = rd(OC + "descr_win_conditions.txt"); print("win conditions naming removed provinces:", [p_ for p_ in rp if p_ in w])
for f in ("numeriil", "sudmerigo"):                       # the two new realms
    if f in HOME and not re.search(rf"(?m)^{f}\s*$", w):
        n_ = "\r\n" if "\r\n" in w else "\n"; hr = " ".join(s2p.get(n, n + "_Province") for n in HOME[f])
        i = w.index("slave" + n_ + "hold_regions"); w = w[:i] + n_.join([f, f"hold_regions {hr} ", "take_regions 500", f"short_campaign hold_regions {hr} ", "take_regions 500", "", ""]) + w[i:]
wl_ = w.split("\n"); wf = None
for i, l in enumerate(wl_):
    m = re.match(r"(\w+)\s*$", l); wf = m.group(1) if m and not l.startswith(("hold_regions", "take_regions")) else wf
    m = re.match(r"((?:short_campaign\s+)?hold_regions)\s", l)          # the long and the short campaign's lists
    if m and wf in HOME:
        ps = l[m.end():].split()
        if sum(old_owner.get(q) == wf for q in ps) * 2 >= len(ps):
            wl_[i] = m.group(1) + " " + " ".join(s2p.get(n, n + "_Province") for n in HOME[wf]) + " " + ("\r" if l.endswith("\r") else "")
            log["win conditions moved home"] += 1
w = "\n".join(wl_); wr(NC + "descr_win_conditions.txt", w)
_dr = rd(NB_ + "descr_regions.txt"); _bad = [q for l in w.split("\n") if "hold_regions" in l for q in l.split("hold_regions", 1)[1].split() if not re.search(r"(?m)^" + q + r"\s*$", _dr)]
assert not _bad, ("win conditions name provinces the map does not have", _bad)
t = rd(NB_ + "descr_terrain.txt"); t = re.sub(r"(lattitude\s*\{\s*min\s+)-[\d.]+(\s+max\s+)[\d.]+", r"\g<1>-56.000\g<2>71.000", t); wr(NB_ + "descr_terrain.txt", t)
print(dict(log))
