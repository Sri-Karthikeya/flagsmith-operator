"""output: compact key=value lines and the approval plan block."""

import json
import unittest

from tests import support  # noqa: F401
from lib import output


class OutputTests(unittest.TestCase):
    def test_kv_formats_values(self) -> None:
        text = output.kv([("a", True), ("b", None), ("c", "two words"), ("d", 5), ("e", "")])
        self.assertEqual(text.splitlines(), ["a=true", "b=none", 'c="two words"', "d=5", 'e=""'])

    def test_kv_redacts(self) -> None:
        self.assertNotIn("supersecret99", output.kv([("x", "FLAGSMITH_API_KEY=supersecret99")]))

    def test_emit_json(self) -> None:
        import io
        from contextlib import redirect_stdout

        buf = io.StringIO()
        with redirect_stdout(buf):
            output.emit([("a", 1), ("token", "abcdef123456")], as_json=True)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["a"], 1)
        self.assertEqual(data["token"], "[REDACTED]")

    def test_risk_labels(self) -> None:
        self.assertTrue(output.risk_label("yes").startswith("HIGH"))
        self.assertTrue(output.risk_label("unknown").startswith("HIGH"))
        self.assertTrue(output.risk_label("no").startswith("LOW"))

    def test_plan_block_has_every_required_part(self) -> None:
        block = output.plan_block(
            project="p", environment="Production", resource="flag x", change="disable x",
            production="yes", undo="restore.py", commands=["flagsmith flag disable x"],
        )
        for needle in ("project:", "environment:", "resource:", "change:", "risk:", "undo:",
                       "$ flagsmith flag disable x", "HIGH", output.PLAN_OPEN, output.PLAN_CLOSE):
            self.assertIn(needle, block)
        self.assertIn('Reply "yes"', block)


if __name__ == "__main__":
    unittest.main()
