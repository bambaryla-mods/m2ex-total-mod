"""Power pass (2026-11-22): rebels lose the volunteer units; renames. Spec docs/features/2026-11-21-cw-power-pass.md.
  EDU: 'slave' out of the ownership of the 5 rebel-shared volunteer types.
  EDB: their recruit_pool lines with factions { slave, } deleted.
  descr_rebel_factions.txt: their unit lines deleted (each rebel type must keep >= 1 unit).
  campaign_script.txt: only Commonwealth spawns use them (checked 2026-11-22) - untouched.
  text: Outlaw_Infantry -> Wolentarze; volunteer_infantry_bg -> Commonwealth Bodyguards (+short);
        Noble_Spearmen -> Ancestor Guard.
Idempotent. usage: python cw_power_rebels.py [--apply]"""
import os, re, sys
SS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda *a: os.path.join(SS, "data", *a)
TYPES = ["Outlaw Infantry", "Crusader Sergeants", "bord spe", "LuchnikiC", "Merc Cuirassiers"]
TEXT = {"Outlaw_Infantry": "Wolentarze",
        "volunteer_infantry_bg": "Commonwealth Bodyguards",
        "volunteer_infantry_bg_descr_short": "Bodyguard unit. The general's own company.",
        "Noble_Spearmen": "Ancestor Guard"}
APPLY = "--apply" in sys.argv


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def wr(p, s, enc="latin-1"):
    if APPLY:
        open(p, "w", encoding=enc, newline="").write(s)


edu = rd(D("export_descr_unit.txt")); n_own = 0
for t in TYPES:
    m = re.search(rf"(?ms)^type\s+{re.escape(t)}[ \t]*\r?$.*?^ownership\s+([^\r\n]*)", edu)
    own = [x.strip() for x in m.group(1).split(";")[0].split(",") if x.strip()]
    if "slave" in own:
        new = ", ".join(x for x in own if x != "slave")
        edu = edu[:m.start(1)] + new + edu[m.end(1):]; n_own += 1
wr(D("export_descr_unit.txt"), edu)

edb = rd(D("export_descr_buildings.txt")); before = edb.count("\n")
pat = re.compile(r'(?m)^[ \t]*recruit_pool\s+"(%s)"[^\r\n]*factions\s*\{\s*slave\s*,\s*\}[^\r\n]*\r?\n' % "|".join(map(re.escape, TYPES)))
edb, n_edb = pat.subn("", edb)
wr(D("export_descr_buildings.txt"), edb)

rf = rd(D("descr_rebel_factions.txt"))
rf, n_rf = re.subn(r'(?m)^unit\s+(%s)[ \t]*\r?\n' % "|".join(map(re.escape, TYPES)), "", rf)
for blk in re.split(r"(?m)^rebel_type", rf)[1:]:
    assert re.search(r"(?m)^unit\s", blk), "rebel type left without units: " + blk[:40]
wr(D("descr_rebel_factions.txt"), rf)

txt = rd(D("text", "export_units.txt"), "utf-16"); n_txt = 0
for k, v in TEXT.items():
    txt, c = re.subn(r"(?m)^\{" + re.escape(k) + r"\}[^\r\n]*", lambda _: "{" + k + "}" + v, txt)
    assert c >= 1, k
    n_txt += c
wr(D("text", "export_units.txt"), txt, "utf-16")
print(f"ownership -slave: {n_own}; EDB slave lines removed: {n_edb}; rebel unit lines removed: {n_rf}; text keys set: {n_txt}"
      + ("" if APPLY else "  (dry run)"))
