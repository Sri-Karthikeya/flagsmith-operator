#!/usr/bin/env python3
"""Fake Flagsmith CLI for offline tests. Starts from scrubbed live-output fixtures.

Behaviour is controlled by environment variables:
  FAKE_FLAGSMITH_MODE     ok | error | notfound | notjson | v1 | loggedout | slow
  FAKE_FLAGSMITH_STATE    path of a JSON file that keeps state between calls
  FAKE_FLAGSMITH_ENV      environment name reported by 'config'   (default Development)
  FAKE_FLAGSMITH_PROJECT  project name reported by 'config'       (default from fixture)
  FAKE_FLAGSMITH_NOPROJECT=1  'config' reports no project
  FAKE_FLAGSMITH_LOG      path of a file that records every call (one line per call)
It is NOT the real CLI and proves nothing about real output shapes.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any

FIXTURES = Path(os.environ.get("FAKE_FLAGSMITH_FIXTURES", Path(__file__).parent.parent / "fixtures" / "cli_output"))
VALUE_OPTS = {"-e", "--environment", "-p", "--project", "--organisation", "--api-url", "-c",
              "--config-path", "--jq", "--sdk-api-url"}
BOOL_OPTS = {"--json", "--no-input", "--yes"}


def load(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def state_path() -> Path | None:
    raw = os.environ.get("FAKE_FLAGSMITH_STATE")
    return Path(raw) if raw else None


def get_state() -> dict[str, Any]:
    path = state_path()
    if path and path.exists():
        return json.loads(path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]
    # Offline scenarios use stable demo names and states, but retain the captured
    # top-level `feature` field shape. Adapter schema tests use the live fixtures directly.
    names = {"new_checkout": "new-checkout", "banner_text": "banner-text",
             "old_banner": "old-onboarding"}
    flags = []
    for source in load("flag_list.json"):
        item = dict(source)
        item["feature"] = names.get(str(source["feature"]), str(source["feature"]))
        if item["feature"] in {"new-checkout", "banner-text"}:
            item["enabled"] = True
        flags.append(item)
    flags.append({"feature": "max-items", "enabled": False, "value": 10})
    features = []
    for source in load("feature_list.json"):
        item = dict(source)
        item["name"] = names.get(str(source["name"]), str(source["name"]))
        item["is_archived"] = item["name"] == "old-onboarding"
        features.append(item)
    features.append({"id": 900001, "name": "max-items", "is_archived": False})
    features.extend([
        {"id": 900002, "name": "dark-mode", "is_archived": False},
        {"id": 900003, "name": "legacy-export", "is_archived": False},
    ])
    return {"flags": flags, "features": features, "overrides": {}, "persisted": []}


def save_state(state: dict[str, Any]) -> None:
    path = state_path()
    if path:
        path.write_text(json.dumps(state), encoding="utf-8")


def fail(message: str, code: int = 1) -> None:
    print(message, file=sys.stderr)
    sys.exit(code)


def split_args(argv: list[str]) -> tuple[list[str], dict[str, list[str]]]:
    positional: list[str] = []
    opts: dict[str, list[str]] = {}
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in BOOL_OPTS:
            opts.setdefault(arg, []).append("1")
        elif arg in VALUE_OPTS or arg in {"--segment", "--identifier", "-i", "--value", "--type",
                                          "--identity", "--trait", "--description", "--feature"}:
            i += 1
            opts.setdefault(arg, []).append(argv[i] if i < len(argv) else "")
        elif arg.startswith("--"):
            opts.setdefault(arg, []).append("1")
        else:
            positional.append(arg)
        i += 1
    return positional, opts


def target_key(opts: dict[str, list[str]]) -> str:
    if "--segment" in opts:
        return f"segment:{opts['--segment'][0]}"
    ident = opts.get("--identifier") or opts.get("-i")
    return f"identifier:{ident[0]}" if ident else "default"


def find(state: dict[str, Any], name: str) -> dict[str, Any]:
    for flag in state["flags"]:
        if flag["feature"] == name:
            return flag  # type: ignore[no-any-return]
    fail(f"error: feature '{name}' not found")
    raise SystemExit(1)


def coerce(value: str, forced: str | None) -> Any:
    if forced == "integer" or (forced is None and value.lstrip("-").isdigit()):
        return int(value)
    if forced == "boolean" or (forced is None and value in {"true", "false"}):
        return value == "true"
    return value


def main() -> None:
    mode = os.environ.get("FAKE_FLAGSMITH_MODE", "ok")
    log = os.environ.get("FAKE_FLAGSMITH_LOG")
    if log:
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(" ".join(sys.argv[1:]) + "\n")
    argv = sys.argv[1:]
    if "--version" in argv:
        print("flagsmith-cli/0.2.1 linux-x64 node-v18.17.1" if mode == "v1" else "flagsmith version 2.0.0")
        return
    if mode == "v1":
        fail("unknown command", 127)
    positional, opts = split_args(argv)
    if mode == "slow":
        time.sleep(10)
    if mode == "error":
        fail("error: boom Authorization: Token 0123456789abcdef0123456789abcdef01234567")
    if positional[:2] == ["auth", "status"]:
        if mode == "loggedout":
            fail("error: not logged in")
        print("logged in")
        return
    if mode == "notjson":
        print("this is not json")
        return
    state = get_state()
    cmd = positional

    if cmd[:1] == ["config"]:
        cfg = load("config.json")
        cfg["environment_name"] = os.environ.get("FAKE_FLAGSMITH_ENV", cfg["environment_name"])
        if os.environ.get("FAKE_FLAGSMITH_PROJECT"):
            cfg["project_name"] = os.environ["FAKE_FLAGSMITH_PROJECT"]
        if os.environ.get("FAKE_FLAGSMITH_NOPROJECT"):
            cfg.pop("project_name")
        print(json.dumps(cfg))
    elif cmd[:2] == ["flag", "list"]:
        print(json.dumps(state["flags"]))
    elif cmd[:2] == ["flag", "get"]:
        if mode == "notfound":
            fail(f"error: feature '{cmd[2]}' not found")
        flag = find(state, cmd[2])
        key = target_key(opts)
        if key != "default":
            override = state["overrides"].get(f"{cmd[2]}|{key}")
            if override is None:
                fail(f"error: no override for {key}")
            flag = {**flag, **override}
        print(json.dumps(flag))
    elif cmd[:2] in (["flag", "enable"], ["flag", "disable"], ["flag", "update"]):
        flag = find(state, cmd[2])
        key = target_key(opts)
        change: dict[str, Any] = {}
        if cmd[1] == "enable" or "--enable" in opts:
            change["enabled"] = True
        if cmd[1] == "disable" or "--disable" in opts:
            change["enabled"] = False
        if "--value" in opts:
            change["value"] = coerce(opts["--value"][0], (opts.get("--type") or [None])[0])
        if key == "default":
            flag.update(change)
        else:
            base = state["overrides"].get(f"{cmd[2]}|{key}", {"enabled": flag["enabled"], "value": flag["value"]})
            state["overrides"][f"{cmd[2]}|{key}"] = {**base, **change}
        save_state(state)
        print(f"updated {cmd[2]}")
    elif cmd[:2] == ["feature", "list"]:
        items = state["features"]
        if "--include-archived" not in opts:
            items = [f for f in items if not f["is_archived"]]
        print(json.dumps(items))
    elif cmd[:2] == ["feature", "update"]:
        for feature in state["features"]:
            if feature["name"] == cmd[2]:
                if "--archive" in opts:
                    feature["is_archived"] = True
                if "--unarchive" in opts:
                    feature["is_archived"] = False
                save_state(state)
                print(f"updated {cmd[2]}")
                return
        fail(f"error: feature '{cmd[2]}' not found")
    elif cmd[:1] in (["evaluate"], ["eval"]):
        if "--persist" in opts:
            state["persisted"].append((opts.get("--identity") or ["?"])[0])
            save_state(state)
        if len(cmd) > 1 and mode in {"eval_unresolved", "eval_unresolved_missing"}:
            fail(f'Error: no flag named "{cmd[1]}" was resolved')
        traits = dict(t.split("=", 1) for t in opts.get("--trait", []))
        out = []
        for flag in state["flags"]:
            name = flag["feature"]
            if mode == "eval_unresolved_missing" and len(cmd) == 1 and name == "new-checkout":
                continue
            hit = name == "new-checkout" and traits.get("plan") == "premium"
            out.append({"name": name, "enabled": True if hit else flag["enabled"], "value": flag["value"],
                        "reason": "TARGETING_MATCH" if hit else "DEFAULT", "variant": None})
        if len(cmd) > 1:
            out = [o for o in out if o["name"] == cmd[1]]
            if not out:
                fail(f"error: feature '{cmd[1]}' not found")
            print(json.dumps(out[0]))
        else:
            print(json.dumps(out))
    else:
        fail(f"error: unsupported fake command: {' '.join(cmd)}", 2)


if __name__ == "__main__":
    main()
