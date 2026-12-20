"""Structured audit log: every decision the agent makes is recorded as one JSON line."""

import json
import sys
import time

_events: list[dict] = []


def audit(event: str, **fields) -> None:
    record = {"ts": round(time.time(), 3), "event": event, **fields}
    _events.append(record)
    print(json.dumps(record), file=sys.stderr)


def events() -> list[dict]:
    return list(_events)


def reset() -> None:
    _events.clear()
