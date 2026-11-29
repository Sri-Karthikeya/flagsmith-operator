"""generate_report: no secrets, findings and assumptions kept apart."""


import unittest

from tests import support


class ReportTests(support.Sandbox):
    def make_scan(self) -> str:
        proc = self.script("find_flag_references.py", "--root", str(support.ROOT / "tests/fixtures/demo-app"),
                           "--flag", "new-checkout", "--flag", "legacy-export", "--json")
        path = self.tmp / "scan.json"
        path.write_text(proc.stdout)
        return str(path)

    def test_stale_report_sections_and_caveats(self) -> None:
        proc = self.script("generate_report.py", "--kind", "stale", "--scan", self.make_scan())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = proc.stdout
        self.assertLess(text.index("## FINDINGS"), text.index("## ASSUMPTIONS"))
        self.assertIn("legacy-export", text)
        self.assertIn("candidates for review", text)
        self.assertIn("another service, repository or script", text)
        self.assertNotIn("is stale", text)

    def test_stale_report_orders_candidates_first(self) -> None:
        text = self.script("generate_report.py", "--kind", "stale", "--scan", self.make_scan()).stdout
        self.assertLess(text.index("legacy-export"), text.index("new-checkout"))

    def test_operation_report_with_snapshot(self) -> None:
        sid = self.parse(self.script("snapshot.py", "--feature", "new-checkout",
                                     "--operation", "feature.archive").stdout)["snapshot_id"]
        proc = self.script("generate_report.py", "--kind", "operation", "--snapshot", sid,
                           "--finding", "error spike at 10:02", "--assumption", "the flag caused it",
                           "--next", "fix the code")
        text = proc.stdout
        findings = text[text.index("## FINDINGS"):text.index("## ASSUMPTIONS")]
        assumptions = text[text.index("## ASSUMPTIONS"):text.index("## Undo")]
        self.assertIn("error spike at 10:02", findings)
        self.assertNotIn("the flag caused it", findings)
        self.assertIn("the flag caused it", assumptions)
        self.assertIn("Restorable: NO", text)

    def test_reports_contain_no_secrets(self) -> None:
        sid = self.parse(self.script("snapshot.py", "--feature", "new-checkout").stdout)["snapshot_id"]
        proc = self.script("generate_report.py", "--kind", "operation", "--snapshot", sid,
                           "--finding", "log said FLAGSMITH_API_KEY=supersecret99 and Token 0123456789abcdef0123456789abcdef")
        self.assertNotIn("supersecret99", proc.stdout)
        self.assertNotIn("0123456789abcdef0123", proc.stdout)

    def test_out_file_written(self) -> None:
        out = self.tmp / "r.md"
        proc = self.script("generate_report.py", "--kind", "operation", "--out", str(out))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("# Operation report", out.read_text())

    def test_missing_inputs(self) -> None:
        self.assertEqual(self.script("generate_report.py", "--kind", "stale", "--scan", "/nope.json").returncode, 1)
        self.assertEqual(self.script("generate_report.py", "--kind", "stale").returncode, 2)
        bad = self.script("generate_report.py", "--kind", "operation", "--snapshot", "20261128T101500Z-1a2b3c4d")
        self.assertEqual(bad.returncode, 1)


if __name__ == "__main__":
    unittest.main()
