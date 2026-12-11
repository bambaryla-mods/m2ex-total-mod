"""Stat tables tab (2026-12-09, SS6.3 docs/superpowers/specs/2026-12-09-stat-tables-tab-design.md): the server side.

No test touches the real tables or runs the real generator's --write / --undo: table tests read the real folder
only; run tests use a sandbox tools folder with a stub `stat_generator` package.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

TK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TK))
GAME = TK.parent.parent
SS63 = GAME / "mods" / "SS6.3"
REAL_TABLES = SS63 / "_session_tools" / "stat_generator" / "tables"

from unitlib import stattables as ST  # noqa: E402

FIXTURE = (b"value,attack,charge,note\n"
           b"one,1,0,plain\n"
           b"two,2,  1 ,\"a, \"\"b\"\"\"\n"
           b"three,3,0,\n")


class Tables(unittest.TestCase):
    def test_read_all_tables(self):
        names = [n for _g, items in ST.GROUPS for n, _label in items]
        self.assertEqual(len(names), len(set(names)))
        for n in names:
            t = ST.read_table(REAL_TABLES, n)
            self.assertEqual(t["name"], n)
            self.assertEqual(len(t["hash"]), 40)
            if n == "men":
                self.assertEqual(t["kind"], "json")
                json.loads(t["text"])
            else:
                self.assertEqual(t["kind"], "csv")
                self.assertTrue(t["columns"] and all(len(r) == len(t["columns"]) for r in t["rows"]), n)

    def test_round_trip_is_identity(self):
        for p in sorted(REAL_TABLES.glob("*.csv")):
            t = ST.read_table(REAL_TABLES, p.stem)
            self.assertEqual(ST.serialize(p.read_bytes(), t["columns"], t["rows"]), p.read_bytes(), p.name)

    def test_untouched_rows_keep_their_bytes(self):
        cols = ["value", "attack", "charge", "note"]
        rows = [["one", "5", "0", "plain"], ["two", "2", "  1 ", 'a, "b"'], ["three", "3", "0", ""]]
        out = ST.serialize(FIXTURE, cols, rows)
        self.assertEqual(out, FIXTURE.replace(b"one,1,0,plain", b"one,5,0,plain"))

    def test_added_and_deleted_rows(self):
        cols = ["value", "attack", "charge", "note"]
        rows = [["two", "2", "  1 ", 'a, "b"'], ["three", "3", "0", ""], ["four", "4", "", "x, y"]]
        out = ST.serialize(FIXTURE, cols, rows)
        self.assertEqual(out, b"value,attack,charge,note\n" + FIXTURE.split(b"\n")[2] + b"\nthree,3,0,\n"
                         + b'four,4,,"x, y"\n')

    def test_crlf_kept(self):
        crlf = FIXTURE.replace(b"\n", b"\r\n")
        out = ST.serialize(crlf, ["value", "attack", "charge", "note"],
                           [["one", "1", "0", "plain"], ["new", "", "", ""]])
        self.assertEqual(out, b"value,attack,charge,note\r\none,1,0,plain\r\nnew,,,\r\n")

    def test_extra_cells_fold_into_the_note(self):
        """found 2026-12-09: nation.csv notes carry unquoted commas (the generator's DictReader ignores the extras)"""
        data = b"value,attack,note\none,1,a, b, c\ntwo,2,x\n"
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        (Path(d) / "base.csv").write_bytes(data)
        t = ST.read_table(d, "base")
        self.assertEqual(t["rows"][0], ["one", "1", "a, b, c"])
        self.assertEqual(ST.serialize(data, t["columns"], t["rows"]), data)
        out = ST.serialize(data, t["columns"], [["one", "2", "a, b, c"], ["two", "2", "x"]])
        self.assertEqual(out, b'value,attack,note\none,2,"a, b, c"\ntwo,2,x\n')

    def test_columns_cannot_change(self):
        with self.assertRaises(ValueError):
            ST.serialize(FIXTURE, ["value", "attack"], [])

    def test_rows_spanning_lines_are_refused(self):
        with self.assertRaises(ValueError):
            ST.serialize(b'value,note\none,"two\nlines"\n', ["value", "note"], [])

    def test_tools_dir(self):
        self.assertEqual(ST.tools_dir(SS63), SS63 / "_session_tools")
        os.environ["UV_STAT_TOOLS"] = "C:/elsewhere"
        try:
            self.assertEqual(ST.tools_dir(SS63), Path("C:/elsewhere"))
        finally:
            del os.environ["UV_STAT_TOOLS"]


STUB = r'''
import json, os, sys
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
args = sys.argv[1:]
with open(os.path.join(root, "calls.txt"), "a", encoding="utf-8") as f:
    f.write(json.dumps(args) + "\n")
def setting(name, default=""):
    p = os.path.join(root, name)
    return open(p, encoding="utf-8").read().strip() if os.path.exists(p) else default
if "--preview-json" in args:
    folder = args[args.index("--tables") + 1] if "--tables" in args else os.path.join(here, "tables")
    if setting("mode.txt") == "crash":
        sys.stderr.write("Traceback (most recent call last):\nValueError: something broke\n")
        sys.exit(1)
    if setting("mode.txt") == "garbage":
        print("not json")
        sys.exit(0)
    keys = [l.split(",")[0] for l in open(os.path.join(folder, "nation.csv"), encoding="utf-8").read().splitlines()[1:]]
    twice = sorted({k for k in keys if keys.count(k) > 1})
    if twice:
        sys.stderr.write("Traceback (most recent call last):\nValueError: nation.csv: %s is listed twice\n" % twice[0])
        sys.exit(1)
    snaga = int(next(l for l in open(os.path.join(folder, "nation.csv"), encoding="utf-8") if l.startswith("Snaga,")).split(",")[1])
    errors = [{"type": "X", "name": "X", "error": "nation 'Gone' is not in nation.csv"}] if "Gone" in keys else []
    print(json.dumps({"units": [{"type": "Crag Spearmen", "name": "Crag Spearmen", "home": "scros",
                                 "changes": {"pri_atk": [7, 5 + snaga]}}], "unit_count": 1,
                      "mercs": {"count": 0, "examples": []}, "checks": [], "notes": [], "errors": errors,
                      "reach": {"nation": {"Snaga": 23}}, "table_units": {"nation": 23}, "drift": []}))
    sys.exit(0)
print("stub ran", " ".join(args))
sys.exit(int(setting("exit.txt", "0")))
'''


class SandboxBase(unittest.TestCase):
    """a tools folder: a copy of the real tables + a stub generator; env UV_STAT_TOOLS points at it"""

    def setUp(self):
        self.tools = Path(tempfile.mkdtemp(prefix="stattab_"))
        self.addCleanup(shutil.rmtree, self.tools, True)
        pkg = self.tools / "stat_generator"
        shutil.copytree(REAL_TABLES, pkg / "tables")
        (pkg / "__init__.py").write_text("")
        (pkg / "__main__.py").write_text(STUB, encoding="utf-8")
        self.tables = pkg / "tables"
        os.environ["UV_STAT_TOOLS"] = str(self.tools)
        self.addCleanup(os.environ.pop, "UV_STAT_TOOLS", None)

    def calls(self):
        p = self.tools / "calls.txt"
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []

    def nation(self, attack="2", extra=()):
        t = ST.read_table(self.tables, "nation")
        rows = [list(r) for r in t["rows"]]
        next(r for r in rows if r[0] == "Snaga")[1] = attack
        rows += [list(x) + [""] * (len(t["columns"]) - len(x)) for x in extra]
        return {"nation": {"rows": rows}}, {"nation": t["hash"]}


class Sandbox(SandboxBase):
    def test_preview_runs_on_a_copy(self):
        before = (self.tables / "nation.csv").read_bytes()
        drafts, _h = self.nation("4")
        p = ST.preview(self.tools, drafts)
        self.assertEqual(p["units"][0]["changes"]["pri_atk"], [7, 9])
        self.assertEqual((self.tables / "nation.csv").read_bytes(), before)       # the real folder untouched
        args = self.calls()[-1]
        self.assertEqual(args[-1], "--preview-json")
        self.assertNotEqual(Path(args[args.index("--tables") + 1]), self.tables)
        self.assertFalse(Path(args[args.index("--tables") + 1]).exists())          # temp copy removed

    def test_save_writes_backs_up_and_logs_history(self):
        old = (self.tables / "nation.csv").read_bytes()
        drafts, hashes = self.nation("4")
        r = ST.save(self.tools, drafts, hashes)
        self.assertEqual(r["saved"], ["nation"])
        new = (self.tables / "nation.csv").read_bytes()
        self.assertEqual(new, old.replace(b"\nSnaga,2,", b"\nSnaga,4,", 1))
        h = ST.history(self.tools)
        self.assertEqual([e["tables"] for e in h], [["nation"]])
        self.assertEqual((ST.backup_root(self.tools) / h[0]["folder"] / "nation.csv").read_bytes(), old)

    def test_save_refuses_a_table_changed_on_disk(self):
        drafts, hashes = self.nation("4")
        p = self.tables / "nation.csv"
        p.write_bytes(p.read_bytes() + b"Late,1,,,,,,,,,,\n")
        r = ST.save(self.tools, drafts, hashes)
        self.assertEqual(r["conflict"], ["nation"])
        self.assertIn(b"Late,1", p.read_bytes())                                   # nothing overwritten

    def test_save_refuses_what_the_generator_refuses(self):
        drafts, hashes = self.nation("4", extra=[["Snaga", "1"]])
        before = (self.tables / "nation.csv").read_bytes()
        r = ST.save(self.tools, drafts, hashes)
        self.assertIn("Snaga is listed twice", r["error"])
        self.assertEqual((self.tables / "nation.csv").read_bytes(), before)
        self.assertEqual(ST.history(self.tools), [])

    def test_save_refuses_unit_errors(self):
        drafts, hashes = self.nation("4", extra=[["Gone", "1"]])
        r = ST.save(self.tools, drafts, hashes)
        self.assertEqual(len(r["errors"]), 1)
        self.assertIn("would have no numbers", r["error"])
        self.assertEqual(ST.history(self.tools), [])

    def test_write_passes_force_and_code(self):
        (self.tools / "exit.txt").write_text("2")
        r = ST.write(self.tools)
        self.assertEqual((r["code"], self.calls()[-1]), (2, ["--write"]))
        ST.write(self.tools, force=True)
        self.assertEqual(self.calls()[-1], ["--write", "--force"])
        ST.old_stats(self.tools, force=True)
        self.assertEqual(self.calls()[-1], ["--undo", "--force"])

    def test_undo_change_restores_and_writes(self):
        old = (self.tables / "nation.csv").read_bytes()
        drafts, hashes = self.nation("4")
        ST.save(self.tools, drafts, hashes)
        drafts, hashes = self.nation("6")
        ST.save(self.tools, drafts, hashes)
        r = ST.undo_change(self.tools)
        self.assertIn(b"\nSnaga,4,", (self.tables / "nation.csv").read_bytes())    # one step back
        self.assertEqual(r["write"]["code"], 0)
        self.assertEqual(self.calls()[-1], ["--write"])
        ST.undo_change(self.tools)
        self.assertEqual((self.tables / "nation.csv").read_bytes(), old)
        self.assertEqual(ST.history(self.tools), [])

    def test_undo_change_with_no_history(self):
        self.assertIn("error", ST.undo_change(self.tools))
        self.assertEqual(self.calls(), [])

    def test_generator_failure_is_a_message(self):
        (self.tools / "mode.txt").write_text("crash")
        p = ST.preview(self.tools, {})
        self.assertIn("ValueError: something broke", p["error"])
        (self.tools / "mode.txt").write_text("garbage")
        self.assertIn("not json", ST.preview(self.tools, {})["error"])

    def test_unknown_table_is_refused(self):
        self.assertIn("error", ST.preview(self.tools, {"../../evil": {"rows": []}}))

    def test_routes(self):
        import threading
        import urllib.request
        from unitlib import server
        httpd = server.make_server(GAME, port=0)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.shutdown)
        base = "http://127.0.0.1:%d" % httpd.server_address[1]

        def call(path, body=None):
            req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    return r.status, json.loads(r.read())
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read())
        code, t = call("/api/stats/tables")
        self.assertEqual(code, 200)
        self.assertIs(t["sandbox"], True)                      # UV_STAT_TOOLS is set: the browser test may run
        self.assertEqual(t["groups"][0][0], "Peoples")
        self.assertEqual(t["tables"]["nation"]["hash"], ST.read_table(self.tables, "nation")["hash"])
        drafts, hashes = self.nation("4")
        code, p = call("/api/stats/preview", {"drafts": drafts})
        self.assertEqual((code, p["units"][0]["changes"]["pri_atk"]), (200, [7, 9]))
        code, r = call("/api/stats/save", {"drafts": drafts, "hashes": {"nation": "0" * 40}})
        self.assertEqual(code, 409)
        code, r = call("/api/stats/save", {"drafts": drafts, "hashes": hashes})
        self.assertEqual((code, r["saved"]), (200, ["nation"]))
        (self.tools / "exit.txt").write_text("2")
        code, r = call("/api/stats/write", {"force": False})
        self.assertEqual((code, r["code"]), (200, 2))
        code, r = call("/api/stats/undo-change", {})
        self.assertEqual(code, 200)
        code, r = call("/api/stats/old-stats", {"force": True})
        self.assertEqual(self.calls()[-1], ["--undo", "--force"])
        # the stat routes take JSON from this viewer's own pages only (final review 2026-12-09)
        req = urllib.request.Request(base + "/api/stats/old-stats", data=b'{"force": true}',
                                     headers={"Content-Type": "text/plain"})
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req, timeout=60)
        self.assertEqual(e.exception.code, 415)
        req = urllib.request.Request(base + "/api/stats/old-stats", data=b'{"force": true}',
                                     headers={"Content-Type": "application/json", "Origin": "http://evil.example"})
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req, timeout=60)
        self.assertEqual(e.exception.code, 403)
        n = len(self.calls())
        code, r = call("/api/stats/old-stats", {"force": False})
        self.assertEqual(len(self.calls()), n + 1)             # a same-origin JSON post still runs


