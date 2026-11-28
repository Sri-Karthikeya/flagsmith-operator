"""context: resolve target, refuse ambiguity, classify production, read server version."""

import io
import unittest
import urllib.error

from tests import support
from lib import context


class ContextTests(support.Sandbox):
    def test_resolve_ok(self) -> None:
        ctx = context.resolve()
        self.assertEqual((ctx.project, ctx.environment), ("hackathon-sandbox", "Development"))
        self.assertEqual(ctx.production, "no")

    def test_missing_project_stops(self) -> None:
        self.set_env(FAKE_FLAGSMITH_NOPROJECT="1")
        with self.assertRaises(context.ContextError) as err:
            context.resolve()
        self.assertIn("Unknown target means stop", str(err.exception))

    def test_expected_environment_mismatch(self) -> None:
        with self.assertRaises(context.ContextError) as err:
            context.resolve(expect_environment="production")
        self.assertIn("Wrong environment", str(err.exception))
        self.assertEqual(context.resolve(expect_environment="develop").environment, "Development")

    def test_production_level(self) -> None:
        cases = {"Production": "yes", "prod-eu": "yes", "live": "yes", "Staging": "no",
                 "Development": "no", "sandbox": "no", "AbC123Key": "unknown", "": "unknown"}
        for name, expected in cases.items():
            self.assertEqual(context.production_level(name), expected, name)

    def test_production_wins_over_non_prod_words(self) -> None:
        self.assertEqual(context.production_level("prod-test-mirror"), "yes")

    def test_writes_supported(self) -> None:
        self.assertEqual(context.writes_supported((2, 263, 0)), "supported")
        self.assertEqual(context.writes_supported((2, 262, 9)), "unsupported")
        self.assertEqual(context.writes_supported((3, 0, 0)), "supported")
        self.assertEqual(context.writes_supported(None), "unknown")

    def test_fetch_server_version_parses_and_fails_soft(self) -> None:
        class Resp(io.BytesIO):
            def __enter__(self) -> "Resp":
                return self

            def __exit__(self, *exc: object) -> None:
                return None

        def good(request: object, timeout: int) -> Resp:
            return Resp(b'{"image_tag": "v2.263.1"}')

        def bad(request: object, timeout: int) -> Resp:
            raise urllib.error.URLError("offline")

        def junk(request: object, timeout: int) -> Resp:
            return Resp(b"latest")

        self.assertEqual(context.fetch_server_version("https://x.test/", opener=good), (2, 263, 1))
        self.assertIsNone(context.fetch_server_version("https://x.test", opener=bad))
        self.assertIsNone(context.fetch_server_version("https://x.test", opener=junk))


if __name__ == "__main__":
    unittest.main()
