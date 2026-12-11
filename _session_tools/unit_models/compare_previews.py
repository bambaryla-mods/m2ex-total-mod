"""Side-by-side textured previews: SS6.3 unit model (left) vs another mod's unit model (right).
usage: python compare_previews.py <SS6.3 mod dir> <other mod dir> <set name> <out.png>
Sets are defined in SETS below as (SS6.3 EDU type, other-mod EDU type). The base model
(first armour_ug_models entry) is rendered with the unit's own faction textures (first ownership
faction), back / side / three-quarter views, like texpreview.py. Mounted units show the rider only."""
import sys, os, re, tempfile
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse
import texpreview

SETS = {
    "yrch": [("Uruk-Hai Infantry", "Uruk-hai Infantry"), ("Uruk-Hai Pikemen", "Uruk-hai Pikemen"),
             ("Uruk-Hai Crossbow", "Uruk-hai Crossbow"), ("Uruk-Hai Archers", "Uruk-hai Archers"),
             ("Uruk-Hai Raiders", "Uruk-hai Raiders"), ("Uruk Cleavers", "Uruk Reavers"),
             ("Berserkers", "Berserkers"), ("Uruk-Hai Bodyguards", "Uruk-hai Bodyguards"),
             ("Orthanc Guard", "Guard of the Hand"), ("Orthanc Guard", "Isen Sentries"),
             ("Wargs", "Uruk-Hai Wargriders")],
    "gondor": [("Gondor Infantry", "Gondor Infantry"), ("Gondor Spearmen", "Gondor Spearmen"),
               ("Gondor Pikemen", "Gondor Pikemen"), ("Gondor Archers", "Gondor Archers"),
               ("Gondor Cavalry", "Gondor Cavalry"), ("Kingsguard", "Citadel Guard"),
               ("Fountain Guard", "Fountain Guard"), ("Osgiliath Pikemen", "Guards of Osgiliath"),
               ("Axemen of Lossarnach", "Lossarnach Axemen"), ("Lossarnach Nobles", "Lossarnach Household Guard2"),
               ("Blackroot Archers", "Blackroot Vale Archers"), ("Minas Ithil Guardians", "Minas Ithil Guardians"),
               ("Marines", "Lebennin Marines"), ("Knights of the Silver Swan", "Knights of the Silver Swan"),
               ("Talon Knights", "Talon Knights")],
}
SIZE = 250

rd = lambda p, enc="latin-1": open(p, encoding=enc, newline="").read()


class Mod:
    def __init__(self, root):
        self.D = os.path.join(root, "data")
        self.idx = {}
        for r, _, fs in os.walk(os.path.join(self.D, "unit_models")):
            for f in fs:
                p = os.path.join(r, f)
                self.idx[os.path.relpath(p, self.D).replace("\\", "/").lower()] = p
        _, _, E = parse(rd(os.path.join(self.D, "unit_models", "battle_models.modeldb")))
        self.mdb = {}
        for e in E:
            self.mdb.setdefault(e['name'].lower(), e)  # first definition wins
        txt = rd(os.path.join(self.D, "text", "export_units.txt"), "utf-16")
        self.names = {k.lower(): v.strip() for k, v in re.findall(r'(?m)^\{([^}]+)\}([^\r\n]*)', txt)}
        self.units = {}
        for b in re.split(r'\r?\n(?=type\s)', rd(os.path.join(self.D, "export_descr_unit.txt"))):
            m = re.match(r'type\s+([^;\r\n]*)', b)
            if m:
                self.units.setdefault(m.group(1).strip(), b)

    def path(self, rel):
        p = self.idx.get(rel.replace("\\", "/").lower())
        assert p, "missing file " + rel
        return p

    def unit(self, ty):
        b = self.units[ty]
        g = lambda k: (re.search(r'(?m)^%s\s+([^;\r\n]*)' % k, b) or [None, ''])[1].strip()
        own = [x.strip() for x in g('ownership').split(',') if x.strip()]
        ug = [x.strip() for x in g('armour_ug_models').split(',') if x.strip()]
        model = ug[0] if ug else g('soldier').split(',')[0].strip()
        e = self.mdb[model.lower()]
        facs = own + ['slave', 'merc']
        tex = next((t for f in facs for t in e['tex'] if t[0] == f), e['tex'][0])
        att = next((t for f in facs for t in e['att'] if t[0] == f), e['att'][0])
        name = self.names.get(g('dictionary').lower(), ty)
        return name, model, self.path(e['lods'][0][0]), self.path(tex[1]), self.path(att[1]), own[0], g('mount')


def main():
    ss, other, setname, out = Mod(sys.argv[1]), Mod(sys.argv[2]), sys.argv[3], sys.argv[4]
    tmp = tempfile.mkdtemp()
    font = ImageFont.load_default()
    LBL = 34
    rows = []
    for i, (a, b) in enumerate(SETS[setname]):
        row = Image.new("RGB", (SIZE * 6 + 10, SIZE + LBL), (30, 30, 34))
        d = ImageDraw.Draw(row)
        for j, (mod, ty, tag) in enumerate(((ss, a, "SS6.3"), (other, b, "DaC"))):
            x = j * (SIZE * 3 + 10)
            try:
                name, model, mesh, body, att, fac, mount = mod.unit(ty)
                png = os.path.join(tmp, f"{i}_{j}.png")
                texpreview.render(mesh, body, att, png, mode="primary", size=SIZE)
                row.paste(Image.open(png), (x, LBL))
                d.text((x + 6, 4), f"{tag}: {name}" + (f"  (rider only, mount {mount})" if mount else ""), fill=(255, 255, 255), font=font)
                d.text((x + 6, 18), f"model {model}  [{fac}]  {os.path.basename(mesh)}", fill=(170, 170, 170), font=font)
            except Exception as ex:
                d.text((x + 6, 4), f"{tag}: {ty}  FAILED: {ex}", fill=(255, 120, 120), font=font)
            print(tag, ty, "ok")
        rows.append(row)
    sheet = Image.new("RGB", (rows[0].width, sum(r.height + 6 for r in rows)), (12, 12, 14))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y)); y += r.height + 6
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sheet.save(out)
    print("->", out)


if __name__ == "__main__":
    main()