class Review(SandboxBase):
    """final review of the tab (2026-12-09)"""

    def test_save_rolls_back_when_a_file_cannot_be_written(self):
        drafts, hashes = self.nation("4")
        men = ST.read_table(self.tables, "men")
        drafts["men"] = {"text": men["text"].replace('"base": 60', '"base": 61')}
        hashes["men"] = men["hash"]
        before = {n: (self.tables / n).read_bytes() for n in ("nation.csv", "men.json")}
        real, calls = ST._put, []

        def put(path, data):
            calls.append(path.name)
            if len(calls) == 2:
                raise PermissionError("locked by Excel")
            real(path, data)
        ST._put = put
        try:
            r = ST.save(self.tools, drafts, hashes)
        finally:
            ST._put = real
        self.assertIn("locked by Excel", r["error"])
        self.assertEqual({n: (self.tables / n).read_bytes() for n in before}, before)
        self.assertEqual(ST.history(self.tools), [])

    def test_men_json_keeps_its_line_ending(self):
        p = self.tables / "men.json"
        p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        men = ST.read_table(self.tables, "men")
        text = men["text"].replace("\r\n", "\n").replace('"base": 60', '"base": 61')   # a textarea sends LF
        r = ST.save(self.tools, {"men": {"text": text}}, {"men": men["hash"]})
        self.assertEqual(r["saved"], ["men"])
        data = p.read_bytes()
        self.assertIn(b'"base": 61,\r\n', data)
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))

    def test_undo_refuses_tables_changed_since_the_save(self):
        drafts, hashes = self.nation("4")
        ST.save(self.tools, drafts, hashes)
        p = self.tables / "nation.csv"
        p.write_bytes(p.read_bytes() + b"ByHand,1,,,,,,,,,,\n")
        r = ST.undo_change(self.tools)
        self.assertEqual(r["changed"], ["nation"])
        self.assertIn(b"ByHand", p.read_bytes())
        self.assertEqual(len(ST.history(self.tools)), 1)
        r = ST.undo_change(self.tools, force=True)
        self.assertIn("undone", r)
        self.assertNotIn(b"ByHand", p.read_bytes())

    def test_write_refuses_unit_errors(self):
        p = self.tables / "nation.csv"
        p.write_bytes(p.read_bytes() + b"Gone,1,,,,,,,,,,\n")
        r = ST.write(self.tools, force=True)
        self.assertIn("would have no numbers", r["error"])
        self.assertEqual(len(r["errors"]), 1)
        self.assertNotIn(["--write", "--force"], self.calls())

    def test_undo_refuses_to_bring_back_unit_errors(self):
        p = self.tables / "nation.csv"
        p.write_bytes(p.read_bytes() + b"Gone,1,,,,,,,,,,\n")
        t = ST.read_table(self.tables, "nation")
        rows = [r for r in t["rows"] if r[0] != "Gone"]
        self.assertEqual(ST.save(self.tools, {"nation": {"rows": rows}}, {"nation": t["hash"]})["saved"], ["nation"])
        after = p.read_bytes()
        r = ST.undo_change(self.tools)
        self.assertIn("would have no numbers", r["error"])
        self.assertEqual(p.read_bytes(), after)
        self.assertNotIn(["--write"], self.calls())

    def test_a_step_whose_backup_is_gone_can_be_dropped(self):
        drafts, hashes = self.nation("4")
        ST.save(self.tools, drafts, hashes)
        shutil.rmtree(ST.backup_root(self.tools) / ST.history(self.tools)[0]["folder"])
        r = ST.undo_change(self.tools)
        self.assertTrue(r["missing"])
        r = ST.undo_change(self.tools, drop=True)
        self.assertEqual(r["dropped"]["tables"], ["nation"])
        self.assertEqual(ST.history(self.tools), [])

    def test_a_broken_history_is_a_message(self):
        ST.backup_root(self.tools).mkdir()
        (ST.backup_root(self.tools) / "history.json").write_text("{not json")
        h, err = ST.read_history(self.tools)
        self.assertEqual(h, [])
        self.assertIn("history.json", err)
        before = (self.tables / "nation.csv").read_bytes()
        drafts, hashes = self.nation("4")
        self.assertIn("history.json", ST.save(self.tools, drafts, hashes)["error"])
        self.assertEqual((self.tables / "nation.csv").read_bytes(), before)

    def test_a_cell_with_a_line_break_is_refused(self):
        drafts, _h = self.nation("4", extra=[["Two\nLines", "1"]])
        self.assertIn("line break", ST.preview(self.tools, drafts)["error"])


class ReviewTables(unittest.TestCase):
    def _table(self, data):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        (Path(d) / "base.csv").write_bytes(data)
        return ST.read_table(d, "base")

    def test_a_lone_quote_in_a_note_reads(self):
        data = b'value,note\none,the 12" shell\ntwo,x\n'
        t = self._table(data)
        self.assertEqual(t["rows"][0], ["one", 'the 12" shell'])
        self.assertEqual(ST.serialize(data, t["columns"], t["rows"]), data)

    def test_a_bom_table_can_be_edited(self):
        data = "\ufeffvalue,attack\none,1\n".encode("utf-8")
        t = self._table(data)
        self.assertEqual(t["columns"], ["value", "attack"])
        self.assertEqual(ST.serialize(data, t["columns"], [["one", "2"]]), "\ufeffvalue,attack\none,2\n".encode("utf-8"))


if __name__ == "__main__":
    unittest.main()
