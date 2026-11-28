"""Content checks on the shipped skill text: safety promises must be written down."""

import re
import unittest

from tests import support

SKILL = support.ROOT / "skill" / "flagsmith-operator"


def text(rel: str) -> str:
    return (SKILL / rel).read_text(encoding="utf-8")


class ReferenceTests(unittest.TestCase):
    def test_router_table_points_to_existing_files(self) -> None:
        body = text("SKILL.md")
        for ref in re.findall(r"references/[a-z-]+\.md", body):
            self.assertTrue((SKILL / ref).is_file(), ref)
        for name in ("feature-management", "release-workflow", "incident-response",
                     "evaluation-debugging", "flag-maintenance", "safety-rules", "cli-quickref"):
            self.assertIn(f"references/{name}.md", body)

    def test_reference_files_under_200_lines(self) -> None:
        for path in (SKILL / "references").glob("*.md"):
            self.assertLess(len(path.read_text().splitlines()), 200, path.name)

    def test_persist_is_never_recommended(self) -> None:
        for path in SKILL.rglob("*.md"):
            for line in path.read_text().splitlines():
                if "--persist" in line:
                    self.assertRegex(line, r"(?i)never|not|only|stores|explicit|do not", f"{path.name}: {line}")

    def test_no_command_line_example_uses_persist(self) -> None:
        for path in SKILL.rglob("*.md"):
            for line in path.read_text().splitlines():
                self.assertNotRegex(line.strip(), r"^(\$ )?flagsmith (evaluate|eval) .*--persist", path.name)

    def test_safety_rules_cover_every_risk(self) -> None:
        rules = text("references/safety-rules.md")
        for needle in ("Wrong project or environment", "Production change", "Delete, archive", "Undo",
                       "Unverified command", "Partial failure", "Verification", "Credentials", "--persist",
                       "explicit", "Unknown target means stop"):
            self.assertIn(needle, rules)

    def test_archive_before_merge_is_refused_in_text(self) -> None:
        text_ = text("references/flag-maintenance.md")
        self.assertRegex(text_, r"(?i)refuse")
        self.assertIn("merged", text_)

    def test_skill_md_has_advisory_mode_and_approval(self) -> None:
        body = text("SKILL.md")
        self.assertIn("Advisory mode", body)
        self.assertIn("explicit", body)
        self.assertIn("preflight.py", body)

    def test_rollout_text_separates_weights_from_percentage_segments(self) -> None:
        text_ = text("references/release-workflow.md")
        self.assertIn("NOT the same", text_)
        self.assertIn("Never hand-write it", text_)

    def test_no_docs_folder_references_in_shipped_skill(self) -> None:
        for path in SKILL.rglob("*"):
            if path.is_file() and path.suffix in {".md", ".py"}:
                self.assertNotIn("docs/", path.read_text(), path.name)

    def test_no_todo_markers_in_shipped_files(self) -> None:
        for path in SKILL.rglob("*.py"):
            self.assertNotRegex(path.read_text(), r"\b(TODO|FIXME|XXX)\b", path.name)


if __name__ == "__main__":
    unittest.main()
