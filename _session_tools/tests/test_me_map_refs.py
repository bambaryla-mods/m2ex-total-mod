"""ME plan 4, Task 3: nothing live names one of the 112 removed provinces or their settlements."""
import os, re, json, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
REMOVED = os.path.join(SS, "_session_tools", "map", "me_stage", "me_removed.json")
SCAN = [("data", (".txt", ".xml")), ("script", (".nut", ".lua"))]
SKIP_DIRS = ("_backup", "animations", "unit_models", "ui", "banners", "sounds", "text")   # text: names files are staged
ALLOW = {("descr_names_lookup.txt", "Ponce")}     # a character first name (Ponce de Leon), not the settlement
TEXT_FILES = [os.path.join("data", "text", "imperial_campaign_regions_and_settlement_names.txt")]


def offenders():
    R = json.load(open(REMOVED, encoding="utf-8"))
    names = {e["prov"] for e in R["new"]} | {e["sett"] for e in R["new"]}
    pat = re.compile(r"(?<![\w])(" + "|".join(sorted((re.escape(n) for n in names), key=len, reverse=True)) + r")(?![\w])")
    out = {}
    for top, exts in SCAN:
        for root, dirs, files in os.walk(os.path.join(SS, top)):
            dirs[:] = [d for d in dirs if not d.startswith(SKIP_DIRS)]
            for f in files:
                if not f.endswith(exts) or ".bak" in f:
                    continue
                p = os.path.join(root, f)
                text = "\n".join(l for l in open(p, encoding="latin-1").read().split("\n")
                                 if not l.lstrip().startswith(";"))           # comments cannot break anything
                hits = [h for h in pat.findall(text) if (f, h) not in ALLOW]
                if hits:
                    out[os.path.relpath(p, SS)] = sorted(set(hits))[:5]
    for rel in TEXT_FILES:
        hits = pat.findall(open(os.path.join(SS, rel), encoding="utf-16").read())
        if hits:
            out[rel] = sorted(set(hits))[:5]
    return out


class TestRefs(unittest.TestCase):
    def test_no_removed_names(self):
        self.assertEqual(offenders(), {})


if __name__ == "__main__":
    unittest.main()
