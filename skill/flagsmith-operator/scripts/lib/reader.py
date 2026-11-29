"""Read-only CLI calls that return parsed state (the adapter does the parsing)."""

from __future__ import annotations

from collections.abc import Mapping

from lib import adapter, cli


def read_flag(
    name: str,
    *,
    scope: Mapping[str, str | None] | None = None,
    segment: str | None = None,
    identifier: str | None = None,
) -> adapter.FlagState:
    """Read one flag's state (environment default, or a segment/identity override)."""
    args = ["flag", "get", name]
    if segment:
        args += ["--segment", segment]
    if identifier:
        args += ["--identifier", identifier]
    return adapter.find_flag(cli.run_json(args, scope=scope), name)


def read_feature(
    name: str, *, scope: Mapping[str, str | None] | None = None
) -> adapter.FeatureInfo:
    """Read one feature definition, including archived ones, from ``feature list``."""
    data = cli.run_json(["feature", "list", "--include-archived"], scope=scope)
    for feature in adapter.parse_features(data):
        if feature.name == name:
            if feature.archived is not None:
                return feature
            visible = cli.run_json(["feature", "list"], scope=scope)
            active_names = {item.name for item in adapter.parse_features(visible)}
            return adapter.FeatureInfo(
                feature.name,
                feature.feature_id,
                feature.name not in active_names,
                feature.description,
            )
    raise adapter.AdapterError(f"Feature {name!r} not found in 'feature list --include-archived'.")
