"""Regression cases for moves."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import treedeltabrief as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="moves"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class MovesTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("moves.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "moves.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_move_keeps_broken_link(self):
        result = check()
        self.assertEqual(result["summary"]["possible_moves"], 1)
        self.assertEqual(result["summary"]["broken_links"], 1)
        self.assertEqual(result["details"]["link_suggestions"][0]["target"], "docs/demo.txt")
        self.assertFalse(result["ok"])

    def test_duplicate_anywhere_blocks_guess(self):
        data = load()
        for key in ("before", "after"):
            extra = dict(data[key][-1], path="duplicate")
            result = check(**{key: data[key] + [extra]})
            self.assertEqual(result["details"]["possible_moves"], [])
            self.assertEqual(result["details"]["link_suggestions"], [])

    def test_skip_mode_size_and_symlink(self):
        for change in ({"mode": "100755"}, {"size": 9}, {"sha": "d" * 40}):
            rows = load()["after"]
            rows[1].update(change)
            self.assertEqual(check(after=rows)["summary"]["possible_moves"], 0)
        data = load()
        for key in ("before", "after"):
            data[key][1]["mode"] = "120000"
        self.assertEqual(check(**data)["summary"]["possible_moves"], 0)

    def test_both_endpoints_and_boolean(self):
        after = load()["after"]
        after[0]["path"] = "docs/README.md"
        repair = check(after=after)["details"]["link_suggestions"][0]
        self.assertEqual(repair["source"], "docs/README.md")
        with self.assertRaises(ValueError):
            check(detect_moves=1)
