#!/usr/bin/env python3
"""Read and update general preferences independently of Git permissions."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile


OUTPUT_FORMATS = ("plain-text", "markdown", "bullets")


def read_settings(path):
    if path.parent.is_symlink() or path.is_symlink():
        raise ValueError(f"{path}: symbolic links are unsupported")
    try:
        with path.open(encoding="utf-8") as file:
            settings = json.load(file)
    except FileNotFoundError:
        return {}
    if not isinstance(settings, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return settings


def save_output_format(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Lock the stable directory across atomic file replacements by concurrent writers.
    directory = os.open(path.parent, os.O_RDONLY)
    temporary_path = None
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        settings = read_settings(path)
        settings["outputFormat"] = value
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                delete=False) as file:
            temporary_path = Path(file.name)
            json.dump(settings, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.write("\n")
        temporary_path.replace(path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        os.close(directory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("read")
    setter = commands.add_parser("set")
    setter.add_argument("key", choices=["outputFormat"])
    setter.add_argument("value", choices=OUTPUT_FORMATS)
    setter.add_argument("--scope", choices=["folder", "user"], default="folder")
    args = parser.parse_args()

    try:
        folder = Path.cwd() / ".my-plugins" / "settings.json"
        user = Path.home() / ".config" / "my-plugins" / "settings.json"
        if args.command == "set":
            target = user if args.scope == "user" else folder
            save_output_format(target, args.value)
            print(json.dumps({"path": str(target), args.key: args.value}))
        else:
            effective = {}
            for path in (folder, user):
                settings = read_settings(path)
                if "outputFormat" in settings:
                    value = settings["outputFormat"]
                    if value not in OUTPUT_FORMATS:
                        raise ValueError(f"{path}: invalid outputFormat")
                    effective["outputFormat"] = value
                    break
            print(json.dumps({"folder": str(folder), "user": str(user),
                              "effective": effective}))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
