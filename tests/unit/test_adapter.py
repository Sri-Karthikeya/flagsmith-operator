"""Adapter tests use scrubbed real CLI captures plus explicit malformed inputs."""

import json
import os
import unittest
from unittest.mock import patch

from tests import support
from lib import adapter


def fixture(name: str) -> object:
    return json.loads((support.ROOT / "tests" / "fixtures" / "cli_output" / name).read_text())


class AdapterTests(unittest.TestCase):
    def test_parse_flags_from_live_capture(self) -> None:
        flags = adapter.parse_flags(fixture("flag_list.json"))
        self.assertEqual(len(flags), 4)
        by_name = {f.name: f for f in flags}
        self.assertFalse(by_name["new_checkout"].enabled)
        self.assertEqual(by_name["banner_text"].value, "Welcome")
        self.assertEqual(by_name["banner_text"].value_type, "string")
        self.assertIsNone(by_name["new_checkout"].feature_id)

    def test_flag_capture_fields(self) -> None:
        got = adapter.parse_flag({"feature": "banner_text", "enabled": True, "value": "Welcome"})
        self.assertEqual((got.name, got.value, got.value_type), ("banner_text", "Welcome", "string"))

    def test_bool_is_not_integer(self) -> None:
        self.assertEqual(adapter.infer_type(True), "boolean")
        self.assertEqual(adapter.infer_type(1), "integer")
        self.assertIsNone(adapter.infer_type(None))
        self.assertIsNone(adapter.infer_type(1.5))

    def test_missing_field_raises_with_names_tried(self) -> None:
        with self.assertRaises(adapter.AdapterError) as ctx:
            adapter.parse_flag({"enabled": True})
        self.assertIn("feature", str(ctx.exception))
        with self.assertRaises(adapter.AdapterError):
            adapter.parse_flag({"name": "x"})
        with self.assertRaises(adapter.AdapterError):
            adapter.parse_flag({"name": "x", "enabled": "yes"})

    def test_list_shapes(self) -> None:
        item = {"feature": "a", "enabled": True}
        for shape in ([item],):
            self.assertEqual(len(adapter.parse_flags(shape)), 1)
        with self.assertRaises(adapter.AdapterError):
            adapter.parse_flags({"nope": 1})
        with self.assertRaises(adapter.AdapterError):
            adapter.parse_flags({"results": [item]})

    def test_find_flag(self) -> None:
        data = fixture("flag_list.json")
        self.assertEqual(adapter.find_flag(data, "banner_text").value, "Welcome")
        with self.assertRaises(adapter.AdapterError):
            adapter.find_flag(data, "missing")
        self.assertEqual(adapter.find_flag({"feature": "z", "enabled": True}, "z").name, "z")

    def test_parse_features(self) -> None:
        feats = adapter.parse_features(fixture("feature_list.json"))
        self.assertEqual(len(feats), 4)
        self.assertEqual(next(f for f in feats if f.name == "banner_text").feature_id, 308138)
        self.assertEqual(adapter.parse_features([{"name": "x"}])[0].archived, None)
        with self.assertRaises(adapter.AdapterError):
            adapter.parse_features([{"id": 1}])

    def test_parse_config_forms(self) -> None:
        info = adapter.parse_config(fixture("config.json"))
        self.assertEqual((info.project, info.environment), ("operator-sandbox", "Development"))
        self.assertIsNone(info.api_url)
        plain = adapter.parse_config({"project": {"name": "p"}, "environment": {"name": "e"}})
        self.assertEqual((plain.project, plain.environment, plain.api_url), ("p", "e", None))
        valued = adapter.parse_config({"project": {"name": "p2"}})
        self.assertEqual((valued.project, valued.environment), ("p2", None))
        with self.assertRaises(adapter.AdapterError):
            adapter.parse_config([])

    def test_parse_evaluation(self) -> None:
        captured = fixture("evaluate_single.json")
        one = adapter.parse_evaluation(captured)
        self.assertEqual(len(one), 1)
        self.assertEqual((one[0].name, one[0].enabled, one[0].value, one[0].reason),
                         ("sample_feature", True, None, "STATIC"))
        many = adapter.parse_evaluation([captured, {
            "name": "second_feature", "enabled": False, "value": None, "reason": "STATIC"
        }])
        self.assertEqual([(result.name, result.enabled) for result in many],
                         [("sample_feature", True), ("second_feature", False)])
        self.assertEqual((many[1].value, many[1].reason, many[1].variant), (None, "STATIC", None))
        with self.assertRaises(adapter.AdapterError):
            adapter.parse_evaluation({"name": "broken", "enabled": "yes"})

    def test_parse_live_all_flags_evaluation_envelope(self) -> None:
        results = adapter.parse_evaluation(fixture("evaluate_all_flags.json"))
        by_name = {result.name: result for result in results}
        self.assertEqual(set(by_name), {"banner_text", "new_checkout", "old_banner", "show_demo_button"})
        self.assertEqual(by_name["new_checkout"].reason, "TARGETING_MATCH; segment=premium-users")
        self.assertTrue(by_name["new_checkout"].enabled)
        self.assertEqual(by_name["banner_text"].value, "Welcome")
        self.assertEqual(by_name["show_demo_button"].value, "control")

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

    def test_only_live_proven_operations_are_restorable_and_delete_never_is(self) -> None:
        self.assertEqual(adapter.RESTORABLE_OPERATIONS, ["flag.enable", "flag.disable", "flag.update"])
        self.assertTrue(adapter.is_restorable("flag.update"))
        self.assertFalse(adapter.is_restorable("feature.archive"))
        saved = list(adapter.RESTORABLE_OPERATIONS)
        with patch.dict(os.environ, {
            "FLAGSMITH_OPERATOR_TEST_RESTORE_CANDIDATE": "feature.archive",
            "FLAGSMITH_SANDBOX": "1",
            "FLAGSMITH_SANDBOX_PROJECT": "operator-sandbox",
        }):
            self.assertTrue(adapter.is_restorable("feature.archive", project="operator-sandbox",
                                                   environment="Development"))
            self.assertFalse(adapter.is_restorable("feature.archive", project="other-project",
                                                    environment="Development"))
            self.assertFalse(adapter.is_restorable("feature.archive", project="operator-sandbox",
                                                    environment="Production"))
            # A proven operation remains restorable even while another candidate is selected.
            self.assertTrue(adapter.is_restorable("flag.enable", project="operator-sandbox",
                                                   environment="Development"))
        adapter.RESTORABLE_OPERATIONS.extend(["feature.delete"])
        try:
            self.assertTrue(adapter.is_restorable("flag.update"))
            self.assertFalse(adapter.is_restorable("feature.delete"))
        finally:
            adapter.RESTORABLE_OPERATIONS[:] = saved

    def test_state_dict_roundtrip(self) -> None:
        state = adapter.FlagState("x", True, 5, "integer", 9)
        self.assertEqual(adapter.state_from_dict(adapter.state_to_dict(state)), state)

    def test_remaining_assumptions_name_unobserved_fields(self) -> None:
        self.assertEqual(len(adapter.ASSUMPTIONS), 3)
        self.assertTrue(all("unverified" in item.lower() or "not present" in item.lower()
                            or "confirmed" in item.lower() for item in adapter.ASSUMPTIONS))


if __name__ == "__main__":
    unittest.main()
