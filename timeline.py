"""Merge small JSON Lines event files into a stable UTC timeline."""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

MAX_LINE = 64 * 1024
MAX_EVENTS = 10_000
MAX_FILES = 20
MAX_BYTES = 8 * 1024 * 1024
STAMP = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)")

def parse_event(raw):
    obj = json.loads(raw.decode("utf-8"))
    if not isinstance(obj, dict):
        raise ValueError("each record must be an object")
    at, label = obj.get("at"), obj.get("label")
    if not isinstance(at, str) or not STAMP.fullmatch(at):
        raise ValueError("at must be an RFC 3339 timestamp with an offset")
    if not isinstance(label, str) or not label.strip() or len(label) > 160:
        raise ValueError("label must contain 1–160 characters")
    return datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone(timezone.utc), label

def merge(paths):
    if not 1 <= len(paths) <= MAX_FILES:
        raise ValueError(f"provide 1–{MAX_FILES} files")
    events = []
    total_bytes = 0
    for path in paths:
        with Path(path).open("rb") as stream:
            for number, raw in enumerate(iter(lambda: stream.readline(MAX_LINE + 1), b""), 1):
                total_bytes += len(raw)
                if total_bytes > MAX_BYTES:
                    raise ValueError("inputs exceed 8 MiB combined")
                if len(raw) > MAX_LINE:
                    raise ValueError(f"{path}:{number}: line exceeds 64 KiB")
                if raw.strip():
                    if len(events) >= MAX_EVENTS:
                        raise ValueError("inputs exceed 10,000 events")
                    try:
                        events.append(parse_event(raw))
                    except (ValueError, OverflowError, RecursionError) as exc:
                        raise ValueError(f"{path}:{number}: {exc}") from exc
    return sorted(events, key=lambda row: row[0])

def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    try:
        result = merge(parser.parse_args(args).files)
    except (OSError, ValueError) as exc:
        print(f"timeline: {exc}", file=sys.stderr)
        return 2
    for at, label in result:
        print(json.dumps({"at": at.isoformat().replace("+00:00", "Z"), "label": label}, ensure_ascii=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
