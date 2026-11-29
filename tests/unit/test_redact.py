"""redact: realistic token shapes are hidden; ordinary text is left alone."""

import unittest

from tests import support  # noqa: F401  (sets sys.path)
from lib import redact


class RedactTests(unittest.TestCase):
    def test_auth_header_token(self) -> None:
        text = "Authorization: Token 0123456789abcdef0123456789abcdef01234567"
        out = redact.redact(text)
        self.assertNotIn("0123456789abcdef", out)
        self.assertIn(redact.REDACTED, out)

    def test_bearer_and_jwt(self) -> None:
        jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcdefghijklmnop"
        self.assertNotIn("eyJhbGci", redact.redact(f"Bearer {jwt}"))
        self.assertNotIn("eyJhbGci", redact.redact(jwt))

    def test_github_tokens(self) -> None:
        for token in ("ghp_" + "A1b2C3d4" * 5, "github_pat_" + "a1B2c3D4e5" * 3):
            self.assertEqual(redact.redact(f"push with {token} now"), f"push with {redact.REDACTED} now")

    def test_aws_and_slack(self) -> None:
        self.assertNotIn("AKIA", redact.redact("key AKIAABCDEFGHIJKLMNOP end"))
        self.assertNotIn("xoxb-", redact.redact("xoxb-123456789012-abcdefghijkl"))

    def test_flagsmith_server_key_prefix(self) -> None:
        self.assertNotIn("abcdefghijklmnopqrstuv", redact.redact("key ser.abcdefghijklmnopqrstuv"))

    def test_flagsmith_environment_key_in_confirmation_context(self) -> None:
        output = redact.redact("Enabled checkout in environment Development (0123456789abcdef01234567)")
        self.assertEqual(output, f"Enabled checkout in environment Development ({redact.REDACTED})")

    def test_env_assignment_keeps_name_hides_value(self) -> None:
        out = redact.redact("FLAGSMITH_API_KEY=supersecretvalue123")
        self.assertEqual(out, f"FLAGSMITH_API_KEY={redact.REDACTED}")

    def test_json_secret_field(self) -> None:
        out = redact.redact('{"api_key": "abc123456", "name": "banner"}')
        self.assertIn('"name": "banner"', out)
        self.assertNotIn("abc123456", out)

    def test_placeholders_are_not_flagged(self) -> None:
        self.assertEqual(redact.find_secrets("export FLAGSMITH_API_KEY=<your-token>"), [])
        self.assertEqual(redact.find_secrets("FLAGSMITH_API_KEY=${KEY}"), [])

    def test_plain_text_untouched(self) -> None:
        text = "flag new-checkout is enabled in Development; value=10"
        self.assertEqual(redact.redact(text), text)

    def test_redact_value_recurses(self) -> None:
        data = {"a": [{"token": "xyz", "ok": "fine"}], "b": "Token 0123456789abcdef0123456789abcdef"}
        out = redact.redact_value(data)
        self.assertEqual(out["a"][0]["token"], redact.REDACTED)
        self.assertEqual(out["a"][0]["ok"], "fine")
        self.assertNotIn("0123456789abcdef", out["b"])

    def test_find_secrets_names_pattern(self) -> None:
        self.assertEqual(redact.find_secrets("x ghp_" + "b" * 36), ["github-token"])


if __name__ == "__main__":
    unittest.main()
