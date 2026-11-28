#!/usr/bin/env python3
"""Scan a repository for flag names and report where and how each one is used.

Per flag: files, lines, kind of reference and a confidence. A match is evidence, not proof.
"No reference found" never proves a flag is stale: names can be built dynamically or used by
other services and repositories, so stale confidence is capped at 'medium'.
Skips node_modules, .git, build output, binary files and files over --max-file-kb.
Exit codes: 0 scanned; 2 usage error; 3 prerequisite missing; 4 CLI error (--from-cli only).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from lib import adapter, cli
from lib.guard import guard
from lib.output import EXIT_OK, EXIT_USAGE, kv
from lib.redact import redact, redact_value

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "dist", "build", "target", "vendor", ".venv", "venv",
    "__pycache__", ".next", ".nuxt", ".gradle", ".idea", ".flagsmith-operator", "coverage",
}
SDK_CALL = re.compile(
    r"(isFeatureEnabled|is_feature_enabled|hasFeature|has_feature|getValue|get_value|"
    r"getFeatureValue|get_feature_value|useFlags?|flagsmith|isEnabled|is_enabled)",
    re.IGNORECASE,
)
_QUOTES = "\"'`"
DOC_SUFFIXES = {".md", ".mdx", ".rst", ".txt", ".adoc"}
_CONFIDENCE_ORDER = {"high": 3, "medium": 2, "low": 1}


@dataclass(frozen=True)
class Ref:
    """One place where a flag appears."""

    flag: str
    path: str
    line: int
    kind: str  # sdk-call | string-literal | identifier | mention | dynamic-prefix
    confidence: str  # high | medium | low
    snippet: str


def name_variants(name: str) -> set[str]:
    """Code-style spellings of a flag name (snake, UPPER_SNAKE, camel). Excludes the name."""
    parts = [p for p in re.split(r"[-_.\s]+", name) if p]
    if len(parts) < 2:
        return set()
    out = {
        "_".join(p.lower() for p in parts),
        "_".join(p.upper() for p in parts),
        parts[0].lower() + "".join(p.capitalize() for p in parts[1:]),
    }
    out.discard(name)
    return out


def _exact(name: str) -> re.Pattern[str]:
    return re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(name) + r"(?![A-Za-z0-9_-])")


def _prefix_patterns(name: str) -> list[re.Pattern[str]]:
    """Patterns for a quoted prefix of ``name`` that is then built up dynamically."""
    pats: list[re.Pattern[str]] = []
    for match in re.finditer(r"[-_.:/]", name):
        prefix = name[: match.end()]
        if len(prefix) < 4 or prefix == name:
            continue
        pats.append(
            re.compile(
                "[" + _QUOTES + "]" + re.escape(prefix) + r"(?:\$\{|\{|%[sd]|[" + _QUOTES
                + r"]\s*(?:\+|\.format|%))"
            )
        )
    return pats


def classify_line(
    line: str, name: str, exact: re.Pattern[str], *, is_doc: bool = False
) -> tuple[str, str] | None:
    """Return (kind, confidence) for ``name`` on this line, or None if it is absent.

    Documentation files only ever give a low-confidence 'mention': quotes and backticks in
    prose are not code.
    """
    match = exact.search(line)
    if match:
        if is_doc:
            return ("mention", "low")
        before = line[match.start() - 1] if match.start() > 0 else ""
        after = line[match.end()] if match.end() < len(line) else ""
        if before and before == after and before in _QUOTES:
            return ("sdk-call", "high") if SDK_CALL.search(line) else ("string-literal", "medium")
        return ("mention", "low")
    for variant in name_variants(name):
        if re.search(r"(?<![A-Za-z0-9_])" + re.escape(variant) + r"(?![A-Za-z0-9_])", line):
            return ("identifier", "low")
    for pattern in _prefix_patterns(name):
        if pattern.search(line):
            return ("dynamic-prefix", "low")
    return None


def is_binary(chunk: bytes) -> bool:
    """A NUL byte in the first chunk means binary."""
    return b"\0" in chunk


def scan(root: Path, names: list[str], max_file_kb: int = 1024) -> dict[str, Any]:
    """Walk ``root`` and collect references for every name."""
    exacts = {n: _exact(n) for n in names}
    refs: dict[str, list[Ref]] = {n: [] for n in names}
    files = skipped_binary = skipped_large = 0
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for filename in sorted(filenames):
            path = Path(dirpath) / filename
            if path.is_symlink():
                continue
            try:
                if path.stat().st_size > max_file_kb * 1024:
                    skipped_large += 1
                    continue
                data = path.read_bytes()
            except OSError:
                continue
            if is_binary(data[:8192]):
                skipped_binary += 1
                continue
            files += 1
            rel = path.relative_to(root).as_posix()
            is_doc = path.suffix.lower() in DOC_SUFFIXES
            for number, line in enumerate(data.decode("utf-8", errors="replace").splitlines(), 1):
                for name in names:
                    hit = classify_line(line, name, exacts[name], is_doc=is_doc)
                    if hit:
                        refs[name].append(
                            Ref(name, rel, number, hit[0], hit[1], redact(line.strip())[:100])
                        )
    any_dynamic = any(r.kind == "dynamic-prefix" for lst in refs.values() for r in lst)
    flags = [_summarise(n, refs[n], any_dynamic) for n in names]
    return {
        "root": str(root),
        "files_scanned": files,
        "skipped_binary": skipped_binary,
        "skipped_large": skipped_large,
        "dynamic_names_in_repo": any_dynamic,
        "flags": flags,
    }


def _summarise(name: str, refs: list[Ref], any_dynamic: bool) -> dict[str, Any]:
    kinds = {r.kind for r in refs}
    if kinds & {"sdk-call", "string-literal"}:
        status, stale = "referenced", "n/a"
    elif kinds & {"identifier", "mention"}:
        status, stale = "mentioned-only", "low"
    elif "dynamic-prefix" in kinds:
        status, stale = "possible-dynamic", "low"
    else:
        status, stale = "unreferenced-in-repo", "low" if any_dynamic else "medium"
    best = max((r.confidence for r in refs), key=lambda c: _CONFIDENCE_ORDER[c], default="none")
    return {
        "flag": name,
        "status": status,
        "stale_confidence": stale,
        "best_reference_confidence": best,
        "ref_count": len(refs),
        "file_count": len({r.path for r in refs}),
        "refs": [asdict(r) for r in refs],
    }


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--root", default=".", help="repository folder (default: current folder)")
    p.add_argument("--flag", action="append", default=[], help="flag name (repeatable)")
    p.add_argument("--from-cli", action="store_true", help="use all non-archived features from the CLI")
    p.add_argument("--max-file-kb", type=int, default=1024)
    p.add_argument("--max-refs", type=int, default=5, help="evidence lines per flag with --details")
    p.add_argument("--details", action="store_true", help="also print evidence lines")
    p.add_argument("--json", action="store_true", help="print the full result as JSON")
    p.add_argument("--project")
    p.add_argument("--environment")
    return p


def run(args: argparse.Namespace) -> int:
    """Run the scan and print compact output."""
    names = list(dict.fromkeys(args.flag))
    if args.from_cli:
        data = cli.run_json(
            ["feature", "list"], scope={"project": args.project, "environment": args.environment}
        )
        names += [f.name for f in adapter.parse_features(data) if not f.archived and f.name not in names]
    if not names:
        print("error=Give --flag NAME (repeatable) or --from-cli.", file=sys.stderr)
        return EXIT_USAGE
    root = Path(args.root)
    if not root.is_dir():
        print(f"error=--root {args.root} is not a folder.", file=sys.stderr)
        return EXIT_USAGE
    result = scan(root, names, args.max_file_kb)
    if args.json:
        print(json.dumps(redact_value(result), indent=2))
        return EXIT_OK
    print(
        kv(
            [
                ("root", result["root"]),
                ("files_scanned", result["files_scanned"]),
                ("skipped_binary", result["skipped_binary"]),
                ("skipped_large", result["skipped_large"]),
                ("dynamic_names_in_repo", result["dynamic_names_in_repo"]),
            ]
        )
    )
    for item in result["flags"]:
        print(
            kv(
                [
                    ("flag", item["flag"]),
                    ("status", item["status"]),
                    ("refs", item["ref_count"]),
                    ("files", item["file_count"]),
                    ("best", item["best_reference_confidence"]),
                    ("stale_confidence", item["stale_confidence"]),
                ]
            ).replace("\n", " ")
        )
        if args.details:
            for ref in item["refs"][: args.max_refs]:
                print(f"  {ref['path']}:{ref['line']} {ref['kind']} {ref['confidence']}")
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = build_parser().parse_args(argv)
    return guard(lambda: run(args))


if __name__ == "__main__":
    sys.exit(main())
