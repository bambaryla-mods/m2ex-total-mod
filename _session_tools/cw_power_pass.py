"""Commonwealth power pass - unit stats (2026-11-22). Spec: docs/features/2026-11-21-cw-power-pass.md (Revision 2).
Calls made without the user: docs/features/2026-11-22-cw-power-pass-calls.md.

Tiers come from cw_tiers.py (never from price). Combined score S = melee attack + charge + armour + defence + morale
(missile units: the melee is stat_sec). Each unit is SHAPED to its target score: per stat 0.5 x its own share +
0.5 x its school's profile (shares of that school's ORIGINAL elites of the same kind), zero stats stay zero; shield =
target x the blended shield ratio (0 for units whose model has no shield). Hit points, men, attributes: untouched.

  volunteers   ORIGINAL militia average of the role (Wolentarze x 0.8); price 200 inf / 400 cav / 150 Wolentarze, 1 turn
  militia      Gondor's same-role professional (Pelswords 84, Pelspears 76, halberd 80, Gondor Archers 58, Rohirrim 76)
  prof         about Gondor's best: anchor x 100/84; price 1200
  elite        best of school+role -> min(max(best human x1.05, prof x1.18), Tanarukk best of the category x0.97),
               the rest keep their order (floor prof x1.10); price 3000 (Britonus Mounted Knights 4500, 3 turns)
  missile      bow 9/13/17 (range >= 190), crossbow 12/17/21, gun 14/20/26; Riflemen = best gun in the game + 3
  mixed        native mixed companies: average of their source units when more than 10% off (else kept)
  hell         same rank in Tanarukk's roster x 1.10 (own shape; locks, hardy, frighten kept)
Reads ORIGINAL stats from data/_backup_cw_power_2026-11-21/export_descr_unit.txt (pre-pass), so re-running is stable.
usage: python cw_power_pass.py [--apply]     (dry run writes cw_power_pass.md and runs the checks)
"""
import os, re, sys, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cw_tiers import TIERS, VOLUNTEERS, MIXED, MIXED_TIER_STATS, NEW_UNITS

SS = os.path.dirname(HERE)
EDU = os.path.join(SS, "data", "export_descr_unit.txt")
ORIG = os.path.join(SS, "data", "_backup_cw_power_2026-11-21", "export_descr_unit.txt")
TXT = os.path.join(SS, "data", "text", "export_units.txt")
APPLY = "--apply" in sys.argv

HUMANS = {"gondor", "rohan", "dale", "arnor", "eriador", "amroth", "adunaim", "harad", "rhun", "imperium"}
MID = {"sword": 84, "spear": 76, "halberd": 80, "bow": 58, "xbow": 58, "gun": 58, "cav": 76, "cav_missile": 76}
PROF = {k: round(v * 100 / 84) for k, v in MID.items()}
MISSILE = {"bow": (9, 13, 17), "xbow": (12, 17, 21), "gun": (14, 20, 26)}
TIX = {"militia": 0, "prof": 1, "elite": 2}
PRICE = {"prof": 1200, "elite": 3000}
SPECIAL_PRICE = {"Britonus Mounted Knights": (4500, 3)}
VOL_PRICE = {"Outlaw Infantry": 150}
# models whose shield was hidden or moved (build_cw_power_units.py) -> shield armour 0
NO_SHIELD = (NEW_UNITS - {"Order Spearmen", "Britonus Mounted Knights"}) | {"Luchniki"}
ROMANUS_DISCIPLINED = ("sword", "spear", "halberd")
HELL_CAPS = {"atk": 42, "chg": 36, "arm": 36, "dfs": 22}   # Tanarukk ceilings (Black Orc Destroyers 42 atk, Big Uns 36 chg, 34-36 armour, 20-22 def)


