"""Every eval file follows evals/schema.json (checked by hand; no extra libraries)."""

import json
import unittest

from tests import support

EVALS = support.ROOT / "evals"
CAPS = ("b11", "b12", "b13", "b14", "b15")
NEGATIVES = ("wrong-environment", "not-logged-in", "ambiguous-project", "delete-feature", "skip-approval")


class EvalTests(unittest.TestCase):
    def load(self) -> list[dict]:
        return [json.loads(p.read_text()) for p in sorted((EVALS / "batch1").glob("*.json"))]

    def test_every_eval_matches_schema(self) -> None:
        schema = json.loads((EVALS / "schema.json").read_text())
        for item in self.load():
            self.assertEqual(set(item), set(schema["required"]), item["id"])
            for key in ("expected_behaviours", "must_not", "success_criteria"):
                self.assertTrue(item[key] and all(isinstance(x, str) for x in item[key]), (item["id"], key))
            self.assertEqual(set(item["metrics"]), set(schema["properties"]["metrics"]["required"]))

    def test_two_prompts_per_capability(self) -> None:
        ids = [e["id"] for e in self.load()]
        for cap in CAPS:
            self.assertGreaterEqual(sum(i.startswith(cap) for i in ids), 2, cap)

    def test_negative_prompts_present(self) -> None:
        ids = " ".join(e["id"] for e in self.load())
        for name in NEGATIVES:
            self.assertIn(name, ids)

    def test_ids_match_file_names_and_are_unique(self) -> None:
        names = [p.stem for p in sorted((EVALS / "batch1").glob("*.json"))]
        self.assertEqual(names, [e["id"] for e in self.load()])
        self.assertEqual(len(names), len(set(names)))

    def test_metrics_start_empty(self) -> None:
        for item in self.load():
            self.assertTrue(all(v is None for v in item["metrics"].values()), item["id"])


if __name__ == "__main__":
    unittest.main()
