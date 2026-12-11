import json
import sys
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

TK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TK))
GAME = TK.parent.parent

from unitlib import server  # noqa: E402


def get(base, path, **q):
    url = base + path + ("?" + urllib.parse.urlencode(q) if q else "")
    try:
        with urllib.request.urlopen(url, timeout=300) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), e.read()


class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = server.make_server(GAME, port=0)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        cls.t = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.t.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def test_index_page(self):
        code, ctype, body = get(self.base, "/")
        self.assertEqual(code, 200)
        self.assertIn("text/html", ctype)
        self.assertIn(b"model3d.js", body)

    # Fixtures come from the two sources every install has: SS6.3 (the live mod) and Vanilla (the base game,
    # read from its packs, never changes). The UnitLibrary is the user's and is often empty, so no test may
    # name a library mod (DBM / MEDM_1185 were deleted 2026-12; the tests that named them failed for weeks).
    MODEL = "Dismounted_Feudal_Knights"          # Vanilla modeldb entry: skinned, MTW2_Swordsman first

    def test_api_units_all_sources(self):
        code, _c, body = get(self.base, "/api/sources")
        names = [s["name"] for s in json.loads(body)]
        lib = GAME / "UnitLibrary"
        gathered = [p.name for p in lib.iterdir() if (p / "library.json").is_file()] if lib.is_dir() else []
        for want in ["SS6.3", "Vanilla"] + gathered:
            self.assertIn(want, names)
        code, _c, body = get(self.base, "/api/units")
        rows = json.loads(body)
        self.assertTrue({"SS6.3", "Vanilla"} <= {r["source"] for r in rows})
        self.assertGreater(len(rows), 2000)

    def test_card_url_roundtrip_hash_name(self):
        # a unit type with a space or apostrophe, served by type name
        code, _c, body = get(self.base, "/api/units")
        rows = json.loads(body)
        r = next(r for r in rows if (" " in r["type"] or "'" in r["type"]) and r["card"])
        code, ctype, png = get(self.base, "/card", source=r["source"], type=r["type"], kind="card")
        self.assertEqual(code, 200)
        self.assertEqual(png[:4], b"\x89PNG")
        code, _c, body = get(self.base, "/api/unit", source=r["source"], type=r["type"])
        self.assertEqual(code, 200)
        u = json.loads(body)
        self.assertEqual(u["type"], r["type"])
        self.assertIn("raw", u)

    def test_unit_model_groups(self):
        """Levels in order with their level numbers, officers, mount - for the
        side-by-side views. Checked against the unit's own EDU lines, so editing
        the unit in SS6.3 does not break the test."""
        code, _c, b = get(self.base, "/api/unit", source="SS6.3", type="Osgiliath Pikemen")
        self.assertEqual(code, 200)
        u = json.loads(b)
        g = u["groups"]

        def edu(key):
            return [line.split(None, 1)[1].strip() for line in u["raw"].splitlines() if line.split(None, 1)[:1] == [key]]
        levels = [int(x) for x in edu("armour_ug_levels")[0].split(",")]
        models = [x.strip().lower() for x in edu("armour_ug_models")[0].split(",")]
        self.assertEqual([x["level"] for x in g["levels"]], levels)
        self.assertEqual([x["model"].lower() for x in g["levels"]], models)
        self.assertEqual([o.lower() for o in g["officers"]], [o.lower() for o in edu("officer")])
        self.assertTrue(g["officers"])
        code, _c, b = get(self.base, "/api/unit", source="Vanilla", type="Spear Militia")
        g = json.loads(b)["groups"]
        self.assertEqual([x["level"] for x in g["levels"]], [0, 1, 2, 3])
        self.assertEqual([x["model"] for x in g["levels"]],
                         ["Spear_Militia", "Spear_Militia_ug1", "Spear_Militia_ug2", "Spear_Militia_ug3"])

    def test_card_missing_404(self):
        code, _c, _b = get(self.base, "/card", source="SS6.3", type="no such unit #'x", kind="card")
        self.assertEqual(code, 404)

    def test_geometry_payload_magic(self):
        code, _c, body = get(self.base, "/api/units", source="SS6.3")
        self.assertEqual(code, 200)
        r = next(r for r in json.loads(body) if r["model_ok"])
        code, _c, body = get(self.base, "/api/model", source="SS6.3", entry=r["models"][0])
        self.assertEqual(code, 200)
        self.assertTrue(json.loads(body)["lods"])
        code, _c, body = get(self.base, "/api/model", source="Vanilla", entry=self.MODEL)
        self.assertEqual(code, 200)
        view = json.loads(body)
        self.assertTrue(view["lods"])
        code, ctype, geo = get(self.base, "/api/model/geometry", source="Vanilla", entry=self.MODEL, lod=0)
        self.assertEqual(code, 200)
        self.assertEqual(geo[:4], b"M2GT")
        skin = view["skins"][0]
        code, ctype, png = get(self.base, "/model_texture", source="Vanilla", main=skin["rel"],
                               attach=skin.get("glue", ""))
        self.assertEqual(code, 200)
        self.assertEqual(png[:4], b"\x89PNG")

    def test_path_escape_rejected(self):
        for src in ("SS6.3", "Vanilla"):
            code, _c, _b = get(self.base, "/model_texture", source=src, main="../../export_descr_unit.txt")
            self.assertEqual(code, 400, src)
        code, _c, _b = get(self.base, "/static/../unitlib/server.py")
        self.assertIn(code, (400, 404))

    def test_unknown_source_404(self):
        code, _c, _b = get(self.base, "/api/units", source="Nope")
        self.assertEqual(code, 404)

    def test_animation_list_and_one_animation(self):
        code, _c, body = get(self.base, "/api/model/anims", source="Vanilla", entry=self.MODEL)
        self.assertEqual(code, 200)
        sets = json.loads(body)["sets"]
        self.assertTrue(sets)
        first = sets[0]
        self.assertEqual(first["skeleton"], "MTW2_Swordsman")
        names = [a["name"] for a in first["actions"]]
        self.assertIn("stand_a_idle", names)
        act = first["actions"][names.index("stand_a_idle")]
        code, _c, body = get(self.base, "/api/model/anim", source="Vanilla", skel=first["skeleton"], slot=act["slot"])
        self.assertEqual(code, 200)
        anim = json.loads(body)
        self.assertGreater(len(anim["times"]), 1)
        self.assertEqual(anim["bones"][1]["name"], "bone_pelvis")
        self.assertTrue(anim["bones"][1]["rot"])
        # the skeleton's standing pelvis height, so the page can play in place
        self.assertAlmostEqual(anim["stand_height"], 0.966, delta=0.05)
        # an SS6.3 model lists its own skeletons too
        code, _c, body = get(self.base, "/api/model/anims", source="SS6.3", entry="osgiliath_pikemen")
        self.assertEqual(code, 200)
        self.assertTrue(json.loads(body)["sets"])

    def test_animation_bad_requests(self):
        code, _c, _b = get(self.base, "/api/model/anim", source="Vanilla", skel="MTW2_Swordsman", slot="x")
        self.assertEqual(code, 400)
        code, _c, _b = get(self.base, "/api/model/anim", source="Vanilla", skel="no_such_skeleton", slot=0)
        self.assertEqual(code, 404)
        code, _c, _b = get(self.base, "/api/model/anim", source="Vanilla", skel="MTW2_Swordsman", slot=5000)
        self.assertEqual(code, 404)

    def test_geometry_is_skinned(self):
        import struct
        code, _c, geo = get(self.base, "/api/model/geometry", source="Vanilla", entry=self.MODEL, lod=0)
        self.assertEqual(code, 200)
        hlen = struct.unpack_from("<I", geo, 4)[0]
        head = json.loads(geo[8:8 + hlen])
        self.assertTrue(head["skinned"])
        self.assertIn("bone_rhand", [b.lower() for b in head["bones"]])

    def test_orphans(self):
        for src in ("SS6.3", "Vanilla"):
            code, _c, body = get(self.base, "/api/orphans", source=src)
            self.assertEqual(code, 200, src)
            self.assertIsInstance(json.loads(body), list)


