"""Fix broken / wrong distance sprites in battle_models.modeldb (2026-11-22 audit).

  python sprite_fix.py            dry run
  python sprite_fix.py --apply    back up + write

- models whose sprite is the war-dog placeholder get a human donor sprite:
  their own most common valid sprite line if they have one, else MAP below
- y1648_* point at data/unit_sprites/ copies (the y1648 folder has no pages)
- elephant_crew3/4 (ent / Sauron crews): no donor exists -> last LOD pushed to
  1000000 so the mesh is always drawn (1-32 men, cheap), sprite cleared
- Roman_Signifer_Gemina sprite copied from mods/DBM
Run from mods/SS6.3.
"""
import os, sys, shutil, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modeldb

MDB = 'data/unit_models/battle_models.modeldb'
BACKUP = 'data/_backup_sprite_fix_2026-11-22'
DOG = 'unit_sprites/merc_wardogs_sprite.spr'
PACKS = '../../packs'

MAP = {
    'gondor_yeomen_archers_ug1': 'unit_sprites/sicily_gondor_yeomen_archers_ug1_sprite.spr',
    'gondor_yeomen_archers_ug2': 'unit_sprites/sicily_gondor_yeomen_archers_ug2_sprite.spr',
    'gondor_yeomen_archers_ug3': 'unit_sprites/sicily_gondor_yeomen_archers_ug3_sprite.spr',
    'dismounted_armored_clerg': 'unit_sprites/denmark_Dismounted_Armored_Clergy_sprite.spr',
    'dismounted_armored_clerg_ug1': 'unit_sprites/denmark_Dismounted_Armored_Clergy_ug1_sprite.spr',
    'polish_knight': 'unit_sprites/poland_Polish_Knights_sprite.spr',
    'polish_knight_ug1': 'unit_sprites/poland_Polish_Knights_ug1_sprite.spr',
    'polish_noble': 'unit_sprites/poland_Polish_Nobles_sprite.spr',
    'polish_noble_ug1': 'unit_sprites/poland_Polish_Nobles_ug1_sprite.spr',
    'dismounted_polish_noble_ug1': 'unit_sprites/poland_Dismounted_Polish_Nobles_ug1_sprite.spr',
    'heavy_hussars': 'unit_sprites/poland_Hussars_sprite.spr',
    'husaria_ref': 'unit_sprites/poland_Hussars_ug1_sprite.spr',
    'bearer_hh_rzeczpospolita': 'unit_sprites/poland_Hussars_ug1_sprite.spr',
    'bearer_hh_s_woj_mazowieckie': 'unit_sprites/poland_Hussars_ug1_sprite.spr',
    'bearer_hh_s_woj_wilenskie': 'unit_sprites/poland_Hussars_ug1_sprite.spr',
    'hajducy': 'unit_sprites/ren_tsardoms-3.0/merc_hajduks_sprite.spr',
    'wybraniecka': 'unit_sprites/poland_Arquebusiers_sprite.spr',
    'strzelcy_lit': 'unit_sprites/lithuania_Lithuanian_Arquebusiers_sprite.spr',
    'cwp_triarii_gun': 'unit_sprites/poland_Arquebusiers_ug1_sprite.spr',
    'wolosi': 'unit_sprites/merc_Serbian_Hussars_sprite.spr',
    'pomiestnaya': 'unit_sprites/russia_Boyar_Sons_sprite.spr',
    'merc_cuirassiers': 'unit_sprites/hre_Reiters_sprite.spr',
    'crusader_sergeants': 'unit_sprites/jerusalem_Templar_Sergeant_sprite.spr',
    'triarii': 'unit_sprites/Romans/Roman_Pretorian.spr',
    'privateer_infantry': 'unit_sprites/france_marine_sprite.spr',
    'privateer_infantry_upg': 'unit_sprites/france_marine1_sprite.spr',
    'pirate_mhswd': 'unit_sprites/hre_marine1_sprite.spr',
    'privateer_hussars': 'unit_sprites/hungary_Hussars_sprite.spr',
    'privateer_hussars_upg': 'unit_sprites/hungary_Hussars_ug1_sprite.spr',
    'armored_sergeants': 'unit_sprites/england_Armored_Sergeants_sprite.spr',
    'se_bodyguard': 'unit_sprites/spain_SE_Bodyguard_sprite.spr',
}
ALWAYS_MESH = {'elephant_crew3', 'elephant_crew4', 'mount_sauron', 'balrog'}
Y1648 = {'unit_models/_units/y1648/unit_sprites/musketiere_sprite.spr': 'unit_sprites/musketiere_sprite.spr',
         'unit_models/_units/y1648/unit_sprites/kanoniere_sprite.spr': 'unit_sprites/kanoniere_sprite.spr'}
