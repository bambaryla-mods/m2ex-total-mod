"""Legion lines: the schools' specificity (user 2026-12-02: "did you add the specificity of the given school?").
Uses the CW power pass's approved school profiles (docs/features/2026-11-21-cw-power-pass.md: Romanus heavy armour and
shield + disciplined, Polonus attack/charge/morale, Britonus most attack + weakest shield + biggest units, Burgher
balanced with the best defence). Each legion unit keeps its tier's combined score; its points are split 50/50 between
its own shape and its school's profile (cw_power_pass.shape, profiles from the school's ORIGINAL elites of the same
kind). Romanus melee roles -> disciplined. Men per unit = the school's median for its category.
usage: python legion_school.py [--apply]     backup: _backup_legion_school_2026-12-02"""
import os
import re
import shutil
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = [a for a in sys.argv]                       # cw_power_pass reads --apply at import
APPLY = "--apply" in sys.argv
import cw_power_pass as cpp  # noqa: E402
from cw_tiers import TIERS  # noqa: E402

SS = os.path.dirname(HERE)
BK = os.path.join(SS, "_backup_legion_school_2026-12-02")
LINE_SCHOOL = {"Polonus": "polonus", "Romanus": "romanus", "Britonus": "britonus", "Burgensis": "burgher"}
ROMANUS_DISC = ("Spearmen", "Halberdiers", "Infantry")


def kind3(u):
    return "cav" if u.cat == "cavalry" else ("missile" if u.missile and not u.thrown else "melee")


def main():
    text, B, now = cpp.load(cpp.EDU)
    _, _, orig = cpp.load(cpp.ORIG)
    base = {n: (orig.get(n) or now[n]) for n in now}
    prof, men = {}, {}
    for school in LINE_SCHOOL.values():
        for k3 in ("melee", "missile", "cav"):
            us = [base[n] for n, (s, r, t) in TIERS.items() if s == school and t == "elite" and n in base and kind3(base[n]) == k3]
            us = us or [base[n] for n, (s, r, t) in TIERS.items() if s == school and n in base and kind3(base[n]) == k3]
            if us:
                p = {k: st.mean(u.s[k] / max(1, u.score) for u in us) for k in ("atk", "chg", "arm", "dfs", "mor")}
                sh = [u.shd / max(1, u.score) for u in us if u.shd > 0]
                p["shd"] = st.mean(sh) if sh else 0
                prof[(school, k3)] = p
        for cat in ("infantry", "cavalry"):
            v = []
            for n, (s, r, t) in TIERS.items():
                if s == school and n in now and now[n].cat == cat:
                    m = re.search(r"(?m)^soldier[ \t]+[^,\r\n]+,\s*(\d+)", now[n].b)
                    if m:
                        v.append(int(m.group(1)))
            men[(school, cat)] = round(st.median(v))
    out, rep = text, []
    for n, u in sorted(now.items()):
        m = re.match(r"(Polonus|Romanus|Britonus|Burgensis) (Militia|Professional|Elite) Legion (.+)$", n)
        if not m:
            continue
        school = LINE_SCHOOL[m.group(1)]
        pr = prof[(school, kind3(u))]
        new, shd = cpp.shape(u, u.score, pr, u.shd == 0)
        s, e = cpp.blocks(out)[n]
        b = out[s:e]
        mk = "stat_sec" if u.missile else "stat_pri"
        v = cpp.nums(cpp.field(b, mk))
        v[0], v[1] = str(new["atk"]), str(new["chg"])
        b = re.sub(r"(?m)^" + mk + r"\s[^\r\n]*", lambda x: f"{mk:<17}" + ", ".join(v), b, count=1)
        av = cpp.nums(cpp.field(b, "stat_pri_armour"))
        av[0], av[1], av[2] = str(new["arm"]), str(new["dfs"]), str(shd)
        b = re.sub(r"(?m)^stat_pri_armour\s[^\r\n]*", lambda x: "stat_pri_armour  " + ", ".join(av), b, count=1)
        me = cpp.nums(cpp.field(b, "stat_mental"))
        me[0] = str(new["mor"])
        if school == "romanus" and m.group(3) in ROMANUS_DISC:
            me[1] = "disciplined"
        b = re.sub(r"(?m)^stat_mental\s[^\r\n;]*", lambda x: "stat_mental      " + ", ".join(me), b, count=1)
        k = men[(school, u.cat)]
        b = re.sub(r"(?m)^(soldier[ \t]+[^,\r\n]+,\s*)\d+", lambda x: x.group(1) + str(k), b, count=1)
        out = out[:s] + b + out[e:]
        rep.append(f"{n:48} {u.s} shd {u.shd} -> {new} shd {shd}, men {k}{', disciplined' if me[1] == 'disciplined' else ''}")
    print("profiles:")
    for (s_, k3), p in sorted(prof.items()):
        print(f"  {s_:9} {k3:8} " + " ".join(f"{k} {v:.2f}" for k, v in p.items()))
    print("men:", men)
    print("\n".join(rep))
    print(f"{len(rep)} legion units reshaped")
    if not APPLY:
        print("dry run")
        return
    os.makedirs(BK, exist_ok=True)
    if not os.path.exists(os.path.join(BK, "export_descr_unit.txt")):
        shutil.copy2(cpp.EDU, os.path.join(BK, "export_descr_unit.txt"))
    open(cpp.EDU + ".tmp", "w", encoding="latin-1", newline="").write(out)
    os.replace(cpp.EDU + ".tmp", cpp.EDU)
    print("written; backup in", BK)


if __name__ == "__main__":
    main()
