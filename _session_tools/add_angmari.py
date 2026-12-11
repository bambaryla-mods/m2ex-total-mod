"""Angmari religion for the Dominion of the North / Angmar (2026-11-14).
- descr_religions (+ pip from pip_wicked), lookup, text {angmari}Angmari, `angmari 0` in every descr_regions religions block,
  Athabasca + Tinde (their home) mostly angmari
- descr_sm_factions: dominion religion angmari
- EDB: dominion's `region_religion northmen` recruit gates -> angmari
- traits: Species_Angmarim (CharacterReligion angmari) + text
map.rwm and religions.txt.strings.bin are deleted so they rebuild. Idempotent. usage: python add_angmari.py [--apply]"""
import os, re, shutil, sys
MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(MOD, "data")
R = "angmari"; HOME = {"Athabasca_Province": "orcish 10 heretic 5 northmen 5 angmari 80", "Tinde_Province": "orcish 10 heretic 5 northmen 5 angmari 80"}
def rd(p): return open(p, "rb").read().decode("latin-1")
def wr(p, t):
    if "--apply" in sys.argv: open(p, "wb").write(t.encode("latin-1"))
out = []
p = os.path.join(D, "descr_religions.txt"); t = rd(p)
if f"religion {R}" not in t:
    nl = "\r\n" if "\r\n" in t else "\n"
    head, rest = t.split("}", 1)
    last = re.findall(r"(?m)^\t(\w+)\r?$", head)[-1]
    head = head.replace(f"\t{last}{nl}", f"\t{last}{nl}\t{R}{nl}", 1)
    t = head + "}" + rest.rstrip("\r\n") + f"{nl}{nl}religion {R}{nl}{{{nl}\tpip_path\tui/pips/pip_{R}.tga{nl}}}{nl}"
    wr(p, t); out.append("descr_religions")
p = os.path.join(D, "descr_religions_lookup.txt"); t = rd(p)
if not re.search(rf"(?m)^{R}\s*$", t):
    nl = "\r\n" if "\r\n" in t else "\n"; wr(p, t.rstrip("\r\n") + nl + R + nl); out.append("lookup")
p = os.path.join(D, "text", "religions.txt"); t = open(p, "rb").read().decode("utf-16")
if "{" + R + "}" not in t:
    if "--apply" in sys.argv: open(p, "wb").write(b"\xff\xfe" + (t.rstrip("\r\n") + "\r\n{" + R + "}Angmari\r\n").encode("utf-16-le"))
    out.append("religions.txt")
p = os.path.join(D, "world", "maps", "base", "descr_regions.txt"); t = rd(p)
if f" {R} " not in t:
    t = re.sub(r"religions \{([^}]*)\}", lambda m: "religions {" + m.group(1).rstrip() + f" {R} 0 }}", t)
for prov, mix in HOME.items():
    i = t.index("\n" + prov); j = t.index("religions {", i); k = t.index("}", j)
    vals = dict(re.findall(r"(\w+) (\d+)", t[j:k]))
    vals = {r: "0" for r in vals}; vals.update(dict(re.findall(r"(\w+) (\d+)", mix)))
    t = t[:j] + "religions { " + " ".join(f"{r} {v}" for r, v in vals.items()) + " }" + t[k + 1:]
wr(p, t); out.append("descr_regions")
p = os.path.join(D, "descr_sm_factions.txt"); t = rd(p)
t2 = re.sub(r"(?ms)(^faction\s+dominion\b.*?^religion\s+)northmen", r"\g<1>" + R, t, count=1)
if t2 != t: wr(p, t2); out.append("descr_sm_factions")
p = os.path.join(D, "export_descr_buildings.txt"); t = rd(p)
t2, n = re.subn(r"(requires factions \{ dominion, \} and region_religion )northmen\b", r"\g<1>" + R, t)
if n: wr(p, t2); out.append(f"EDB {n} recruit gates")
p = os.path.join(D, "export_descr_character_traits.txt"); t = rd(p)
if "Species_Angmarim" not in t:
    nl = "\r\n" if "\r\n" in t else "\n"
    trait = f"Trait Species_Angmarim{nl} Characters family{nl}{nl} Level Species_Angmarim{nl}   Description Species_Angmarim_desc{nl}   EffectsDescription Species_Angmarim_effects_desc{nl}   Threshold 1{nl}{nl};------------------------------------------{nl}{nl}"
    trig = f";------------------------------------------{nl}Trigger Species_Angmarim_assign{nl} WhenToTest CharacterTurnStart{nl}{nl} Condition CharacterReligion {R}{nl}       and Trait Species_Angmarim = 0{nl}{nl} Affects Species_Angmarim 1 Chance 100{nl}{nl}"
    t = t.replace("Trait Species_Easterling", trait + "Trait Species_Easterling", 1)
    t = t.replace(";------------------------------------------" + nl + nl + "Trigger Species_Northman_assign", trig + ";------------------------------------------" + nl + nl + "Trigger Species_Northman_assign", 1)
    assert "Trigger Species_Angmarim_assign" in t and "Trait Species_Angmarim" in t
    wr(p, t); out.append("traits")
    p = os.path.join(D, "text", "export_vnvs.txt"); v = open(p, "rb").read().decode("utf-16")
    v = v.rstrip("\r\n") + "\r\n{Species_Angmarim}Angmarim\r\n{Species_Angmarim_desc}A Man of Angmar, sworn to the Iron Crown and its cold faith.\r\n{Species_Angmarim_effects_desc}No direct effect\r\n"
    if "--apply" in sys.argv: open(p, "wb").write(b"\xff\xfe" + v.encode("utf-16-le"))
if "--apply" in sys.argv:
    pip = os.path.join(D, "ui", "pips", f"pip_{R}.tga")
    if not os.path.exists(pip): shutil.copy(os.path.join(D, "ui", "pips", "pip_wicked.tga"), pip)
    for f in [os.path.join(D, "world", "maps", "base", "map.rwm"), os.path.join(D, "text", "religions.txt.strings.bin")]:
        if os.path.exists(f): os.remove(f)
print("changed:", out, "" if "--apply" in sys.argv else "(dry run)")
# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.