GEMINA = ('../DBM/data/unit_sprites/Romans', 'data/unit_sprites/Romans', 'Roman_Signifer_Gemina')


def file_index():
    have = {}
    for root, _, fs in os.walk('data/unit_sprites'):
        for f in fs:
            p = os.path.join(root, f).replace(chr(92), '/')[5:]
            have[p.lower()] = p
    pat = re.compile(rb'unit_sprites[\\/][A-Za-z0-9_ ./\\-]+?\.(?:spr|texture)', re.I)
    import mmap, glob
    for p in glob.glob(PACKS + '/data_*.pack'):
        with open(p, 'rb') as f:
            mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
            for m in pat.finditer(mm):
                s = m.group().decode('latin-1').replace(chr(92), '/')
                have.setdefault(s.lower(), s)
    return have


def S(s):
    return f"{len(s)} {s}" if s else "0"


def main(apply):
    have = file_index()
    gem_src = os.path.join(GEMINA[0], GEMINA[2] + '.spr')
    gem_files = [GEMINA[2] + '.spr'] + [f'{GEMINA[2]}_{i:03d}.texture' for i in range(3)]
    for f in gem_files:
        assert os.path.exists(os.path.join(GEMINA[0], f)), f
        have[('unit_sprites/Romans/' + f).lower()] = 'unit_sprites/Romans/' + f

    def valid(c):
        c = c.lower()
        return c in have and c[:-4] + '_000.texture' in have

    st = os.stat(MDB)
    t = open(MDB, encoding='latin-1', newline='').read()
    _, _, E = modeldb.parse(t)
    casing = {}
    for e in E:
        for _, _, _, c in e['tex']:
            if c:
                casing.setdefault(c.lower(), c)

    edits = []   # (span_start, span_end, new_text)
    log = []
    for e in E:
        n = e['name'].lower()
        old = t[e['span'][0]:e['span'][1]]
        new = old
        if n in ALWAYS_MESH:
            e2 = dict(e)
            e2['lods'] = e['lods'][:-1] + [(e['lods'][-1][0], 1000000)]
            e2['tex'] = [(f, a, b, '' if c.lower() == DOG else c) for f, a, b, c in e['tex']]
            assert modeldb.emit(e).strip() == old.strip(), 'emit round-trip differs for ' + n
            new = modeldb.emit(e2)
            log.append(f'{e["name"]}: always mesh (last LOD 1000000), dog sprite cleared')
        else:
            dog_lines = [c for _, _, _, c in e['tex'] if c.lower() == DOG]
            if dog_lines and 'dog' not in n:
                own = collections.Counter(c for _, _, _, c in e['tex'] if c and c.lower() != DOG and valid(c))
                donor = own.most_common(1)[0][0] if own else MAP.get(n)
                if donor:
                    donor = casing.get(donor.lower(), have.get(donor.lower(), donor))
                    assert valid(donor), (n, donor)
                    new = new.replace(S(dog_lines[0]), S(donor))
                    log.append(f'{e["name"]}: {len(dog_lines)} dog lines -> {donor}' + (' (own)' if own else ''))
                else:
                    log.append(f'{e["name"]}: NO DONOR, {len(dog_lines)} dog lines left')
            for c in {c for _, _, _, c in e['tex'] if c and c.lower() in Y1648}:
                new = new.replace(S(c), S(Y1648[c.lower()]))
                log.append(f'{e["name"]}: {c} -> {Y1648[c.lower()]}')
        if new != old:
            edits.append((e['span'][0], e['span'][1], new))

    for l in log:
        print(l)
    print(f'{len(edits)} entries changed')
    missing = sorted({e['name'] for e in E if e['name'].lower() in MAP and not any(e['name'] in l for l in log)})
    if missing:
        print('MAP entries not applied:', missing)
    if not apply:
        return
    out = t
    for s, e_, new in sorted(edits, reverse=True):
        out = out[:s] + new + out[e_:]
    _, _, E2 = modeldb.parse(out)
    assert len(E2) == len(E)
    os.makedirs(BACKUP, exist_ok=True)
    shutil.copy2(MDB, os.path.join(BACKUP, 'battle_models.modeldb'))
    if os.stat(MDB).st_mtime != st.st_mtime:
        sys.exit('modeldb changed on disk while running - nothing written')
    open(MDB, 'w', encoding='latin-1', newline='').write(out)
    os.makedirs(GEMINA[1], exist_ok=True)
    for f in gem_files:
        dst = os.path.join(GEMINA[1], f)
        if not os.path.exists(dst):
            shutil.copy2(os.path.join(GEMINA[0], f), dst)
    print('written; backup in', BACKUP)


if __name__ == '__main__':
    main('--apply' in sys.argv)
