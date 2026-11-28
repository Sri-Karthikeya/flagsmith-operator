"""adapter: every field it reads, plus a missing field. Fixtures are hand-written examples."""

import json
import unittest

from tests import support
from lib import adapter


def fixture(name: str) -> object:
    return json.loads((support.ROOT / "tests" / "fixtures" / "cli_output" / name).read_text())


class AdapterTests(unittest.TestCase):
    def test_parse_flags_from_example_fixture(self) -> None:
        flags = adapter.parse_flags(fixture("flag_list.example.json"))
        self.assertEqual(len(flags), 5)
        by_name = {f.name: f for f in flags}
        self.assertTrue(by_name["new-checkout"].enabled)
        self.assertEqual(by_name["banner-text"].value, "Welcome!")
        self.assertEqual(by_name["banner-text"].value_type, "string")
        self.assertEqual(by_name["max-items"].value_type, "integer")
        self.assertEqual(by_name["new-checkout"].feature_id, 11)

    def test_name_and_value_alternatives(self) -> None:
        self.assertEqual(adapter.parse_flag({"name": "a", "enabled": False}).name, "a")
        self.assertEqual(adapter.parse_flag({"feature_name": "b", "enabled": True}).name, "b")
        got = adapter.parse_flag({"name": "c", "enabled": True, "feature_state_value": "v"})
        self.assertEqual(got.value, "v")
        nested = adapter.parse_flag(
            {"name": "d", "enabled": True, "feature_state": {"feature_state_value": 3}}
        )
        self.assertEqual((nested.value, nested.value_type), (3, "integer"))

    def test_bool_is_not_integer(self) -> None:
        self.assertEqual(adapter.infer_type(True), "boolean")
        self.assertEqual(adapter.infer_type(1), "integer")
        self.assertIsNone(adapter.infer_type(None))
        self.assertIsNone(adapter.infer_type(1.5))

    def test_missing_field_raises_with_names_tried(self) -> None:
        with self.assertRaises(adapter.AdapterError) as ctx:
            adapter.parse_flag({"enabled": True})
        self.assertIn("name", str(ctx.exception))
        with self.assertRaises(adapter.AdapterError):
            adapter.parse_flag({"name": "x"})
        with self.assertRaises(adapter.AdapterError):
            adapter.parse_flag({"name": "x", "enabled": "yes"})

    def test_list_shapes(self) -> None:
        item = {"name": "a", "enabled": True}
        for shape in ([item], {"results": [item]}, {"flags": [item]}, {"features": [item]}, {"items": [item]}):
            self.assertEqual(len(adapter.parse_flags(shape)), 1)
        with self.assertRaises(adapter.AdapterError):
            adapter.parse_flags({"nope": 1})

    def test_find_flag(self) -> None:
        data = fixture("flag_list.example.json")
        self.assertEqual(adapter.find_flag(data, "max-items").value, 10)
        with self.assertRaises(adapter.AdapterError):
            adapter.find_flag(data, "missing")
        self.assertEqual(adapter.find_flag({"name": "z", "enabled": True}, "z").name, "z")

    def test_parse_features(self) -> None:
        feats = adapter.parse_features(fixture("feature_list.example.json"))
        archived = [f.name for f in feats if f.archived]
        self.assertEqual(archived, ["old-onboarding"])
        self.assertEqual(adapter.parse_features([{"name": "x"}])[0].archived, None)
        with self.assertRaises(adapter.AdapterError):
            adapter.parse_features([{"id": 1}])

    def test_parse_config_forms(self) -> None:
        info = adapter.parse_config(fixture("config.example.json"))
        self.assertEqual((info.project, info.environment), ("hackathon-sandbox", "Development"))
        self.assertEqual(info.api_url, "https://flagsmith.example.test")
        plain = adapter.parse_config({"project": "p", "environment": "e", "host": "h"})
        self.assertEqual((plain.project, plain.environment, plain.api_url), ("p", "e", "h"))
        valued = adapter.parse_config({"project": {"value": "p2", "source": "flagsmith.json"}})
        self.assertEqual((valued.project, valued.environment), ("p2", None))
        with self.assertRaises(adapter.AdapterError):
            adapter.parse_config([])

    def test_parse_evaluation(self) -> None:
        many = adapter.parse_evaluation(
            [{"name": "a", "enabled": True, "value": 1, "reason": "DEFAULT", "variant": "v1"}]
        )
        self.assertEqual((many[0].reason, many[0].variant), ("DEFAULT", "v1"))
        one = adapter.parse_evaluation({"name": "a", "enabled": False})
        self.assertEqual((one[0].reason, one[0].variant), (None, None))

    def test_parse_version(self) -> None:
        self.assertEqual(adapter.parse_version("flagsmith version 2.0.0"), (2, 0, 0))
        self.assertEqual(adapter.parse_version("flagsmith-cli/0.2.1 linux"), (0, 2, 1))
        self.assertEqual(adapter.parse_version("v2.263.0"), (2, 263, 0))
        self.assertIsNone(adapter.parse_version("latest"))

    def test_norm(self) -> None:
        self.assertEqual((adapter.norm(True), adapter.norm(False), adapter.norm(None), adapter.norm(10)),
                         ("true", "false", None, "10"))

    def test_restore_commands_use_documented_commands_only(self) -> None:
        on = adapter.FlagState("x", True, "hi", "string")
        self.assertEqual(
            adapter.restore_commands(on),
            [["flag", "enable", "x"], ["flag", "update", "x", "--value", "hi", "--type", "string"]],
        )
        off = adapter.FlagState("x", False)
        self.assertEqual(adapter.restore_commands(off, segment="12"), [["flag", "disable", "x", "--segment", "12"]])
        self.assertEqual(
            adapter.restore_commands(off, identifier="u1")[0], ["flag", "disable", "x", "--identifier", "u1"]
        )

    def test_restore_feature_commands(self) -> None:
        self.assertEqual(adapter.restore_feature_commands(adapter.FeatureInfo("f", archived=False)),
                         [["feature", "update", "f", "--unarchive"]])
        self.assertEqual(adapter.restore_feature_commands(adapter.FeatureInfo("f", archived=True)),
                         [["feature", "update", "f", "--archive"]])
        self.assertEqual(adapter.restore_feature_commands(adapter.FeatureInfo("f")), [])

    def test_restorable_list_starts_empty_and_delete_never_restorable(self) -> None:
        self.assertEqual(adapter.RESTORABLE_OPERATIONS, [])
        self.assertFalse(adapter.is_restorable("flag.update"))
        adapter.RESTORABLE_OPERATIONS.extend(["flag.update", "feature.delete"])
        try:
            self.assertTrue(adapter.is_restorable("flag.update"))
            self.assertFalse(adapter.is_restorable("feature.delete"))
        finally:
            adapter.RESTORABLE_OPERATIONS.clear()

    def test_state_dict_roundtrip(self) -> None:
        state = adapter.FlagState("x", True, 5, "integer", 9)
        self.assertEqual(adapter.state_from_dict(adapter.state_to_dict(state)), state)

    def test_assumptions_list_is_present(self) -> None:
        self.assertGreaterEqual(len(adapter.ASSUMPTIONS), 10)


if __name__ == "__main__":
    unittest.main()
