# Event Timeline Merge

Merge small API, worker, or test event exports into one UTC timeline to see
what happened first. Accepts unsorted UTF-8 JSON Lines, with an offset-bearing
timestamp and short label on each record. Blank lines and extra fields are
ignored. Equal instants preserve command-line file order, then line order.

```sh
python timeline.py api.jsonl worker.jsonl
python -m unittest -v
```

Requires Python 3.9 or later; no dependencies, credentials, or network.
The included sample emits three events, ordered from API receipt through
worker completion. Exit 0 means success; exit 2 means invalid input or usage,
with no partial output. Limits: 20 files, 8 MiB total, 64 KiB per line, and
10,000 events. It is an in-memory tool for small exports, not a log collector.
Built with AI assistance; demo events are synthetic.
