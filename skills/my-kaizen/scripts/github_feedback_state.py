#!/usr/bin/env python3
"""Keep the boundary and the judged items of a GitHub feedback retrospective.

fetch       run a command and keep its output only when the command itself succeeds
init        create the state with the first boundary, or print the existing one
candidates  list the target author's items that are not judged yet (never writes)
confirm     record the items that have been judged
advance     move the boundary once every fetched item is judged
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile

KINDS = ("issue-comment", "review-comment", "review")


class Failure(Exception):
    pass


def decode_all(text, path):
    """Parse one or more JSON values; old gh prints one array per page back to back."""
    decoder, index, objects, found = json.JSONDecoder(), 0, [], False
    while True:
        while index < len(text) and text[index].isspace():
            index += 1
        if index >= len(text):
            break
        try:
            value, index = decoder.raw_decode(text, index)
        except json.JSONDecodeError:
            raise Failure(f"{path}: incomplete or invalid output")
        found = True
        for entry in value if isinstance(value, list) else [value]:
            if not isinstance(entry, dict) or "id" not in entry:
                raise Failure(f"{path}: not a list of GitHub comments or reviews")
            objects.append(entry)
    if not found:
        raise Failure(f"{path}: empty output")
    return objects


def fingerprint(entry):
    stable = json.dumps([entry.get("body") or "", entry.get("state") or ""], ensure_ascii=False)
    return hashlib.sha256(stable.encode("utf-8")).hexdigest()


def same_login(login):
    """GitHub logins are case-insensitive; compare them without case or a leading @."""
    return login.strip().lstrip("@").casefold() if isinstance(login, str) else None


def load_items(specs, author):
    items, wanted = {}, same_login(author)
    if not wanted:
        raise Failure("--author expects a GitHub login")
    for spec in specs:
        kind, _, path = spec.partition("=")
        if kind not in KINDS or not path:
            raise Failure(f"--items expects <{'|'.join(KINDS)}>=<file>: {spec}")
        try:
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
        except OSError as error:
            raise Failure(f"{path}: {error.strerror}")
        for entry in decode_all(text, path):
            if same_login((entry.get("user") or {}).get("login")) != wanted:
                continue
            key = f"{kind}:{entry['id']}"
            items[key] = {
                "key": key,
                "url": entry.get("html_url"),
                "state": entry.get("state"),
                "stamp": entry.get("updated_at") or entry.get("submitted_at"),
                "fingerprint": fingerprint(entry),
            }
    return items


def load_state(path):
    if not os.path.exists(path):
        raise Failure(f"{path}: no state yet; run init with --boundary")
    with open(path, encoding="utf-8") as handle:
        state = json.load(handle)
    if not isinstance(state, dict) or not isinstance(state.get("boundary"), str):
        raise Failure(f"{path}: not a state file")
    state.setdefault("confirmed", {})
    state.setdefault("seen", {})  # written by the first version: key -> timestamp
    return state


def save_state(path, state):
    folder = os.path.dirname(os.path.abspath(path))
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=folder, delete=False) as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2)
    os.replace(handle.name, path)


def pending(state, items):
    rows = []
    for key, item in items.items():
        if key in state["confirmed"]:
            if state["confirmed"][key] == item["fingerprint"]:
                continue
            status = "changed"
        elif key in state["seen"]:
            if state["seen"][key] == item["stamp"]:
                continue
            status = "changed"
        else:
            status = "new"
        rows.append({"key": key, "status": status, "url": item["url"], "state": item["state"], "stamp": item["stamp"]})
    return rows


def print_rows(rows):
    for row in rows:
        print(json.dumps(row, ensure_ascii=False))


def run_fetch(args):
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        raise Failure("fetch needs a command after --")
    folder = os.path.dirname(os.path.abspath(args.out))
    with tempfile.NamedTemporaryFile("wb", dir=folder, delete=False) as handle:
        try:
            code = subprocess.run(command, stdout=handle).returncode
        except OSError as error:
            print(f"{command[0]}: {error.strerror}", file=sys.stderr)
            code = 127
    try:
        if code != 0:
            raise Failure(f"command exited with {code}; output discarded")
        with open(handle.name, encoding="utf-8") as fetched:
            decode_all(fetched.read(), "command output")
    except Failure:
        os.unlink(handle.name)
        if os.path.exists(args.out):
            os.unlink(args.out)
        raise
    os.replace(handle.name, args.out)
    return 0


def run_init(args):
    if os.path.exists(args.state):
        state, created = load_state(args.state), False
    elif args.boundary:
        state, created = {"version": 2, "boundary": args.boundary, "confirmed": {}}, True
        save_state(args.state, state)
    else:
        raise Failure(f"{args.state}: no state yet; pass --boundary")
    print(json.dumps({"boundary": state["boundary"], "created": created}))
    return 0


def run_candidates(args):
    print_rows(pending(load_state(args.state), load_items(args.items, args.author)))
    return 0


def run_confirm(args):
    state, items = load_state(args.state), load_items(args.items, args.author)
    unknown = [key for key in args.keys if key not in items]
    if unknown:
        raise Failure(f"not in the fetched items: {' '.join(unknown)}")
    for key in args.keys:
        state["confirmed"][key] = items[key]["fingerprint"]
        state["seen"].pop(key, None)
    state["version"] = 2
    save_state(args.state, state)
    print(json.dumps({"confirmed": len(args.keys), "remaining": len(pending(state, items))}))
    return 0


def run_advance(args):
    state, items = load_state(args.state), load_items(args.items, args.author)
    rows = pending(state, items)
    if rows:
        print_rows(rows)
        print(f"{len(rows)} item(s) not judged; boundary kept at {state['boundary']}", file=sys.stderr)
        return 1
    state["boundary"] = max(state["boundary"], args.started_at)
    state["version"] = 2
    save_state(args.state, state)
    print(json.dumps({"boundary": state["boundary"]}))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="name", required=True)

    fetch = commands.add_parser("fetch")
    fetch.add_argument("--out", required=True)
    fetch.add_argument("command", nargs=argparse.REMAINDER)
    fetch.set_defaults(run=run_fetch)

    init = commands.add_parser("init")
    init.add_argument("--state", required=True)
    init.add_argument("--boundary", help="UTC time of the first boundary, e.g. 2026-01-01T00:00:00Z")
    init.set_defaults(run=run_init)

    def with_items(name):
        command = commands.add_parser(name)
        command.add_argument("--state", required=True)
        command.add_argument("--author", required=True, help="login that wrote the comments and reviews")
        command.add_argument("--items", action="append", required=True, metavar="KIND=FILE")
        return command

    with_items("candidates").set_defaults(run=run_candidates)
    confirm = with_items("confirm")
    confirm.add_argument("--keys", nargs="+", required=True)
    confirm.set_defaults(run=run_confirm)
    advance = with_items("advance")
    advance.add_argument("--started-at", required=True, help="UTC time taken just before fetching")
    advance.set_defaults(run=run_advance)

    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except Failure as failure:
        print(failure, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
