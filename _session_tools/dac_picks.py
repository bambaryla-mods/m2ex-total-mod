"""Phase 1 model picks: read DaC EUR's custom/previous battle.cbx and append its units + models to docs/DAC_MODEL_PICKS.md.
usage: python dac_picks.py ["batch title"] [--dry]
Per unit: DaC faction, EDU type, display name, soldier + armour_ug models, mount, and which of those model names
SS6.3's battle_models.modeldb already has (same name only: the mesh may still differ)."""
import os, re, sys, html, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.abspath(os.path.join(HERE, ".."))
DAC = os.path.join(os.path.dirname(SS), "Divide_and_Conquer_EUR")
D = os.path.join(DAC, "data")
DOC = os.path.join(SS, "docs", "DAC_MODEL_PICKS.md")
NAMES = {"sicily": "Gondor", "milan": "Rohan", "scotland": "Dale", "turks": "Eriador", "united": "Reunited Kingdom",
         "denmark": "Lindon", "saxons": "Imladris", "ireland": "Lothlorien", "mongols": "Woodland Realm",
         "egypt": "Noldor of Eregion", "norway": "Khazad-dum", "moors": "Erebor", "hungary": "Ered Luin",
         "venice": "Rhun", "spain": "Harad", "russia": "Ar-Adunaim", "portugal": "Angmar", "byzantium": "Dorwinion",
         "france": "Isengard", "england": "Mordor", "papal_states": "Dark Lord", "hre": "Moria",
         "normans": "Blue-Crag", "gundabad": "Gundabad", "poland": "Dol Guldur", "aztecs": "Dunlendings",
         "teutonic_order": "Enedwaith", "khand": "Khand", "timurids": "Anduin Vale", "slave": "Rebels"}
rd = lambda p, e="latin-1": open(p, encoding=e).read()


def rows():
    cbx = rd(os.path.join(DAC, "custom", "previous battle.cbx"))
    facs = re.findall(r"(?m)^faction\s+(\w+)", rd(os.path.join(D, "descr_sm_factions.txt")))
    blk = {re.match(r"type\s+(.*?)\s*$", b.split("\n")[0]).group(1): b
           for b in re.split(r"\n(?=type\s)", rd(os.path.join(D, "export_descr_unit.txt"))) if b.startswith("type")}
    disp = {}
    for m in re.finditer(r"\{([^}]+)\}([^\r\n]*)", rd(os.path.join(D, "text", "export_units.txt"), "utf-16")):
        disp.setdefault(m.group(1).strip().lower(), m.group(2).strip())
    ssdb = {m.lower() for m in re.findall(r"\d+ ([A-Za-z0-9_\-]+)", rd(os.path.join(SS, "data", "unit_models", "battle_models.modeldb")))}
    for army in re.findall(r"<Army>(.*?)</Army>", cbx, re.S):
        fac = facs[int(re.search(r"<FactionType>(\d+)", army).group(1))]
        for u in re.findall(r"<UniqueType>(.*?)</UniqueType>", army):
            u = html.unescape(u)
            b = blk.get(u)
            if not b:
                yield fac, u, "?", "NOT IN EDU", "", ""
                continue
            g = lambda k: (re.search(rf"(?m)^{k}\s+([^;\r\n]*)", b) or [0, ""])[1].strip()
            models = list(dict.fromkeys([g("soldier").split(",")[0].strip()] + [x.strip() for x in g("armour_ug_models").split(",") if x.strip()]))
            yield fac, u, disp.get(g("dictionary").lower(), ""), ", ".join(models), g("mount"), ", ".join(m for m in models if m.lower() in ssdb) or "-"


def main():
    args = [a for a in sys.argv[1:] if a != "--dry"]
    title = args[0] if args else "Batch " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    out = [f"\n## {title}\n", "| DaC faction | EDU type | Display name | Models (soldier, upgrades) | Mount | Same model name already in SS6.3 | For SS6.3 unit |",
           "|---|---|---|---|---|---|---|"]
    for fac, u, dn, models, mount, ins in rows():
        out.append(f"| {NAMES.get(fac, fac)} (`{fac}`) | {u} | {dn} | {models} | {mount or '-'} | {ins} | ? |")
    text = "\n".join(out) + "\n"
    if "--dry" in sys.argv:
        sys.stdout.buffer.write(text.encode("utf-8"))
        return
    if not os.path.exists(DOC):
        open(DOC, "w", encoding="utf-8").write("# DaC EUR model picks (Phase 1)\n\nUnits the user lined up in a DaC EUR custom battle, read from "
                                               "`custom/previous battle.cbx` by `_session_tools/dac_picks.py`. The last column says which SS6.3 unit "
                                               "each pick is meant for.\n")
    open(DOC, "a", encoding="utf-8").write(text)
    print("appended", len(out) - 3, "units to", DOC)


if __name__ == "__main__":
    main()
