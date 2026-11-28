"""package_skill.py: frontmatter, paths, secret scan, ZIP layout and exclusions."""

import shutil
import unittest
import zipfile
from pathlib import Path

from tests import support
import package_skill as pkg

SKILL = support.ROOT / "skill" / "flagsmith-operator"


class PackagingTests(support.Sandbox):
    def copy_skill(self) -> Path:
        dest = self.tmp / "flagsmith-operator"
        shutil.copytree(SKILL, dest, ignore=shutil.ignore_patterns("__pycache__"))
        return dest

    def edit(self, skill: Path, old: str, new: str) -> None:
        path = skill / "SKILL.md"
        path.write_text(path.read_text().replace(old, new, 1))

    def problems(self, skill: Path) -> list[str]:
        with self.assertRaises(pkg.PackageError) as ctx:
            pkg.build(skill, self.tmp / "out.zip")
        return ctx.exception.problems

    def test_real_skill_builds_with_correct_root(self) -> None:
        result = pkg.build(SKILL, self.tmp / "out.zip")
        with zipfile.ZipFile(result.out) as z:
            names = z.namelist()
        self.assertTrue(all(n.startswith("flagsmith-operator/") for n in names))
        self.assertIn("flagsmith-operator/SKILL.md", names)
        self.assertEqual(result.count, len(names))

    def test_tests_docs_evals_and_pycache_excluded(self) -> None:
        skill = self.copy_skill()
        for junk in ("tests", "docs", "evals", "scripts/__pycache__"):
            (skill / junk).mkdir(parents=True, exist_ok=True)
            (skill / junk / "x.txt").write_text("junk")
        (skill / "scripts" / "mod.pyc").write_bytes(b"x")
        with zipfile.ZipFile(pkg.build(skill, self.tmp / "o.zip").out) as z:
            joined = "\n".join(z.namelist())
        for bad in ("/tests/", "/docs/", "/evals/", "__pycache__", ".pyc"):
            self.assertNotIn(bad, joined)

    def test_zip_is_reproducible(self) -> None:
        a = pkg.build(SKILL, self.tmp / "a.zip").out.read_bytes()
        b = pkg.build(SKILL, self.tmp / "b.zip").out.read_bytes()
        self.assertEqual(a, b)

    def test_name_must_equal_folder(self) -> None:
        skill = self.copy_skill()
        self.edit(skill, "name: flagsmith-operator", "name: other-name")
        self.assertTrue(any("must equal the folder" in p for p in self.problems(skill)))

    def test_bad_names_rejected(self) -> None:
        for bad in ("Flagsmith-Operator", "flagsmith--operator", "-flagsmith-operator"):
            skill = self.copy_skill()
            self.edit(skill, "name: flagsmith-operator", f"name: {bad}")
            self.assertTrue(self.problems(skill), bad)
            shutil.rmtree(skill)

    def test_description_limit(self) -> None:
        skill = self.copy_skill()
        text = (skill / "SKILL.md").read_text().splitlines()
        text[2] = "description: " + "x" * 1025
        (skill / "SKILL.md").write_text("\n".join(text) + "\n")
        self.assertTrue(any("1-1024" in p for p in self.problems(skill)))

    def test_real_description_within_limit(self) -> None:
        meta, _ = pkg.parse_frontmatter((SKILL / "SKILL.md").read_text())
        self.assertLessEqual(len(str(meta["description"])), 1024)
        self.assertEqual(meta["name"], SKILL.name)

    def test_skill_md_size_limit(self) -> None:
        skill = self.copy_skill()
        with (skill / "SKILL.md").open("a") as f:
            f.write("filler\n" * 200)
        self.assertTrue(any("under 150" in p for p in self.problems(skill)))

    def test_real_skill_md_is_under_150_lines(self) -> None:
        _, body = pkg.parse_frontmatter((SKILL / "SKILL.md").read_text())
        self.assertLess(len(body.strip().splitlines()), 150)

    def test_missing_referenced_path_fails(self) -> None:
        skill = self.copy_skill()
        with (skill / "SKILL.md").open("a") as f:
            f.write("\nSee `references/does-not-exist.md`.\n")
        self.assertTrue(any("does-not-exist" in p for p in self.problems(skill)))

    def test_every_referenced_path_exists(self) -> None:
        self.assertEqual(pkg.check_paths(SKILL), [])

    def test_planted_fake_token_fails_build(self) -> None:
        skill = self.copy_skill()
        (skill / "references" / "leak.md").write_text("token ghp_" + "Z9y8X7w6" * 5 + "\n")
        self.assertTrue(any("looks like a secret" in p for p in self.problems(skill)))
        self.assertFalse((self.tmp / "out.zip").exists())

    def test_env_and_key_files_fail_build(self) -> None:
        for name in (".env", ".env.local", "server.pem", "id_rsa"):
            skill = self.copy_skill()
            (skill / name).write_text("x")
            self.assertTrue(any("credential file" in p for p in self.problems(skill)), name)
            shutil.rmtree(skill)

    def test_real_skill_has_no_secrets(self) -> None:
        self.assertEqual(pkg.scan_secrets(SKILL, pkg.collect_files(SKILL)), [])

    def test_main_returns_codes(self) -> None:
        self.assertEqual(pkg.main(["--out", str(self.tmp / "m.zip")]), 0)
        self.assertEqual(pkg.main(["--source", str(self.tmp / "nope"), "--out", str(self.tmp / "n.zip")]), 1)


if __name__ == "__main__":
    unittest.main()
