"""TEMPORARY test preset battle (2026-11-24): "(1v1)_Test_New_Units" - Commonwealth (TEST polearm conversions +
protectorate units) vs Europa (its whole new roster), on the Mountain Ambush map, so the user needn't search the
custom battle lists. Built from (1v1)_Mountain_Ambush: its 18 + 20 deployment positions are reused.
usage: python test_battle_preset.py [--remove]"""
import os, re, sys, shutil
SD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))
BAT = os.path.join(SD, "world", "maps", "battle", "custom")
SRC, DST = os.path.join(BAT, "(1v1)_Mountain_Ambush"), os.path.join(BAT, "(1v1)_Test_New_Units")
if "--remove" in sys.argv:
    shutil.rmtree(DST, ignore_errors=True); print("removed", DST); sys.exit()

edu = open(os.path.join(SD, "export_descr_unit.txt"), encoding="latin-1").read()
cat = {re.match(r"type\s+(.*?)\s*$", b.split("\n")[0]).group(1): (re.search(r"(?m)^category\s+(\S+)", b) or [0, "infantry"])[1]
       for b in re.split(r"\r?\n(?=type\s)", edu) if re.match(r"type\s", b)}
WANT_CW = ["Volunteer Infantry BG", "TEST Halberd Conversion", "TEST Pike Conversion", "Serbian Heavy Lancers", "Scottish Pikes",
           "Almohadi Heavy Camels", "Scottish Noble Court", "Serbian Medium Halberds", "Serbian Pikes", "English Heavy Halberds",
           "Toulousian Heavy Lancers", "Georgian Heavy Swords", "Byzantine Heavy Archers", "Khwarazmian Mounted Archers",
           "Kipchak Light Horse", "Norse Heavy Swords", "Venetian Light Crossbows", "Vladimir Heavy Lancers",
           "Portuguese Light Spears", "Hungarian Medium Horse"]
cw = [u for u in WANT_CW if u in cat]
extra = [t for t in re.findall(r"(?m)^type\s+(.*?)\s*$", edu.split("; ===== Native Protectorate units")[1]) if t not in cw]
cw += extra[::25][:20 - len(cw)]                       # fill missing names with a spread of other protectorate units
eu = ["European Knights Guard"] + [t for t in cat if t.startswith("Europa ")]
assert len(cw) == 20 and len(eu) == 18, (len(cw), len(eu))
missing = [u for u in cw + eu if u not in cat]
assert not missing, missing

src = open(os.path.join(SRC, "descr_battle.txt"), encoding="latin-1", newline="").read()
nl = "\r\n" if "\r\n" in src else "\n"
army = lambda units: "army" + nl + "".join(
    f"unit\t\t{u}\t\t\t\tsoldiers {40 if cat[u] == 'cavalry' else 60} exp 0 armour 0 weapon_lvl 0{nl}" for u in units)
head, rest = src.split("; >>>> start of factions section <<<<", 1)
fac, battle = rest.split("; >>>> start of battle section <<<<", 1)
head = head.replace("(1v1)_Mountain_Ambush", "(1v1)_Test_New_Units").replace("\turuks", "\teuropa").replace("\tdale", "\tcommonwealth")
fac = (f"{nl}faction\teuropa{nl}character\tTest Europa, general, male, age 30, x 134, y 118{nl}" + army(eu) +
       f"faction\tcommonwealth{nl}character\tTest Commonwealth, general, male, age 30, x 134, y 118{nl}" + army(cw) +
       ";" * 40 + nl)
battle = re.sub(r"\buruks\b", "europa", battle)
battle = re.sub(r"\bdale\b", "commonwealth", battle)
os.makedirs(DST, exist_ok=True)
for f in ("map.wfc", "snapshot_battle.tga"):
    shutil.copy2(os.path.join(SRC, f), os.path.join(DST, f))
open(os.path.join(DST, "descr_battle.txt"), "w", encoding="latin-1", newline="").write(
    head + "; >>>> start of factions section <<<<" + fac + "; >>>> start of battle section <<<<" + battle)
print("Commonwealth:", cw); print("Europa:", eu); print("->", DST)
