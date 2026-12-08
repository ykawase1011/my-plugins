#!/usr/bin/env python3
"""Track the boundary and already-read items of a GitHub feedback retrospective."""
import argparse
import json
import os
import sys
import tempfile


def merge(state, items, started_at, failed):
    """Return (new_keys, next_state, advanced) without losing or repeating items."""
    seen = dict(state.get("seen", {}))
    new_keys = []
    for item in items:
        key, stamp = item["key"], item["stamp"]
        if seen.get(key) != stamp:
            new_keys.append(key)
            seen[key] = stamp
    boundary = state["boundary"]
    advanced = not failed
    if advanced:
        boundary = max(boundary, started_at)
        # Items older than the boundary cannot come back unless they change.
        seen = {key: stamp for key, stamp in seen.items() if stamp >= boundary}
    return new_keys, {"boundary": boundary, "seen": seen}, advanced


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True, help="private JSON file that keeps the boundary")
    parser.add_argument("--started-at", required=True, help="UTC time taken just before fetching, e.g. 2026-01-08T00:00:00Z")
    parser.add_argument("--initial-boundary", help="UTC boundary for the first run")
    parser.add_argument("--failed", action="store_true", help="some range could not be fetched; keep the boundary")
    args = parser.parse_args(argv)

    if os.path.exists(args.state):
        with open(args.state, encoding="utf-8") as handle:
            state = json.load(handle)
    elif args.initial_boundary:
        state = {"boundary": args.initial_boundary, "seen": {}}
    else:
        parser.error("no state file yet: pass --initial-boundary")

    items = [json.loads(line) for line in sys.stdin if line.strip()]
    new_keys, next_state, advanced = merge(state, items, args.started_at, args.failed)

    folder = os.path.dirname(os.path.abspath(args.state))
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=folder, delete=False) as handle:
        json.dump(next_state, handle, ensure_ascii=False, indent=2)
    os.replace(handle.name, args.state)
    json.dump({"new": new_keys, "advanced": advanced, "boundary": next_state["boundary"]}, sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