def blocks(text):
    idx = [m.start() for m in re.finditer(r"(?m)^type\s", text)]
    out = {}
    for i, s in enumerate(idx):
        e = idx[i + 1] if i + 1 < len(idx) else len(text)
        name = re.match(r"type\s+(.+?)[ \t]*\r?$", text[s:e], re.M).group(1).strip()
        out[name] = (s, e)
    return out


def field(b, k):
    m = re.search(rf"(?m)^{k}\s+([^\r\n;]*)", b)
    return m.group(1).strip() if m else None


def nums(s):
    return [x.strip() for x in s.split(",")]


class U:
    def __init__(self, name, b):
        self.name, self.b = name, b
        self.own = {x.strip() for x in (field(b, "ownership") or "").split(",")}
        self.cat, self.cls = field(b, "category"), field(b, "class")
        self.gen = "general_unit" in (field(b, "attributes") or "")
        self.pri, self.sec = nums(field(b, "stat_pri")), nums(field(b, "stat_sec"))
        self.arm = nums(field(b, "stat_pri_armour"))
        self.mental = nums(field(b, "stat_mental")); self.cost = nums(field(b, "stat_cost"))
        self.missile = self.pri[2] != "no"
        self.thrown = self.missile and self.pri[5] == "thrown"
        self.gunpowder = self.missile and self.pri[6] == "missile_gunpowder"
        m = self.sec if self.missile else self.pri
        self.s = dict(atk=int(m[0]), chg=int(m[1]), arm=int(self.arm[0]), dfs=int(self.arm[1]), mor=int(self.mental[0]))
        self.shd = int(self.arm[2])
        self.matk = int(self.pri[0]) if self.missile else 0
        self.rng = int(self.pri[3]) if self.missile else 0

    @property
    def score(self):
        return sum(self.s.values())

    def kind(self):   # generic role, for comparisons across factions
        if self.cat == "cavalry":
            return "cav_missile" if self.missile and not self.thrown else "cav"
        if self.missile and not self.thrown:
            return "gun" if self.gunpowder else ("xbow" if "bolt" in self.pri[2] else "bow")
        return "spear" if self.cls == "spearmen" else "sword"


def load(path):
    t = open(path, encoding="latin-1", newline="").read()
    B = blocks(t)
    U_ = {}
    for n, (s, e) in B.items():
        b = t[s:e]
        if field(b, "category") in ("infantry", "cavalry") and field(b, "stat_pri") and field(b, "stat_mental"):
            try:
                U_[n] = U(n, b)
            except (ValueError, IndexError):
                pass
    return t, B, U_


def gkind(role):
    return {"halberd": "sword"}.get(role, role)


def shape(u, target, prof=None, no_shield=False):
    """new {atk,chg,arm,dfs,mor}, shield: own shape blended 50/50 with the profile; zero stays zero"""
    own = u.s; tot = max(1, u.score)
    keys = [k for k in own if own[k] > 0]
    share = {}
    for k in keys:
        o = own[k] / tot
        share[k] = 0.5 * o + 0.5 * prof[k] if prof and prof.get(k, 0) > 0 else o
    z = sum(share.values())
    new = {k: 0 for k in own}
    for k in keys:
        new[k] = max(1, round(target * share[k] / z))
    if no_shield or u.shd == 0:
        shd = 0
    else:
        r = u.shd / tot
        if prof and prof.get("shd"):
            r = 0.5 * r + 0.5 * prof["shd"]
        shd = max(1, round(target * r))
    return new, shd


