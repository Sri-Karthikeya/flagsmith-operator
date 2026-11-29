"""Reader combines feature-list calls when the CLI omits archive state."""

import unittest
from unittest.mock import patch

from lib import reader


class ReadFeatureTests(unittest.TestCase):
    def test_infers_archived_when_feature_only_appears_with_include_archived(self) -> None:
        with patch.object(
            reader.cli,
            "run_json",
            side_effect=[
                [{"id": 14, "name": "old-feature"}],
                [],
            ],
        ) as run_json:
            feature = reader.read_feature("old-feature")

        self.assertTrue(feature.archived)
        self.assertEqual(feature.feature_id, 14)
        self.assertEqual(run_json.call_count, 2)

    def test_infers_active_when_feature_appears_in_regular_list(self) -> None:
        with patch.object(
            reader.cli,
            "run_json",
            side_effect=[
                [{"id": 15, "name": "active-feature"}],
                [{"id": 15, "name": "active-feature"}],
            ],
        ):
            feature = reader.read_feature("active-feature")

        self.assertFalse(feature.archived)


if __name__ == "__main__":
    unittest.main()
