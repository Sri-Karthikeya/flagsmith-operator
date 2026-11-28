"""Turn expected failures into short, actionable messages and exit codes."""

from __future__ import annotations

from collections.abc import Callable

from lib import adapter, cli, context, store
from lib.output import (
    EXIT_CLI_ERROR,
    EXIT_EXPECTED_FAILURE,
    EXIT_PREREQUISITE,
    kv,
)


def guard(main: Callable[[], int]) -> int:
    """Run ``main`` and map known exceptions to exit codes with a clear next step."""
    try:
        return main()
    except cli.CliError as exc:
        if exc.kind == "missing":
            print(kv([("error", str(exc)), ("next", "Install the Flagsmith CLI v2 or use advisory mode.")]))
            return EXIT_PREREQUISITE
        print(kv([("error", str(exc)), ("next", "Check login and network, then retry reads only.")]))
        return EXIT_CLI_ERROR
    except adapter.AdapterError as exc:
        print(
            kv(
                [
                    ("error", str(exc)),
                    ("next", "CLI output differs from the adapter's ASSUMPTIONS; stop and report it."),
                ]
            )
        )
        return EXIT_CLI_ERROR
    except context.ContextError as exc:
        print(kv([("error", str(exc)), ("next", "Fix the target, then run preflight.py again.")]))
        return EXIT_PREREQUISITE
    except store.StoreError as exc:
        print(kv([("error", str(exc)), ("next", "Check the snapshot id or run snapshot.py first.")]))
        return EXIT_EXPECTED_FAILURE
