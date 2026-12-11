"""Task 4: officer changes (user note docs/superpowers/plans/officer_changes.md; plan ruling 10).
  last officer (3rd line, no flag): Kievan ataman; Venice/Florence/Genoa/Milan/Papal/Sicily doge; Pskov (Novgorod) and
    Vladimir don_general; Georgia/Cilicia gruzin; Polish regional hetman_general; French regional loui; Tatars tat_gen.
  banner holder (1st officer, the unit's own nation flag) on a named body (dec03.bearers): Pskov/Vladimir don_captain,
    Georgia/Cilicia grusia_cap, Tatars tat_cap.
  Britonus school units: every flag officer -> the same flag on English_Knights_ug1 (bearer_enk_[s_]<flag>).
  the 108 Legion units: 1st officer = the line's flag on roman_captain (bearer_rc_<flag>), 3rd = roman_general.
  The per-school GENERAL models are script/ss63/general_models.nut (CharacterRecord.battleModel).
usage: python -m dec03.officers [--apply]"""
import sys, collections
from dec03.common import *
from modeldb import parse, emit
from random_sets import RANDOM
from dec03.test_officers import LAST, HOLDER

HOLDER_FLAG = {}          # filled from the units' own first officers


def flag_key(o):
    """(knight flag key, small) of a flag officer, or None for a non-flag officer (banner_europa, flag_roman_*)"""
    for pre, small in (("flag_knightfit_", False), ("flag_knight_", False), ("flag_hat_", False), ("flag_plate_", False),
                       ("bearer_knight_s_", True), ("bearer_hat_s_", True), ("bearer_rv_", False)):
        if o.startswith(pre):
            return o[len(pre):], small
    for pre, small in (("bearer_knight_rb_", False), ("bearer_knight_r_", True)):
        if o.startswith(pre):
            return RANDOM[o[len(pre):]][0], small        # a random set: its first flag (one cloth group on these bodies)
    return None


def bearer(tag, fk, small):
    return f"bearer_{tag}_{'s_' if small else ''}{fk}"


def set_officers(b, new):
    ms = list(re.finditer(r"(?m)^officer([ \t]+)\S+[^\r\n]*(\r?\n)", b))
    assert ms, b[:60]
    pad, eol = ms[0].group(1), ms[0].group(2)
    txt = "".join(f"officer{pad}{o}{eol}" for o in new)
    for m in reversed(ms[1:]):
        b = b[:m.start()] + b[m.end():]
    return b[:ms[0].start()] + txt + b[ms[0].end():]


def plan():
    """-> (EDU type -> new officer list, bearer specs {tag: {(fk, small)}})"""
    t, edb = rd(EDU), rd(EDB)
    blocks = {n: t[s:e] for n, s, e in edu_blocks(t)}
    nat = collections.defaultdict(set)
    for m in re.finditer(r'recruit_pool\s+"([^"]+)"[^\r\n]*?hidden_resource (prot_[a-z_]+)', edb):
        nat[m.group(2)[5:]].add(m.group(1))
    brit = set(re.findall(r'recruit_pool\s+"([^"]+)"[^\r\n]*?hidden_resource school_britonus', edb))
    off = lambda b: re.findall(r"(?m)^officer[ \t]+(\S+)", b)
    out, specs = {}, collections.defaultdict(set)
    for n, last in LAST.items():
        for u in sorted(nat[n]):
            o = off(blocks[u])
            assert len(o) == 3, (u, o)
            if n in HOLDER:
                fk, small = flag_key(o[0])
                specs[HOLDER[n]].add((fk, small)); o[0] = bearer(HOLDER[n], fk, small)
            o[2] = P + last
            out[u] = o
    for u in sorted(brit):
        b = blocks[u]
        if " Legion " in u or re.search(r"(?m)^soldiers\b", b) or "commonwealth" not in (get_line(b, "ownership") or ""):
            continue
        o = off(b)
        for i, x in enumerate(o):
            k = flag_key(x)
            if k:
                specs["enk"].add(k); o[i] = bearer("enk", *k)
        out[u] = o
    for u, b in blocks.items():
        if " Legion " not in u:
            continue
        o = off(b)
        k = flag_key(o[0])
        assert k, (u, o)
        k = (k[0], False)
        specs["rc"].add(k)
        # foot lines: the foot-only copy (dec03.round4; the horse-first model rides underground on foot)
        o = [bearer("rc", *k)] + o[1:2] + [P + "roman_general" + ("" if get_line(b, "mount") else "_foot")]
        out[u] = o
    return out, specs


def horse_for_britonus_general(t):
    """d3_adv_dismounted_feudal_knights (Britonus general model) has a foot mount only: add the horse (roman_general's)"""
    count, _, ents = parse(t)
    e = next(x for x in ents if x["name"] == P + "adv_dismounted_feudal_knights")
    if any(m["type"].lower() == "horse" for m in e["mounts"]):
        return t, False
    e = dict(e, mounts=e["mounts"] + [{"type": "horse", "pskel": "MTW2_HR_Sword", "sskel": "",
                                       "pri": ["MTW2_Sword_Primary"], "sec": []}])
    s0, s1 = e["span"]
    txt = emit(e)
    if not t[s0:s1].endswith("\r\n") and txt.endswith(" \r\n"):
        txt = txt[:-3]
    t = t[:s0] + txt + t[s1:]
    c2, _, E2 = parse(t)
    assert c2 == count and len(E2) + 1 == c2
    return t, True


def main(apply):
    out, specs = plan()
    print("units:", len(out), "| bearers:", {k: len(v) for k, v in specs.items()})
    import dec03.bearers as B
    E = {e["name"].lower(): e for e in parse(rd(MODDB))[2]}
    for tag, fl in specs.items():
        for fk, _ in fl:
            B.flag_source(E, fk)                       # asserts every flag has a knight version
    if not apply:
        return
    new = [e for e in B.build(dict(specs), write=True) if e["name"].lower() not in E]
    if new:
        import medm_import as mi
        print("modeldb ->", mi.install(new, {}, BK, False))
    t, changed = horse_for_britonus_general(rd(MODDB))
    if changed:
        wr(MODDB, t); print("Britonus general model: horse mount added")
    edu = rd(EDU)
    for u, o in out.items():
        s, e = edu_block(edu, u)
        edu = edu[:s] + set_officers(edu[s:e], o) + edu[e:]
    wr(EDU, edu)
    print("EDU officers rewritten:", len(out))


if __name__ == "__main__":
    main("--apply" in sys.argv)


def add_last(nations):
    """late additions (user 2026-12-03): only the last officer of these nations' units, nothing else touched"""
    t, edb = rd(EDU), rd(EDB)
    n_done = 0
    for n in nations:
        units = set(re.findall(r'recruit_pool\s+"([^"]+)"[^\r\n]*?hidden_resource prot_' + n + r'\b', edb))
        for u in sorted(units):
            s, e = edu_block(t, u)
            o = re.findall(r"(?m)^officer[ \t]+(\S+)", t[s:e])
            assert len(o) == 3, (u, o)
            o[2] = P + LAST[n]
            t = t[:s] + set_officers(t[s:e], o) + t[e:]
            n_done += 1
    wr(EDU, t)
    print("last officer set on", n_done, "units")
