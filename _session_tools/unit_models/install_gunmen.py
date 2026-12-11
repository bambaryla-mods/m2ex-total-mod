"""Install gunmen built by build_gunmen.py as Commonwealth test units.
usage: python install_gunmen.py <SS6.3/data> <stage_dir> [--dry]

<stage_dir> holds the built .mesh/.texture files and manifest.json (merged from build_gunmen runs).
Only UNITS whose models are ALL in the manifest are installed; asserts if a unit or model already exists.

Per unit:
  * modeldb: one entry per model (factions commonwealth/merc/slave), mount from the gun source
  * EDU: cloned from the template unit (stats, officers, attributes); one model -> `soldier` line and
    armour_ug_models repeated; several models -> a `soldiers { skeleton / default {..} }` block (mixed unit)
  * EDB: recruited wherever "Gondor Arquebusiers" are
  * text; unit card copied to ui/units/commonwealth AND ui/units/mercs (mercenary_unit units read mercs/),
    info picture to ui/unit_info/commonwealth
Backups go to data/_backup_gunmen_<stage name>/ (first run only)."""
import sys, os, re, json, shutil, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse, emit

ARQ, RIFLE, THUNDER = "Gondor Arquebusiers", "Greystokes Rifles", "Thunderers"

UNITS = {  # dictionary: type, models, EDU template, card source (faction, dictionary), description
    # batch 2 (installed 2026-11-09 by the first version of this script)
    "Arnor_Arquebusiers": dict(type="Arnor Arquebusiers", models=["arnor_infantry_arquebus"], tmpl=ARQ, card=("arnor", "Dismounted_Arnor_MAA"),
                               desc="Dunedain of Arnor serving the Commonwealth, carrying long arquebuses from the Empire's armouries and keeping their swords for close work."),
    "Dol_Amroth_Arquebusiers": dict(type="Dol Amroth Arquebusiers", models=["dol_amroth_arquebus"], tmpl=ARQ, card=("gondor", "dol_amroth_men_at_arms"),
                                    desc="Men of the Swan Knights' city serving the Commonwealth, issued long arquebuses and keeping their swords for close work."),
    "Rohan_Bandolet_Infantry": dict(type="Rohan Bandolet Infantry", models=["rohan_bandolet"], tmpl=ARQ, card=("rohan", "Dismounted_Eored_Lancers"),
                                    desc="Rohirrim on foot armed with the short Polish bandolet, with a sword at the hip."),
    "Dale_Bandolet_Infantry": dict(type="Dale Bandolet Infantry", models=["dale_bandolet"], tmpl=ARQ, card=("dale", "Swordsmen"),
                                   desc="Men of Dale armed with the short Polish bandolet, with a sword at the hip."),
    "Eriador_Bandolet_Infantry": dict(type="Eriador Bandolet Infantry", models=["eriador_bandolet"], tmpl=ARQ, card=("eriador", "Merchant_Militia"),
                                      desc="Militia of Eriador armed with the short Polish bandolet, with a sword at the hip."),
    # batch 3
    "Uruk_Arquebusiers": dict(type="Uruk Arquebusiers", models=["mordor_uruks_arquebus"], tmpl=ARQ, card=("uruks", "Mordor_Uruks"),
                              desc="Uruks of Mordor handed long arquebuses. They still carry their blades for when the smoke clears."),
    "Yrch_Riflemen": dict(type="Yrch Riflemen", models=["uruk_hai_rifle"], tmpl=RIFLE, card=("yrch", "Uruk-Hai_Infantry"),
                          desc="Fighting Uruk-hai of Isengard armed with Greystokes rifles, fighting with the bayonet when the enemy closes."),
    "Goblin_Bandolet_Infantry": dict(type="Goblin Bandolet Infantry", models=["goblin_bandolet"], tmpl=ARQ, card=("goblins", "Goblin_Orcs"),
                                     desc="Goblins armed with the short Polish bandolet, keeping their crude blades at hand."),
    "Ondonti_Bandolet_Host": dict(type="Ondonti Bandolet Host", models=["rhudaur_bandolet", "heavy_orcs_bandolet"], tmpl=ARQ,
                                  card=("ondonti", "Angmar_Sword_Host"),
                                  desc="A mixed host of Rhudaur hillmen and orcs, all armed with the short Polish bandolet and a sidearm."),
    "Erynnor_Riflemen": dict(type="Erynnor Riflemen", models=["erynnor_rifle"], tmpl=RIFLE, card=("silvan", "Galadhrim_Heavy_Spearmen"),
                             desc="Guards of the Woodland Realm armed with Greystokes rifles, fighting with the bayonet when the enemy closes."),
    "Eldar_Riflemen": dict(type="Eldar Riflemen", models=["eldar_rifle"], tmpl=RIFLE, card=("eldar", "Elf_Spear"),
                           desc="Eldar spearmen re-armed with Greystokes rifles, fighting with the bayonet when the enemy closes."),
    "Lorien_Bandolet_Infantry": dict(type="Lorien Bandolet Infantry", models=["lorien_bandolet"], tmpl=ARQ, card=("galadhrim", "Lorien_Spear"),
                                     desc="Spearmen of Lorien re-armed with the short Polish bandolet and a sabre."),
    "Thorn_Riflemen": dict(type="Thorn Riflemen", models=["thorn_rifle"], tmpl=RIFLE, card=("thorns", "Thorn_Bladesmen"),
                           desc="Thorn bladesmen armed with Greystokes rifles, fighting with the bayonet when the enemy closes."),
    "Angmarim_Arquebusiers": dict(type="Angmarim Arquebusiers", models=["angmarim_arquebus"], tmpl=ARQ, card=("dominion", "Angmarim_Infantry"),
                                  desc="Angmarim of Angmar armed with long arquebuses and their swords."),
    "Adunaim_Riflemen": dict(type="Adunaim Riflemen", models=["adunaim_rifle"], tmpl=RIFLE, card=("adunaim", "Adunaim_Armsmen"),
                             desc="Armsmen of the Adunaim re-armed with Greystokes rifles, fighting with the bayonet when the enemy closes."),
    # removed after testing (uninstall_gunmen.py): Iron_Thunderers ("look ridiculous": LOTR dwarf on the Warhammer
    # dwarf skeleton); replaced: Yrch_Arquebusiers -> Yrch_Riflemen, Thorn_Arquebusiers -> Thorn_Riflemen,
    # Lorien_Riflemen -> Lorien_Bandolet_Infantry
}
SHORT = {ARQ: "Arquebusiers with a sidearm.", RIFLE: "Riflemen who fight with the bayonet.", THUNDER: "Dwarven handgunners with axes."}
RECRUIT_NEXT_TO = "Gondor Arquebusiers"


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def main():
    DATA, STAGE = sys.argv[1], sys.argv[2]
    DRY = "--dry" in sys.argv
    P = lambda *a: os.path.join(DATA, *a)
    BK = P("_backup_gunmen_" + os.path.basename(os.path.normpath(STAGE)))
    CUSTOM = P("unit_models", "_Units", "ss63_custom")
    MODELDB, EDU, EDB, TXT = (P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"),
                              P("export_descr_buildings.txt"), P("text", "export_units.txt"))

    def wr(p, s, enc="latin-1"):
        if not DRY:
            open(p, "w", encoding=enc, newline="").write(s)

    man = {m['name']: m for m in json.load(open(os.path.join(STAGE, "manifest.json")))}
    units = {d: u for d, u in UNITS.items() if all(x in man for x in u['models'])}
    assert units and {x for u in units.values() for x in u['models']} == set(man), "manifest/UNITS mismatch"

    if not DRY:
        os.makedirs(BK, exist_ok=True)
        for f in (MODELDB, EDU, EDB, TXT):
            dst = os.path.join(BK, os.path.basename(f))
            if not os.path.exists(dst):
                shutil.copy2(f, dst)
        for f in os.listdir(STAGE):
            if f.endswith((".mesh", ".texture")):
                shutil.copy2(os.path.join(STAGE, f), os.path.join(CUSTOM, f))

    # ---------- modeldb ----------
    t = rd(MODELDB)
    count, (c0, c1), E = parse(t)
    D = {e['name']: e for e in E}
    assert not any(n in D for n in man), "model already in modeldb"
    new = []
    for n, m in man.items():
        src = D[m['src_entry']]; facs = ("commonwealth", "merc", "slave")
        new.append({'name': n, 'flag': src['flag'], 'lods': [(m['mesh'], src['lods'][0][1])],
                    'tex': [(f, m['body'][0], m['body'][1], m['sprite']) for f in facs],
                    'att': [(f, m['att'][0], m['att'][1], 0) for f in facs],
                    'mounts': [m['mount']], 'torch': src['torch']})
    body = t[:c0] + str(count + len(new)) + t[c1:]
    if not body.endswith("\r\n"):
        body += " \r\n"
    body += "".join(emit(e) for e in new)
    c2, _, E2 = parse(body)
    assert c2 == count + len(new) and len(E2) + 1 == c2
    print("modeldb:", count, "->", c2)
    wr(MODELDB, body)

    # ---------- EDU ----------
    edu = rd(EDU)
    nl = "\r\n" if "\r\n" in edu else "\n"
    blocks = []
    for dic, u in units.items():
        assert not re.search(rf"^type\s+{re.escape(u['type'])}\s*$", edu, re.M), u['type']
        assert not re.search(rf"^dictionary\s+{re.escape(dic)}\s*$", edu, re.M), dic
        tmpl = re.search(rf"^type\s+{re.escape(u['tmpl'])}\s*$.*?(?=^\s*$)", edu, re.M | re.S).group(0)
        b = re.sub(r"^type(\s+).*$", lambda x: f"type{x.group(1)}{u['type']}", tmpl, count=1, flags=re.M)
        b = re.sub(r"^dictionary(\s+).*$", lambda x: f"dictionary{x.group(1)}{dic}", b, count=1, flags=re.M)
        models = u['models']
        if len(models) == 1:
            b = re.sub(r"^(soldier\s+)[^,\s]+", lambda x: x.group(1) + models[0], b, count=1, flags=re.M)
            b = re.sub(r"^(armour_ug_models\s+)(.*)$",
                       lambda x: x.group(1) + ", ".join(models * len(x.group(2).split(","))), b, flags=re.M)
        else:                                    # mixed unit (M2EX soldiers block), like Ondonti Sword Host
            sol = re.search(r"^soldier\s+[^,]+,\s*(.*?)\s*$", b, re.M)
            inner = "".join(f"        {x}\n" for x in models)
            blk = (f"soldiers         {sol.group(1)}\n{{\n    skeleton  {models[0]}\n    default\n    {{\n{inner}    }}\n}}")
            b = b[:sol.start()] + blk + b[sol.end():]
            b = re.sub(r"^armour_ug_(levels|models)\s+.*\n?", "", b, flags=re.M)
            b = re.sub(r"^officer\s+.*\n?", "", b, flags=re.M)   # engine: "Missing attributes field" if officers follow
        blocks.append(b.replace("\r\n", "\n").rstrip("\n").replace("\n", nl))
    edu = edu.rstrip("\r\n") + nl + nl + nl + (nl + nl).join(blocks) + nl + nl
    print("EDU: +%d units" % len(blocks))
    wr(EDU, edu)

    # ---------- EDB ----------
    edb = rd(EDB)
    out, added = [], 0
    for ln in edb.split("\n"):
        out.append(ln)
        m = re.match(r'(\s*recruit_pool\s+)"([^"]+)"(.*)$', ln)
        if m and m.group(2) == RECRUIT_NEXT_TO:
            for u in units.values():
                out.append(f'{m.group(1)}"{u["type"]}"{m.group(3)}'); added += 1
    if not added:   # the anchor's Commonwealth lines are gone once units moved to factions (faction_gunmen.py)
        print("EDB: no", RECRUIT_NEXT_TO, "lines - recruitment left to faction_gunmen.py")
    print(f"EDB: +{added} recruit lines")
    wr(EDB, "\n".join(out))

    # ---------- text ----------
    txt = rd(TXT, "utf-16")
    lines = []
    for dic, u in units.items():
        assert "{" + dic + "}" not in txt, dic
        lines += [f"{{{dic}}}{u['type']}", f"{{{dic}_descr}}{u['desc']}", f"{{{dic}_descr_short}}{SHORT[u['tmpl']]}"]
    wr(TXT, txt.rstrip("\n") + "\n" + "\n".join(lines) + "\n", "utf-16")
    print("text: +%d lines" % len(lines))

    # ---------- UI ----------
    for dic, u in units.items():
        fac, sdic = u['card']
        for sub, pat, dst, dirs in (("units", f"#{sdic}.tga", f"#{dic}.tga", ("commonwealth", "mercs")),
                                    ("unit_info", f"{sdic}_info.tga", f"{dic}_info.tga", ("commonwealth",))):
            cands = [P("ui", sub, fac, pat), P("ui", sub, "commonwealth", pat)] + glob.glob(P("ui", sub, "*", pat))
            src = next((c for c in cands if os.path.exists(c)), None)
            if not src:
                print("ui: NO SOURCE for", sub, pat); continue
            for d in dirs:
                if not DRY:
                    shutil.copy2(src, P("ui", sub, d, dst))
            print("ui:", sub, dst, "<-", os.path.relpath(src, DATA), "->", "+".join(dirs))
    print("DRY RUN" if DRY else "installed")


if __name__ == "__main__":
    main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