def main():
    text, B, now = load(EDU)
    _, _, orig = load(ORIG)
    base = {n: (orig.get(n) or now[n]) for n in now}          # original stats where they exist (new units: as built)
    raw = open(TXT, "rb").read(); txt = raw.decode("utf-16")
    shown = {a: b.strip() for a, b in re.findall(r"\{([^}]+)\}([^\r\n{]*)", txt)}
    disp = lambda n: shown.get(field(now[n].b, "dictionary") or "", n)

    # ---------- school profiles from ORIGINAL elites ----------
    def kind3(u):
        return "cav" if u.cat == "cavalry" else ("missile" if u.missile and not u.thrown else "melee")
    prof = {}
    for school in ("polonus", "britonus", "romanus", "burgher"):
        for k3 in ("melee", "missile", "cav"):
            us = [base[n] for n, (s, r, t) in TIERS.items() if s == school and t == "elite" and n in base and kind3(base[n]) == k3]
            us = us or [base[n] for n, (s, r, t) in TIERS.items() if s == school and n in base and kind3(base[n]) == k3]
            if not us:
                continue
            p = {k: st.mean(u.s[k] / max(1, u.score) for u in us) for k in ("atk", "chg", "arm", "dfs", "mor")}
            sh = [u.shd / max(1, u.score) for u in us if u.shd > 0]
            p["shd"] = st.mean(sh) if sh else 0
            prof[(school, k3)] = p

    # ---------- reference values ----------
    human_best, tan_best = {}, {}
    for u in now.values():
        if u.gen:
            continue
        if u.own & HUMANS and "commonwealth" not in u.own and not (field(u.b, "dictionary") or "").startswith("ren_"):
            human_best[u.kind()] = max(human_best.get(u.kind(), 0), u.score)
        if "tanarukk" in u.own:
            tan_best[u.cat] = max(tan_best.get(u.cat, 0), u.score)
    gun_best_other = max(u.matk for n, u in now.items() if u.kind() == "gun" and n != "Greystokes Rifles"
                         and not (n in TIERS and TIERS[n][2] == "prof"))

    plan = {}   # name -> dict(target, new, shd, matk, rng, disc, cost, turns, why)

    def put(n, target, why, prof_=None, tier=None, role=None):
        u = now[n] if n not in orig else base[n]
        new, shd = shape(u, target, prof_, n in NO_SHIELD)
        d = dict(target=target, new=new, shd=shd, why=why, tier=tier, role=role)
        if role in MISSILE and tier in TIX:
            d["matk"] = MISSILE[role][TIX[tier]]
            if role == "bow":
                d["rng"] = max(u.rng, 190)
        if n == "Greystokes Rifles":
            d["matk"] = gun_best_other + 3
        if TIERS.get(n, ("",))[0] == "romanus" and role in ROMANUS_DISCIPLINED:
            d["disc"] = "disciplined"
        plan[n] = d

    # ---------- tiers ----------
    for n, (school, role, tier) in TIERS.items():
        if n not in now:
            continue
        u = base[n]
        k3 = kind3(u); pr = prof.get((school, k3))
        if n in MIXED and n not in MIXED_TIER_STATS:
            continue                                  # mixed rule below
        if tier == "militia":
            t = min(max(MID[role], u.score), round(PROF[role] * 0.95))
            put(n, t, f"militia ~ {MID[role]}", pr, tier, role)
        elif tier == "prof":
            same = [base[m].score for m, (s2, r2, t2) in TIERS.items() if s2 == school and r2 == role and t2 == "prof" and m in base]
            rel = min(1.08, max(0.92, u.score / st.median(same))) if same else 1.0
            put(n, round(PROF[role] * rel), f"prof ~ {PROF[role]}", pr, tier, role)
    for school in ("polonus", "britonus", "romanus", "burgher"):
        for role in set(r for (s, r, t) in TIERS.values() if s == school and t == "elite"):
            els = [m for m, (s2, r2, t2) in TIERS.items() if s2 == school and r2 == role and t2 == "elite" and m in now]
            cat = now[els[0]].cat
            H = human_best.get(gkind(role), 0)
            best_t = min(max(round(H * 1.05), round(PROF[role] * 1.18)), round(tan_best[cat] * 0.97))
            top = max(base[m].score for m in els)
            prof_best = max([sum(plan[m]["new"].values()) for m, (s2, r2, t2) in TIERS.items()
                             if s2 == school and r2 == role and t2 == "prof" and m in plan] or [0])
            floor = max(round(PROF[role] * 1.10), round(prof_best * 1.06) + 1)   # +1: shape() rounding
            for m in els:
                t = min(best_t, max(round(base[m].score * best_t / top), floor))
                put(m, t, f"elite (H{H} T{tan_best[cat]} -> top {best_t})", prof.get((school, kind3(base[m]))), "elite", role)

    # ---------- volunteers ----------
    mil_avg = {}
    for role in set(VOLUNTEERS.values()):
        sc = [base[m].score for m, (s, r, t) in TIERS.items() if t == "militia" and r == role and m in orig]
        if not sc and role == "spear":
            sc = [base[m].score for m, (s, r, t) in TIERS.items() if t == "militia" and r == "halberd" and m in orig]
        mil_avg[role] = round(st.mean(sc))
    for n, role in VOLUNTEERS.items():
        t = round(mil_avg[role] * (0.8 if n == "Outlaw Infantry" else 1.0))
        put(n, t, f"volunteer ~ old militia {mil_avg[role]}", None, "volunteer", role)
        u = base[n]
        cav = now[n].cat == "cavalry"
        plan[n]["cost"] = VOL_PRICE.get(n, 400 if cav else 200); plan[n]["turns"] = 1
        if u.missile and not u.thrown:
            mils = [base[m].matk for m, (s, r, tt) in TIERS.items() if tt == "militia" and r == role and m in orig]
            if mils:
                plan[n]["matk"] = min(u.matk, round(st.mean(mils)))

    # ---------- mixed native companies: source level ----------
    names_to_type = {}
    for n, u in now.items():
        names_to_type.setdefault(disp(n), n)
    mixed_report = []
    for n, u in now.items():
        if u.own != {"commonwealth"} and u.own != {"commonwealth", "slave"}:
            continue
        if not re.search(r"Mix|Company|Bandolets", n) and not n.startswith(("Dunedain", "Elven", "Northmen")):
            continue
        if n in MIXED_TIER_STATS or n in plan:
            continue
        d = field(u.b, "dictionary") or ""
        short = shown.get(d + "_descr_short", "")
        if ":" not in short:
            continue
        src = [names_to_type.get(x.strip().rstrip(".")) for x in short.split(":", 1)[1].split(",")]
        src = [s for s in src if s and s in now and s != n]
        if not src:
            mixed_report.append((n, "-", u.score, None, "no source resolved")); continue
        avg = round(st.mean(now[s].score for s in src))
        if abs(base[n].score - avg) > 0.10 * avg:
            put(n, avg, f"mixed -> sources {avg}", None, "mixed", None)
            mixed_report.append((n, ", ".join(src), base[n].score, avg, "fixed"))
        else:
            mixed_report.append((n, ", ".join(src), base[n].score, avg, "kept"))

    # ---------- hell ----------
    tan = sorted(u.score for u in now.values() if "tanarukk" in u.own and not u.gen)
    hell = sorted((n for n, u in now.items() if "hell" in u.own), key=lambda n: base[n].score)

    def quant(pop, p):
        x = p * (len(pop) - 1); i = int(x); f = x - i
        return pop[i] if i + 1 >= len(pop) else pop[i] * (1 - f) + pop[i + 1] * f
    for k, n in enumerate(hell):
        p = k / max(1, len(hell) - 1)
        put(n, round(quant(tan, p) * 1.10), "hell = tanarukk rank x1.1", None, "hell", None)
        # review 2026-11-22: Hell keeps its own (already high) morale; the gain goes into attack/charge/armour/defence,
        # each capped at the game's ceilings (Tanarukk-level), overflow redistributed; shield at most doubled
        u = base[n]; mor = u.s["mor"]; d = plan[n]
        caps = HELL_CAPS
        rest = {k: v for k, v in u.s.items() if k != "mor"}
        need = max(sum(rest.values()), d["target"] - mor)
        new = {k: 0 for k in rest}
        live = [k for k in rest if rest[k] > 0]
        for _ in range(6):
            room = [k for k in live if new[k] < caps[k]]
            left = need - sum(new.values())
            if left <= 0 or not room:
                break
            w = sum(rest[k] for k in room)
            for k in room:
                new[k] = min(caps[k], new[k] + left * rest[k] / w)
        d["new"] = {k: (max(1, round(v)) if rest[k] > 0 else 0) for k, v in new.items()}
        d["new"] = {k: max(rest[k], v) for k, v in d["new"].items()}      # never below the original
        d["new"]["mor"] = mor
        if u.shd:
            d["shd"] = min(u.shd * 2, max(u.shd, round(u.shd * sum(d["new"].values()) / max(1, u.score))))
        d["why"] += " (own morale kept, capped stats)"

    # ---------- prices ----------
    for n, d in plan.items():
        if d["tier"] in PRICE:
            d["cost"] = PRICE[d["tier"]]
        if n in SPECIAL_PRICE:
            d["cost"], d["turns"] = SPECIAL_PRICE[n]

    # ---------- write ----------
    new_text = text
    for n, d in sorted(plan.items(), key=lambda x: -B[x[0]][0]):    # back to front keeps offsets valid
        s, e = B[n]; b = text[s:e]; u = now[n]
        mk = "stat_sec" if u.missile else "stat_pri"
        mv = nums(field(b, mk)); mv[0], mv[1] = str(d["new"]["atk"]), str(d["new"]["chg"])
        b = re.sub(rf"(?m)^{mk}\s[^\r\n]*", lambda x: f"{mk:<17}" + ", ".join(mv), b, count=1)
        if "matk" in d or "rng" in d:
            pv = nums(field(b, "stat_pri"))
            if "matk" in d:
                pv[0] = str(d["matk"])
            if "rng" in d:
                pv[3] = str(d["rng"])
            b = re.sub(r"(?m)^stat_pri\s[^\r\n]*", lambda x: "stat_pri         " + ", ".join(pv), b, count=1)
        av = nums(field(b, "stat_pri_armour")); av[0], av[1], av[2] = str(d["new"]["arm"]), str(d["new"]["dfs"]), str(d["shd"])
        b = re.sub(r"(?m)^stat_pri_armour\s[^\r\n]*", lambda x: "stat_pri_armour  " + ", ".join(av), b, count=1)
        me = nums(field(b, "stat_mental")); me[0] = str(d["new"]["mor"])
        if d.get("disc"):
            me[1] = d["disc"]
        b = re.sub(r"(?m)^stat_mental\s[^\r\n;]*", lambda x: "stat_mental      " + ", ".join(me), b, count=1)
        if "cost" in d or "turns" in d:
            cv = nums(field(b, "stat_cost"))
            if "cost" in d:
                k = d["cost"] / max(1, int(cv[1])); cv[1] = str(d["cost"])
                for i in (2, 5):
                    cv[i] = str(max(1, round(int(cv[i]) * k)))
            if "turns" in d:
                cv[0] = str(d["turns"])
            b = re.sub(r"(?m)^stat_cost\s[^\r\n]*", lambda x: "stat_cost        " + ", ".join(cv), b, count=1)
        new_text = new_text[:s] + b + new_text[e:]

    # ---------- checks (the plan's tests) ----------
    sc = lambda n: sum(plan[n]["new"].values()) if n in plan else now[n].score
    errs = []
    for n in ("British Swordsmen of Empire", "Roman Swordsmen of Empire", "Polish Swordsmen of Empire"):
        if abs(sc(n) - 84) > 4: errs.append(f"mid not on par: {n} {sc(n)}")
    for n, (s, r, t) in TIERS.items():
        if t != "elite" or n not in plan: continue
        if sc(n) >= tan_best[now[n].cat]: errs.append(f"elite >= tanarukk: {n} {sc(n)}")
        best_prof = max([sc(m) for m, (s2, r2, t2) in TIERS.items() if s2 == s and r2 == r and t2 == "prof" and m in plan] or [0])
        if sc(n) < best_prof * 1.05: errs.append(f"elite not above prof: {n} {sc(n)} vs {best_prof}")
    for n, role in VOLUNTEERS.items():
        mids = [sc(m) for m, (s, r, t) in TIERS.items() if t == "militia" and r == role and m in plan]
        if mids and sc(n) >= min(mids): errs.append(f"volunteer not below militia: {n} {sc(n)} vs {min(mids)}")
    if sc("Outlaw Infantry") >= sc("carlsson inf"):
        errs.append("Wolentarze not below Volunteer Infantry")
    if "lock_morale" not in field(blocks(new_text) and new_text[blocks(new_text)["Hell Bloodletters"][0]:blocks(new_text)["Hell Bloodletters"][1]], "stat_mental"):
        errs.append("Bloodletters lost lock_morale")
    hell_top = sorted((sc(n) for n in hell), reverse=True)[:5]
    rifle = plan.get("Greystokes Rifles", {}).get("matk")

    # ---------- report ----------
    out = ["# Commonwealth power pass (generated by cw_power_pass.py)", "",
           f"Elite reference: best human score per role {human_best}; Tanarukk best per category {tan_best}.",
           f"Riflemen missile attack {rifle} (best other gun {gun_best_other}). Hell top-5 mean {st.mean(hell_top):.0f}.",
           "Columns: melee atk/chg | armour/defence/shield | morale | score | missile | price.", ""]
    fmt = lambda u: f"{u.s['atk']}/{u.s['chg']} | {u.s['arm']}/{u.s['dfs']}/{u.shd} | {u.s['mor']} | {u.score}"
    for tier in ("volunteer", "militia", "prof", "elite", "mixed", "hell"):
        rows = [(n, d) for n, d in plan.items() if d["tier"] == tier]
        if not rows: continue
        out += [f"## {tier} ({len(rows)})", "", "| unit | shown | school | role | rule | before | after |", "|---|---|---|---|---|---|---|"]
        for n, d in sorted(rows, key=lambda x: (TIERS.get(x[0], ("",))[0], x[1]["role"] or "", -x[1]["target"])):
            u = base[n]; nw = d["new"]
            after = f"{nw['atk']}/{nw['chg']} | {nw['arm']}/{nw['dfs']}/{d['shd']} | {nw['mor']} | {sum(nw.values())}"
            extra = (f" | m{d['matk']}" if "matk" in d else "") + (f" r{d['rng']}" if "rng" in d else "") + (f" | ${d['cost']}" if "cost" in d else "")
            out.append(f"| {n} | {disp(n)} | {TIERS.get(n, ('-',))[0]} | {d['role'] or '-'} | {d['why']} | {fmt(u)}"
                       f"{f' | m{u.matk}' if u.missile else ''} | **{after}{extra}** |")
        out.append("")
    out += ["## mixed audit", "", "| unit | sources | score | source avg | result |", "|---|---|---|---|---|"]
    out += [f"| {a} | {b_} | {c} | {d_} | {e} |" for a, b_, c, d_, e in mixed_report]
    out += ["", "## checks", ""] + ([f"- FAIL {e}" for e in errs] or ["- all passed"])
    open(os.path.join(HERE, "cw_power_pass.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"{len(plan)} units planned; checks: {'all passed' if not errs else len(errs)} ; report cw_power_pass.md")
    for e in errs[:30]:
        print("  FAIL", e)
    if APPLY:
        assert len(blocks(new_text)) == len(B)
        open(EDU, "w", encoding="latin-1", newline="").write(new_text)
        print("applied")


if __name__ == "__main__":
    main()
