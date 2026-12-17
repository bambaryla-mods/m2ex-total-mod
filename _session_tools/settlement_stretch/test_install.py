"""python -m unittest test_install      (needs the game's packs; works on a throwaway mod folder, about four minutes)"""
import hashlib, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import packs, stretch
VILLAGE = 'data/settlements/north_european/settlements/village/north_european_village_a'
TOWN = 'data/settlements/north_european/settlements/large_town/north_european_large_town_a'
SETTINGS = {'data/descr_walls.txt': b'a bombard_shot, 290,\r\nb bombard_shot, 290,\r\n', 'data/config_ai_battle.xml': b'<offset>100</offset>\r\n<advance-timer>2.0</advance-timer>\r\n'}


class Cycle(unittest.TestCase):
    def setUp(self):
        self.game = tempfile.mkdtemp(); self.mod = f'{self.game}/mods/M'; self.tool = f'{self.mod}/_session_tools/settlement_stretch'
        os.makedirs(self.tool)
        for f in os.listdir(HERE):
            if f.endswith('.py'): shutil.copy(f'{HERE}/{f}', self.tool)
        with open(f'{self.tool}/packs.py', 'a') as f: f.write(f'\nPACKS = {packs.PACKS!r}\n')
        own = {f'{VILLAGE}.{x}': packs.read(f'{VILLAGE}.{x}') for x in stretch.EXTS if f'{VILLAGE}.{x}' in packs.index()}
        for p, d in {**own, **SETTINGS}.items():                        # the village is loose in this mod, the town is not
            os.makedirs(os.path.dirname(f'{self.mod}/{p}'), exist_ok=True)
            with open(f'{self.mod}/{p}', 'wb') as f: f.write(d)
        self.before = self.state()

    def tearDown(self): shutil.rmtree(self.game)

    def state(self):
        out = {}
        for p, _, fs in os.walk(f'{self.mod}/data'):
            for f in fs:
                with open(f'{p}/{f}', 'rb') as h: out[os.path.relpath(f'{p}/{f}', self.mod).replace('\\', '/')] = hashlib.md5(h.read()).hexdigest()
        return out

    def run_tool(self, *a, ok=True):
        r = subprocess.run([sys.executable, 'install.py', *a], cwd=self.tool, capture_output=True, text=True)
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr); return r.stdout + r.stderr

    def apply(self, ok=True): return self.run_tool('--apply', 'north_european_village', 'north_european_large_town', ok=ok)

    def test_there_and_back(self):
        self.apply(); once = self.state()
        self.assertIn(TOWN + '.world', once); self.assertNotEqual(once[VILLAGE + '.world'], self.before[VILLAGE + '.world'])
        self.assertTrue(any('gate_anims' in p for p in once))
        self.assertNotEqual(once['data/descr_walls.txt'], self.before['data/descr_walls.txt'])
        self.apply(); self.assertEqual(self.state(), once, 'a second --apply must start from the originals')
        self.run_tool('--remove'); self.assertEqual(self.state(), self.before)
        self.assertIn('nothing is installed', self.run_tool('--remove')); self.assertEqual(self.state(), self.before)

    def test_lost_record_or_copies(self):
        self.apply(); now = self.state(); rec = f'{self.tool}/originals/installed.json'; os.rename(rec, rec + 'x')
        for a in ('--apply', '--remove'): self.assertIn('record', self.run_tool(a, ok=False))
        self.assertEqual(self.state(), now); self.assertTrue(os.path.isfile(f'{self.tool}/originals/{VILLAGE}.world'))
        shutil.rmtree(f'{self.tool}/originals')
        self.assertIn('gate animations', self.apply(ok=False)); self.assertEqual(self.state(), now)
        self.assertFalse(os.path.exists(f'{self.tool}/originals'), 'no stretched file may pass for an original')

    def test_interrupted(self):
        """killed after the copies were made and before anything was recorded or built, and once more half way"""
        os.makedirs(f'{self.tool}/originals')
        with open(f'{self.tool}/originals/installed.json', 'w') as f: f.write('{}')
        os.makedirs(os.path.dirname(f'{self.tool}/originals/{VILLAGE}'))
        with open(f'{self.tool}/originals/{VILLAGE}.world', 'wb') as f: f.write(b'half a copy')
        self.apply()
        with open(f'{self.mod}/{TOWN}.world.new', 'wb') as f: f.write(b'half a file')
        self.run_tool('--remove'); self.assertEqual(self.state(), self.before)

    def test_wrong_name(self):
        self.assertIn('no layout', self.run_tool('--apply', 'nort_european', ok=False)); self.assertEqual(self.state(), self.before)
        self.assertFalse(os.path.exists(f'{self.tool}/originals'))


class Fits(unittest.TestCase):
    def test_no_layout_is_wider_than_the_map(self):
        import install
        for n in install.layouts():
            src = install.original(n) if os.path.isdir(install.KEEP) else {x: packs.read(f'{n}.{x}') for x in ('world', 'worldpathfinding') if f'{n}.{x}' in packs.index()}
            if 'worldpathfinding' not in src: continue
            m = stretch.walk_map(src['worldpathfinding']); s = install.scale(src)
            self.assertLessEqual(stretch.patch_size(2 * max(m.w, m.h), s), install.MAP, n)


if __name__ == '__main__': unittest.main()
