"""find_flag_references: used, unused, built-up names, ignored folders, binary and large files."""

import json
import unittest
from pathlib import Path

from tests import support
from lib import redact
import find_flag_references as ffr

DEMO = support.ROOT / "tests" / "fixtures" / "demo-app"


def by_flag(result: dict) -> dict:
    return {f["flag"]: f for f in result["flags"]}


class ScannerTests(support.Sandbox):
    def scan(self, root: Path, names: list[str], **kw: int) -> dict:
        return by_flag(ffr.scan(root, names, **kw))

    def test_used_flag_is_high_confidence(self) -> None:
        flags = self.scan(DEMO, ["new-checkout"])
        self.assertEqual(flags["new-checkout"]["status"], "referenced")
        self.assertEqual(flags["new-checkout"]["best_reference_confidence"], "high")
        ref = flags["new-checkout"]["refs"][0]
        self.assertEqual((ref["path"], ref["line"], ref["kind"]), ("src/checkout.js", 4, "sdk-call"))

    def test_plain_string_is_medium(self) -> None:
        f = self.scan(DEMO, ["max-items"])["max-items"]
        self.assertEqual(f["best_reference_confidence"], "medium")

    def test_unused_flag_is_candidate_but_never_high(self) -> None:
        f = self.scan(DEMO, ["legacy-export"])["legacy-export"]
        self.assertEqual(f["status"], "unreferenced-in-repo")
        self.assertIn(f["stale_confidence"], {"low", "medium"})
        self.assertNotEqual(f["stale_confidence"], "high")

    def test_built_up_name_lowers_confidence(self) -> None:
        result = ffr.scan(DEMO, ["dark-mode", "legacy-export"])
        flags = by_flag(result)
        self.assertEqual(flags["dark-mode"]["status"], "possible-dynamic")
        self.assertEqual(flags["dark-mode"]["stale_confidence"], "low")
        self.assertTrue(result["dynamic_names_in_repo"])
        self.assertEqual(flags["legacy-export"]["stale_confidence"], "low")

    def test_without_dynamic_names_unreferenced_is_medium(self) -> None:
        (self.tmp / "app.py").write_text("print('hi')\n")
        f = self.scan(self.tmp, ["gone-flag"])["gone-flag"]
        self.assertEqual(f["stale_confidence"], "medium")

    def test_ignored_folders_binary_and_large(self) -> None:
        for folder in ("node_modules/x", ".git", "dist", "build"):
            (self.tmp / folder).mkdir(parents=True)
            (self.tmp / folder / "f.js").write_text('hasFeature("hidden-flag")\n')
        (self.tmp / "bin.dat").write_bytes(b"\0\1" + b'hasFeature("hidden-flag")')
        (self.tmp / "big.js").write_text('hasFeature("hidden-flag")\n' + "x" * 3000)
        (self.tmp / "ok.js").write_text('hasFeature("shown-flag")\n')
        result = ffr.scan(self.tmp, ["hidden-flag", "shown-flag"], max_file_kb=1)
        flags = by_flag(result)
        self.assertEqual(flags["hidden-flag"]["ref_count"], 0)
        self.assertEqual(flags["shown-flag"]["ref_count"], 1)
        self.assertEqual((result["skipped_binary"], result["skipped_large"]), (1, 1))

    def test_name_inside_longer_name_is_not_a_match(self) -> None:
        (self.tmp / "a.js").write_text('hasFeature("new-checkout-v2")\n')
        self.assertEqual(self.scan(self.tmp, ["new-checkout"])["new-checkout"]["ref_count"], 0)

    def test_docs_only_give_low_mentions(self) -> None:
        (self.tmp / "n.md").write_text('We use `new-checkout` and "new-checkout".\n')
        f = self.scan(self.tmp, ["new-checkout"])["new-checkout"]
        self.assertEqual(f["status"], "mentioned-only")
        self.assertEqual(f["best_reference_confidence"], "low")

    def test_identifier_variants_are_low(self) -> None:
        (self.tmp / "a.py").write_text("NEW_CHECKOUT = True\nnewCheckout()\n")
        f = self.scan(self.tmp, ["new-checkout"])["new-checkout"]
        self.assertEqual({r["kind"] for r in f["refs"]}, {"identifier"})
        self.assertEqual(f["best_reference_confidence"], "low")

    def test_snippets_are_redacted(self) -> None:
        (self.tmp / "a.js").write_text('const k = "FLAGSMITH_API_KEY=supersecret99"; hasFeature("my-flag")\n')
        snippet = self.scan(self.tmp, ["my-flag"])["my-flag"]["refs"][0]["snippet"]
        self.assertNotIn("supersecret99", snippet)
        self.assertIn(redact.REDACTED, snippet)

    def test_cli_json_and_compact_output(self) -> None:
        proc = self.script("find_flag_references.py", "--root", str(DEMO), "--flag", "new-checkout", "--json")
        data = json.loads(proc.stdout)
        self.assertEqual(data["flags"][0]["flag"], "new-checkout")
        compact = self.script("find_flag_references.py", "--root", str(DEMO), "--flag", "legacy-export")
        self.assertIn("status=unreferenced-in-repo", compact.stdout)
        self.assertLess(len(compact.stdout.splitlines()), 10)

    def test_from_cli_uses_non_archived_features(self) -> None:
        proc = self.script("find_flag_references.py", "--root", str(DEMO), "--from-cli")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("flag=dark-mode", proc.stdout)
        self.assertNotIn("old-onboarding", proc.stdout)

    def test_usage_errors(self) -> None:
        self.assertEqual(self.script("find_flag_references.py").returncode, 2)
        self.assertEqual(self.script("find_flag_references.py", "--flag", "a", "--root", "/nope/x").returncode, 2)


if __name__ == "__main__":
    unittest.main()