class FakeGameServer(unittest.TestCase):
    """Behaviour that needs a game we can edit: live SS6.3 edits, a broken source."""

    def setUp(self):
        import json as _j
        from unittest import mock
        from tests.test_index import fake_game
        from unitlib import index
        self.game = fake_game()
        broken = self.game / "UnitLibrary" / "Broken"
        (broken / "data").mkdir(parents=True)
        (broken / "library.json").write_text(_j.dumps({"verified": True}), encoding="utf-8")
        from unitlib import marks
        self.patches = [mock.patch.object(index, "THROTTLE", 0),
                        mock.patch.object(index, "CACHE_DIR", self.game / "cache"),
                        mock.patch.object(marks, "MARKS_FILE", self.game / "to_delete.json"),
                        mock.patch.object(marks, "HIDDEN_FILE", self.game / "hidden.json"),
                        mock.patch.object(marks, "SAME_FILE", self.game / "same_models.json"),
                        mock.patch.object(marks, "NOTES_FILE", self.game / "comments.json"),
                        mock.patch.object(marks, "TIERS_FILE", self.game / "tiers.json"),
                        mock.patch.object(marks, "TAGS_FILE", self.game / "tags.json"),
                        mock.patch.object(marks, "TAG_PREFILL_FILE", self.game / "tag_prefill.json"),
                        mock.patch.object(marks, "MODEL_TWINS_FILE", self.game / "model_twins.json")]
        for p in self.patches:
            p.start()
        self.httpd = server.make_server(self.game, port=0)
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def tearDown(self):
        self.httpd.shutdown()
        for p in self.patches:
            p.stop()

    def _post(self, path, body):
        req = urllib.request.Request(self.base + path, data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, None

    def test_marks_saved_to_json_and_removed(self):
        from unitlib import marks
        code, body = self._post("/api/marks", {"source": "FakeMod", "type": "Test Unit", "name": "Test Unit", "on": True})
        self.assertEqual(code, 200)
        saved = json.loads(marks.MARKS_FILE.read_text(encoding="utf-8"))
        self.assertEqual([(m["source"], m["type"]) for m in saved["to_delete"]], [("FakeMod", "Test Unit")])
        code, _c, b = get(self.base, "/api/marks")
        self.assertEqual(json.loads(b)["to_delete"][0]["name"], "Test Unit")
        code, body = self._post("/api/marks", {"source": "FakeMod", "type": "Test Unit", "on": False})
        self.assertEqual(json.loads(marks.MARKS_FILE.read_text(encoding="utf-8"))["to_delete"], [])

    def test_comment_saved_updated_and_cleared(self):
        from unitlib import marks
        code, _ = self._post("/api/notes", {"source": "FakeMod", "type": "Test Unit", "name": "Test", "comment": " wrong horse "})
        self.assertEqual(code, 200)
        code, _ = self._post("/api/notes", {"source": "FakeMod", "type": "test unit", "comment": "wrong horse, fix"})
        code, _c, b = get(self.base, "/api/notes")
        self.assertEqual([(c["type"], c["comment"]) for c in json.loads(b)["comments"]], [("test unit", "wrong horse, fix")])
        self._post("/api/notes", {"source": "FakeMod", "type": "Test Unit", "comment": "  "})
        self.assertEqual(json.loads(marks.NOTES_FILE.read_text(encoding="utf-8"))["comments"], [])
        code, _ = self._post("/api/notes", {"type": "Test Unit", "comment": "x"})
        self.assertEqual(code, 400)

    def test_tier_pick_saved_replaced_and_cleared(self):
        from unitlib import marks
        code, _ = self._post("/api/tiers", {"source": "FakeMod", "type": "Test Unit", "name": "Test", "tier": "elite"})
        self.assertEqual(code, 200)
        code, _ = self._post("/api/tiers", {"source": "FakeMod", "type": "test unit", "tier": "royal"})
        self.assertEqual(code, 200)
        code, _c, b = get(self.base, "/api/tiers")
        self.assertEqual([(t["type"], t["tier"]) for t in json.loads(b)["tiers"]], [("test unit", "royal")])
        self._post("/api/tiers", {"source": "FakeMod", "type": "Test Unit", "tier": ""})
        self.assertEqual(json.loads(marks.TIERS_FILE.read_text(encoding="utf-8"))["tiers"], [])
        code, _ = self._post("/api/tiers", {"source": "FakeMod", "type": "Test Unit", "tier": "legendary"})
        self.assertEqual(code, 400)
        code, _ = self._post("/api/tiers", {"type": "Test Unit", "tier": "elite"})
        self.assertEqual(code, 400)

    def _tag(self, **kw):
        body = {"source": "FakeMod", "type": "Test Unit", "name": "Test"}
        body.update(kw)
        return self._post("/api/tags", body)[0]

    def _picks(self):
        return sorted((t["type"], t["group"], t["value"]) for t in json.loads(get(self.base, "/api/tags")[2])["tags"])

    def test_tag_pick_saved_replaced_and_cleared(self):
        from unitlib import marks
        self.assertEqual(self._tag(group="armour", value="leather"), 200)
        self.assertEqual(self._tag(group="helmet", value="full"), 200)
        self.assertEqual(self._tag(type="test unit", group="armour", value="Plate"), 200)   # replaces, any case
        self.assertEqual(self._picks(), [("Test Unit", "helmet", "full"), ("test unit", "armour", "plate")])
        self.assertEqual(self._tag(group="armour", value=""), 200)                          # empty value = no pick
        saved = json.loads(marks.TAGS_FILE.read_text(encoding="utf-8"))["tags"]
        self.assertEqual([(t["group"], t["value"]) for t in saved], [("helmet", "full")])

    def test_tag_pick_rejects_what_is_not_on_the_list(self):
        self.assertEqual(self._tag(group="armour", value="adamantium"), 400)
        self.assertEqual(self._tag(group="haircut", value="short"), 400)
        self.assertEqual(self._tag(group="armour", value="superheavy"), 400)     # the first set of values is gone
        self.assertEqual(self._tag(group="social", value="bravo"), 400)
        self.assertEqual(self._tag(group="training", value="knight"), 400)
        self.assertEqual(self._post("/api/tags", {"type": "Test Unit", "group": "armour", "value": "light"})[0], 400)
        self.assertEqual(self._picks(), [])

    def test_nation_is_free_text(self):
        self.assertEqual(self._tag(group="nation", value="  Snow Orcs "), 200)
        self.assertEqual(self._picks(), [("Test Unit", "nation", "Snow Orcs")])
        self.assertEqual(self._tag(group="nation", value="x" * 61), 400)

    def test_tags_answer_carries_the_groups_and_the_prefill(self):
        from unitlib import marks
        marks.TAG_PREFILL_FILE.write_text(json.dumps(
            {"source": "FakeMod", "units": {"test unit": {"armour": "leather", "nation": "Gondor"}}}), encoding="utf-8")
        data = json.loads(get(self.base, "/api/tags")[2])
        self.assertEqual([g["id"] for g in data["groups"]],
                         ["armour", "helmet", "social", "kind", "level", "homeland", "species", "nation"])
        armour = data["groups"][0]
        self.assertEqual(armour["label"], "Armor")
        self.assertEqual([v["id"] for v in armour["values"]],
                         ["none", "leather", "chainmail", "scaled", "lamellar", "halfplate", "plate", "advplate"])
        self.assertEqual([v["label"] for v in armour["values"]][::7], ["No Armor", "Advanced Plate"])
        values = {g["id"]: [v["id"] for v in g["values"] or []] for g in data["groups"]}
        self.assertEqual(values["helmet"], ["none", "cap", "half", "full", "advanced"])
        self.assertEqual(values["social"], ["slave", "peasant", "citizen", "sellsword", "soldier", "noble"])
        self.assertEqual(values["kind"], ["none", "militia", "professional", "oldguard"])
        self.assertEqual(values["level"], ["none", "recruit", "professional", "veteran", "elite"])
        self.assertEqual([g["label"] for g in data["groups"]][3:5], ["Training kind", "Training level"])
        self.assertIsNone(data["groups"][-1]["values"])                                      # nation: free text
        self.assertEqual(data["prefill"]["source"], "FakeMod")
        self.assertEqual(data["prefill"]["units"]["test unit"], {"armour": "leather", "nation": "Gondor"})

    def test_picks_of_values_that_no_longer_exist_are_not_served(self):
        from unitlib import marks
        old = [{"source": "FakeMod", "type": "A", "name": "A", "group": "armour", "value": "superheavy"},
               {"source": "FakeMod", "type": "A", "name": "A", "group": "training", "value": "knight"},
               {"source": "FakeMod", "type": "A", "name": "A", "group": "helmet", "value": "full"},
               {"source": "FakeMod", "type": "A", "name": "A", "group": "nation", "value": "Gondor"}]
        marks.TAGS_FILE.write_text(json.dumps({"tags": old}), encoding="utf-8")
        self.assertEqual(self._picks(), [("A", "helmet", "full"), ("A", "nation", "Gondor")])

    def test_armour_levels_get_their_own_armour_and_helmet(self):
        from unittest import mock
        from unitlib import marks
        levels = {"levels": [{"level": 0, "model": "a"}, {"level": 1, "model": "A"}, {"level": 3, "model": "b"}],
                  "officers": [], "mount": ""}
        marks.TAG_PREFILL_FILE.write_text(json.dumps(
            {"source": "SS6.3", "units": {"test unit": {"armour": "chainmail", "helmet": "half"}}}), encoding="utf-8")
        with mock.patch.object(server, "_groups", return_value=levels):
            d = json.loads(get(self.base, "/api/unit", source="SS6.3", type="Test Unit")[2])
            self.assertEqual(d["tag_levels"], [{"idx": 0, "level": 0, "model": "a"}, {"idx": 2, "level": 3, "model": "b"}])
            self.assertEqual(d["tag_guess"], {"armour": "chainmail", "helmet": "half",
                                              "armour@2": "scaled", "helmet@2": "half"})
            # a pick answers with the unit's guesses as they are now: the base moved, so the upgrade moves
            code, body = self._post("/api/tags", {"source": "SS6.3", "type": "Test Unit", "group": "armour", "value": "plate"})
            self.assertEqual((code, body["guess"]["armour@2"], body["guess"]["helmet@2"]), (200, "advplate", "advanced"))
            code, body = self._post("/api/tags", {"source": "SS6.3", "type": "Test Unit", "group": "armour@2", "value": "Plate"})
            self.assertEqual((code, body["guess"]["helmet@2"]), (200, "full"))
        saved = json.loads(marks.TAGS_FILE.read_text(encoding="utf-8"))["tags"]
        self.assertEqual(sorted((t["group"], t["value"]) for t in saved), [("armour", "plate"), ("armour@2", "plate")])

    def test_a_level_claude_looked_at_is_served_as_its_guess(self):
        from unittest import mock
        from unitlib import marks
        levels = {"levels": [{"level": 0, "model": "a"}, {"level": 3, "model": "b"}], "officers": [], "mount": ""}
        marks.TAG_PREFILL_FILE.write_text(json.dumps(
            {"source": "SS6.3", "units": {"test unit": {"armour": "chainmail", "helmet": "half",
                                                        "armour@1": "scaled", "helmet@1": "none"}}}), encoding="utf-8")
        with mock.patch.object(server, "_groups", return_value=levels):
            d = json.loads(get(self.base, "/api/unit", source="SS6.3", type="Test Unit")[2])
        self.assertEqual((d["tag_guess"]["armour@1"], d["tag_guess"]["helmet@1"]), ("scaled", "none"))

    def test_prefill_carries_the_rows_claude_is_unsure_of(self):
        from unitlib import marks
        marks.TAG_PREFILL_FILE.write_text(json.dumps(
            {"source": "SS6.3", "units": {"test unit": {"armour": "chainmail"}},
             "unsure": {"Test Unit": ["armour", "helmet@2", 5], "other": "armour"}}), encoding="utf-8")
        data = json.loads(get(self.base, "/api/tags")[2])
        self.assertEqual(data["prefill"]["unsure"], {"test unit": ["armour", "helmet@2"]})

    def _same_body(self, unsure=None):
        """Test Unit (models gun, then gun_upg) and Other Unit (model halberd) share a body: gun = halberd"""
        from unittest import mock
        from unitlib import marks
        marks.TAG_PREFILL_FILE.write_text(json.dumps(
            {"source": "SS6.3", "units": {"test unit": {"armour": "leather", "helmet": "cap", "social": "peasant"}},
             "unsure": unsure or {}}), encoding="utf-8")
        marks.MODEL_TWINS_FILE.write_text(json.dumps(
            {"source": "SS6.3", "twin": {"Gun": "b1", "halberd": "b1"}}), encoding="utf-8")
        runs = {"test unit": [{"idx": 0, "level": 0, "model": "gun"}, {"idx": 1, "level": 2, "model": "gun_upg"}],
                "other unit": [{"idx": 0, "level": 0, "model": "halberd"}]}
        levels = {"levels": [{"level": 0, "model": "gun"}, {"level": 2, "model": "gun_upg"}], "officers": [], "mount": ""}
        return (mock.patch.object(server.State, "runs", return_value=runs),
                mock.patch.object(server, "_groups", return_value=levels))

    def _pick_on_other(self, group, value):
        from unitlib import marks
        marks.set_tag("SS6.3", "Other Unit", "Hunters Halberd", group, value)

    def test_a_pick_on_a_unit_with_the_same_body_is_the_guess(self):
        # user 2026-12-08: "all hunters' order units share the same base model/textureset ... So i end up setting
        # up the same relations over and over"
        a, b = self._same_body()
        with a, b:
            self._pick_on_other("armour", "plate")
            self._pick_on_other("social", "noble")
            d = json.loads(get(self.base, "/api/unit", source="SS6.3", type="Test Unit")[2])
        self.assertEqual(d["tag_guess"], {"armour": "plate", "helmet": "cap", "social": "noble",
                                          "armour@1": "advplate", "helmet@1": "advanced"})      # the upgrade follows
        self.assertEqual(d["tag_from"], {"armour": "Hunters Halberd", "social": "Hunters Halberd"})

    def test_a_shared_guess_settles_an_unsure_row(self):
        a, b = self._same_body(unsure={"test unit": ["armour", "helmet", "social"]})
        with a, b:
            self.assertEqual(json.loads(get(self.base, "/api/tags")[2])["prefill"]["unsure"],
                             {"test unit": ["armour", "helmet", "social"]})
            code, body = self._post("/api/tags", {"source": "SS6.3", "type": "Other Unit", "name": "Hunters Halberd",
                                                  "group": "armour", "value": "plate"})
            self.assertEqual((code, body["unsure"]), (200, {"test unit": ["helmet", "social"]}))
            self._pick_on_other("helmet", "full")
            self._pick_on_other("social", "noble")
            self.assertEqual(json.loads(get(self.base, "/api/tags")[2])["prefill"]["unsure"], {})

    def test_a_pick_answers_with_where_the_guesses_come_from(self):
        a, b = self._same_body()
        with a, b:
            self._pick_on_other("armour", "plate")
            code, body = self._post("/api/tags", {"source": "SS6.3", "type": "Test Unit", "group": "helmet", "value": "full"})
        self.assertEqual((code, body["guess"]["armour"], body["from"]), (200, "plate", {"armour": "Hunters Halberd"}))

    def test_twins_of_another_source_or_a_broken_file_do_not_count(self):
        from unitlib import marks
        a, b = self._same_body()
        with a, b:
            self._pick_on_other("armour", "plate")
            marks.MODEL_TWINS_FILE.write_text(json.dumps({"source": "FakeMod", "twin": {"gun": "b1", "halberd": "b1"}}),
                                              encoding="utf-8")
            d = json.loads(get(self.base, "/api/unit", source="SS6.3", type="Test Unit")[2])
            self.assertEqual((d["tag_guess"]["armour"], d["tag_from"]), ("leather", {}))
            marks.MODEL_TWINS_FILE.write_text("{not json", encoding="utf-8")
            d = json.loads(get(self.base, "/api/unit", source="SS6.3", type="Test Unit")[2])
            self.assertEqual((d["tag_guess"]["armour"], d["tag_from"]), ("leather", {}))
        self.assertEqual(marks.load_model_twins(), {"source": "", "twin": {}})

    def test_every_unit_has_its_armour_level_models(self):
        runs = self.httpd.RequestHandlerClass.state.runs(self.httpd.RequestHandlerClass.state.source("SS6.3"))
        self.assertEqual(runs["test unit"], [{"idx": 0, "level": 0, "model": "test_model"}])

    def test_level_rows_only_for_armour_and_helmet(self):
        self.assertEqual(self._tag(group="armour@2", value="plate"), 200)
        self.assertEqual(self._tag(group="helmet@1", value="cap"), 200)
        for group, value in (("armour@0", "plate"), ("armour@x", "plate"), ("social@2", "noble"),
                             ("nation@1", "Gondor"), ("armour@2", "full")):
            self.assertEqual(self._tag(group=group, value=value), 400, group)
        data = json.loads(get(self.base, "/api/tags")[2])
        self.assertEqual([g["id"] for g in data["groups"] if g.get("per_level")], ["armour", "helmet"])

    def test_tags_answer_without_a_prefill_file(self):
        data = json.loads(get(self.base, "/api/tags")[2])
        self.assertEqual(data["prefill"], {"source": "", "units": {}, "unsure": {}})
        self.assertEqual(data["tags"], [])

    def test_hidden_units_not_listed(self):
        from unitlib import marks
        marks.hide("Vanilla", "Test Unit")
        code, _c, b = get(self.base, "/api/units")
        rows = json.loads(b)
        self.assertNotIn(("Vanilla", "Test Unit"), {(r["source"], r["type"]) for r in rows})
        self.assertIn(("FakeMod", "Test Unit"), {(r["source"], r["type"]) for r in rows})

    def test_apply_marks_yeets_library_and_hides_the_rest(self):
        from unitlib import marks, yeet
        self._post("/api/marks", {"source": "FakeMod", "type": "Test Unit", "on": True})
        self._post("/api/marks", {"source": "Vanilla", "type": "Test Unit", "on": True})
        res = yeet.apply_marks(self.game)
        self.assertEqual(res["FakeMod"]["units"], 1)
        self.assertEqual(res["Vanilla"]["hidden"], 1)
        self.assertEqual(marks.load()["to_delete"], [])
        edu = (self.game / "UnitLibrary" / "FakeMod" / "data" / "export_descr_unit.txt").read_text(encoding="latin-1")
        self.assertNotIn("type             Test Unit\n", edu)
        self.assertIn(("vanilla", "test unit"), marks.hidden_set())

    def test_same_marks_roundtrip(self):
        code, body = self._post("/api/same", {"source": "SS6.3", "type": "Test Unit", "index": 1,
                                              "model": "b", "same_as": "a", "on": True})
        self.assertEqual(code, 200)
        code, _c, b = get(self.base, "/api/same")
        self.assertEqual([(m["type"], m["index"]) for m in json.loads(b)["same"]], [("Test Unit", 1)])
        code, body = self._post("/api/same", {"source": "SS6.3", "type": "Test Unit", "index": 1,
                                              "model": "b", "same_as": "a", "on": False})
        code, _c, b = get(self.base, "/api/same")
        self.assertEqual(json.loads(b)["same"], [])
        code, _ = self._post("/api/same", {"source": "SS6.3", "type": "Test Unit"})
        self.assertEqual(code, 400)

    def test_marks_bad_body_400(self):
        code, _ = self._post("/api/marks", {"type": "x"})
        self.assertEqual(code, 400)

    def test_broken_source_reported(self):
        url = self.base + "/api/units"
        with urllib.request.urlopen(url, timeout=60) as r:
            errs = json.loads(r.headers.get("X-Source-Errors") or "{}")
            rows = json.loads(r.read())
        self.assertIn("Broken", errs)
        self.assertIn("FakeMod", {r["source"] for r in rows})

    def test_live_edit_seen_by_unit_and_card(self):
        code, _c, body = get(self.base, "/api/unit", source="SS6.3", type="Test Unit")
        self.assertEqual(code, 200)
        edu = self.game / "mods" / "SS6.3" / "data" / "export_descr_unit.txt"
        edu.write_text(edu.read_text(encoding="latin-1").replace("type             Test Unit",
                                                                 "type             Renamed Unit"),
                       encoding="latin-1")
        code, _c, body = get(self.base, "/api/unit", source="SS6.3", type="Renamed Unit")
        self.assertEqual(code, 200, body)
        code, _c, _b = get(self.base, "/api/unit", source="SS6.3", type="Test Unit")
        self.assertEqual(code, 404)

    def test_bad_lod_is_400(self):
        code, _c, _b = get(self.base, "/api/model/geometry", source="FakeMod", entry="x", lod="abc")
        self.assertEqual(code, 400)


if __name__ == "__main__":
    unittest.main()
