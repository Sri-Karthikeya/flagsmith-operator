#!/usr/bin/env python3
"""Build dist/flagsmith-operator.zip from skill/flagsmith-operator/.

Checks, in order, and fails the build on the first group of problems:
  1. SKILL.md frontmatter (Agent Skills spec) and size limits.
  2. Every scripts/, references/ and assets/ path mentioned in the skill's markdown exists.
  3. No secrets and no .env or key files anywhere in the skill folder.
Leaves out __pycache__, tests, docs and evals. The ZIP has the flagsmith-operator/ folder at its
root and is byte-for-byte reproducible. Exit codes: 0 built; 1 validation failed; 2 usage error.
"""

from __future__ import annotations

import argparse
import re
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "skill" / "flagsmith-operator" / "scripts"))
from lib.redact import find_secrets  # noqa: E402

DEFAULT_SOURCE = ROOT / "skill" / "flagsmith-operator"
DEFAULT_OUT = ROOT / "dist" / "flagsmith-operator.zip"
EXCLUDED_DIRS = {"__pycache__", "tests", "docs", "evals", ".git", ".mypy_cache", ".ruff_cache", ".pytest_cache"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}
ALLOWED_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
PATH_RE = re.compile(r"(?:scripts|references|assets)/[A-Za-z0-9_./-]*[A-Za-z0-9_]")
SKILL_BODY_LIMIT = 150  # our own limit; the spec's hard limit is 500
REFERENCE_LIMIT = 200
ZIP_TIME = (2026, 11, 28, 0, 0, 0)


class PackageError(Exception):
    """Validation failed. ``problems`` lists every problem found."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class BuildResult:
    """What was written."""

    out: Path
    count: int
    size: int
    listing: list[str]


def parse_frontmatter(text: str) -> tuple[dict[str, object], str]:
    """Split SKILL.md into frontmatter (simple YAML subset) and body."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise PackageError(["SKILL.md must start with '---' frontmatter."])
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        raise PackageError(["SKILL.md frontmatter is not closed with '---'."]) from None
    data: dict[str, object] = {}
    current: str | None = None
    for raw in lines[1:end]:
        if not raw.strip():
            continue
        if raw.startswith((" ", "\t")):
            if current != "metadata" or not isinstance(data.get("metadata"), dict):
                raise PackageError([f"Unexpected indented line in frontmatter: {raw.strip()!r}"])
            key, _, value = raw.strip().partition(":")
            data["metadata"][key.strip()] = value.strip().strip("\"'")  # type: ignore[index]
            continue
        key, sep, value = raw.partition(":")
        if not sep:
            raise PackageError([f"Bad frontmatter line: {raw!r}"])
        key, value = key.strip(), value.strip()
        current = key
        data[key] = {} if (key == "metadata" and not value) else value.strip("\"'")
    return data, "\n".join(lines[end + 1 :])


def validate_skill_md(skill_dir: Path) -> list[str]:
    """Return problems with SKILL.md (empty list means valid)."""
    path = skill_dir / "SKILL.md"
    if not path.is_file():
        return ["SKILL.md is missing."]
    try:
        meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
    except PackageError as exc:
        return exc.problems
    problems: list[str] = []
    for key in meta:
        if key not in ALLOWED_KEYS:
            problems.append(f"Unknown frontmatter field {key!r}.")
    name = str(meta.get("name", ""))
    if not NAME_RE.match(name) or len(name) > 64:
        problems.append(f"name {name!r} must be lowercase letters, digits and single hyphens, max 64.")
    if name != skill_dir.name:
        problems.append(f"name {name!r} must equal the folder name {skill_dir.name!r}.")
    description = str(meta.get("description", ""))
    if not 1 <= len(description) <= 1024:
        problems.append(f"description must be 1-1024 characters (is {len(description)}).")
    if len(str(meta.get("compatibility", ""))) > 500:
        problems.append("compatibility must be at most 500 characters.")
    body_lines = len(body.strip().splitlines())
    if body_lines >= SKILL_BODY_LIMIT:
        problems.append(f"SKILL.md body has {body_lines} lines; keep it under {SKILL_BODY_LIMIT} (hard limit 500).")
    for ref in sorted((skill_dir / "references").glob("*.md")) if (skill_dir / "references").is_dir() else []:
        count = len(ref.read_text(encoding="utf-8").splitlines())
        if count >= REFERENCE_LIMIT:
            problems.append(f"{ref.name} has {count} lines; keep references under {REFERENCE_LIMIT}.")
    return problems


def check_paths(skill_dir: Path) -> list[str]:
    """Every scripts/, references/ or assets/ path named in the skill's markdown must exist."""
    problems: list[str] = []
    for md in sorted(skill_dir.rglob("*.md")):
        text = md.read_text(encoding="utf-8")
        for match in sorted(set(PATH_RE.findall(text))):
            if not (skill_dir / match).exists():
                problems.append(f"{md.relative_to(skill_dir)} mentions {match}, which does not exist.")
    return problems


def collect_files(skill_dir: Path) -> list[Path]:
    """All files that ship, sorted, with excluded folders and suffixes left out."""
    files: list[Path] = []
    for path in sorted(skill_dir.rglob("*")):
        rel = path.relative_to(skill_dir)
        if any(part in EXCLUDED_DIRS for part in rel.parts) or not path.is_file():
            continue
        if path.suffix in EXCLUDED_SUFFIXES:
            continue
        files.append(path)
    return files


def scan_secrets(skill_dir: Path, files: list[Path]) -> list[str]:
    """Fail on .env and key files and on text that looks like a secret."""
    problems: list[str] = []
    for path in files:
        rel = path.relative_to(skill_dir).as_posix()
        name = path.name.lower()
        if name == ".env" or name.startswith(".env.") or name.endswith((".pem", ".key", ".p12")) or name == "id_rsa":
            problems.append(f"{rel}: credential file must not ship.")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for kind in find_secrets(text):
            problems.append(f"{rel}: looks like a secret ({kind}).")
    return problems


def build(source: Path = DEFAULT_SOURCE, out: Path = DEFAULT_OUT) -> BuildResult:
    """Validate and write the ZIP. Raises PackageError listing every problem."""
    problems = validate_skill_md(source)
    if not problems:
        problems += check_paths(source)
    files = collect_files(source) if source.is_dir() else []
    problems += scan_secrets(source, files) if files else []
    if problems:
        raise PackageError(problems)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".zip.part")
    listing: list[str] = []
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            arcname = f"{source.name}/{path.relative_to(source).as_posix()}"
            info = zipfile.ZipInfo(arcname, date_time=ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if path.suffix == ".py" and path.parent.name == "scripts" else 0o644) << 16
            archive.writestr(info, path.read_bytes())
            listing.append(arcname)
    tmp.replace(out)
    return BuildResult(out, len(files), out.stat().st_size, listing)


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    try:
        result = build(args.source, args.out)
    except PackageError as exc:
        print("BUILD FAILED")
        for problem in exc.problems:
            print(f"  - {problem}")
        return 1
    print(f"built={result.out}")
    print(f"files={result.count}")
    print(f"size_bytes={result.size}")
    for item in result.listing:
        print(f"  {item}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
