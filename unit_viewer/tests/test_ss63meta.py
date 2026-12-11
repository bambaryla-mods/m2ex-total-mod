import sys
import tempfile
import unittest
from pathlib import Path

TK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TK))

from unitlib import ss63meta  # noqa: E402

GROUPS = '''return {
  groups = [
    { id = "polonus", label = "Polonus" }
    { id = "native", label = "Protectorate" }
  ]
  units = {
    ["Polish Pikes"] = ["polonus"],
    ["Rohan Riders"] = ["native", "polonus"],
    ["Quoted \\"Name\\""] = ["polonus"],
  }
}
'''
NATIONS = '''return {
  nations = {
    rohan = { label = "Rohirric", title = "Rohirric Protectorate", res = "prot_rohan", regions = ["Edoras", "Aldburg"] }
  }
}
'''
EDB = ('building barracks\n'
       '  recruit_pool "Rohan Riders" 1 0.1 2 0 requires factions { commonwealth, } and hidden_resource prot_rohan\n'
       '  recruit_pool "Gondor Pikes" 1 0.1 2 0 requires factions { commonwealth, } and hidden_resource prot_gondor\n'
       '  recruit_pool "Not Mine" 1 0.1 2 0 requires factions { rohan, } and hidden_resource prot_rohan\n'
       '  recruit_pool "Excluded" 1 0.1 2 0 requires factions { commonwealth, } and not hidden_resource prot_rohan\n')


class SS63Meta(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="unitlib_ss63meta_"))
        (self.root / "script" / "ss63").mkdir(parents=True)
        (self.root / "data").mkdir()
        (self.root / "script/ss63/recruit_groups.nut").write_text(GROUPS, encoding="latin-1")
        (self.root / "script/ss63/protectorate_data.nut").write_text(NATIONS, encoding="latin-1")
        (self.root / "data/export_descr_buildings.txt").write_text(EDB, encoding="latin-1")

    def test_groups_subregions_and_units(self):
        d = ss63meta.load(self.root)
        self.assertEqual([g["id"] for g in d["groups"]], ["polonus", "native"])
        self.assertEqual(d["units"]["polish pikes"], {"groups": ["polonus"], "regions": [], "tier": "", "tier_src": ""})
        # subregions come only from commonwealth lines, never from a "not hidden_resource" gate
        self.assertNotIn("not mine", d["units"])
        self.assertNotIn("excluded", d["units"])
        self.assertEqual(d["units"]["gondor pikes"]["regions"], ["gondor"])
        self.assertEqual(d["units"]['quoted "name"']["groups"], ["polonus"])   # escaped in the .nut
        self.assertEqual(d["units"]["rohan riders"],
                         {"groups": ["native", "polonus"], "regions": ["rohan"], "tier": "", "tier_src": ""})
        subs = {s["id"]: s for s in d["subregions"]}
        self.assertEqual(subs["rohan"], {"id": "rohan", "label": "Rohirric", "regions": ["Edoras", "Aldburg"]})
        self.assertEqual(subs["gondor"]["label"], "Gondor")          # no nations entry: title-cased id


if __name__ == "__main__":
    unittest.main()
