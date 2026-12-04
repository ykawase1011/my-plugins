"""Read or add local Git confirmation preferences for the current worktree."""

import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
import secrets
import stat
import subprocess
import sys


DIRECTORY = ".my-skills"
FILENAME = "settings.json"
OPTIONS = {
    "commit": "--commit",
    "push": "--push",
    "pushDefaultBranch": "--push-default-branch",
    "mergePullRequest": "--merge-pull-request",
}
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def git(*args, check=True):
    return subprocess.run(
        ["git", *args], check=check, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        env={**os.environ, "LC_ALL": "C"},
    )


def git_root():
    result = git("rev-parse", "--show-toplevel", check=False)
    if result.returncode == 0:
        return os.fsdecode(result.stdout.removesuffix(b"\n"))
    if b"not a git repository" in result.stderr:
        return None
    result.check_returncode()


def reject_tracked_settings():
    path = f":(top,icase){DIRECTORY}"
    indexed = git("ls-files", "--cached", "-z", "--", path).stdout
    removed = git(
        "diff", "--cached", "--no-renames", "--name-only", "--diff-filter=D", "-z",
        "--", path,
    ).stdout
    directory = DIRECTORY.casefold()
    settings = f"{directory}/{FILENAME}"
    for entry in (indexed + removed).split(b"\0"):
        name = os.fsdecode(entry).casefold()
        if name in (directory, settings) or name.startswith(f"{settings}/"):
            raise ValueError("The settings path is tracked in the index or HEAD.")


@contextmanager
def settings_directory(root_fd, *, create=False):
    try:
        directory_fd = os.open(DIRECTORY, DIRECTORY_FLAGS, dir_fd=root_fd)
    except FileNotFoundError:
        if not create:
            yield None
            return
        os.mkdir(DIRECTORY, mode=0o700, dir_fd=root_fd)
        directory_fd = os.open(DIRECTORY, DIRECTORY_FLAGS, dir_fd=root_fd)
    try:
        yield directory_fd
    finally:
        os.close(directory_fd)


def read_file(directory_fd):
    if directory_fd is None:
        return None
    try:
        fd = os.open(
            FILENAME, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory_fd
        )
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("The settings file must be a regular file with one link.")
        return handle.read()


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate settings key: {key!r}")
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def parse_settings(raw):
    data = {} if raw is None else json.loads(
        raw, object_pairs_hook=unique_keys, parse_constant=invalid_constant
    )
    if not isinstance(data, dict):
        raise ValueError("The settings file must contain a JSON object.")
    if data.get("git") is not None and not isinstance(data["git"], dict):
        raise ValueError("The git settings must be a JSON object or null.")
    return data


def snapshot(root, root_fd, raw):
    info = os.fstat(root_fd)
    digest = hashlib.sha256(os.fsencode(root) + b"\0")
    digest.update(f"{info.st_dev}:{info.st_ino}\0".encode())
    digest.update(b"missing" if raw is None else b"present\0" + raw)
    return digest.hexdigest()


def write_settings(directory_fd, encoded, previous):
    temporary = f".settings-{secrets.token_hex(16)}.tmp"
    fd = os.open(
        temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory_fd
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        reject_tracked_settings()
        if read_file(directory_fd) != previous:
            raise ValueError("Settings changed during save. Read them again.")
        os.replace(temporary, FILENAME, src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
    finally:
        try:
            os.unlink(temporary, dir_fd=directory_fd)
        except FileNotFoundError:
            pass


def run(args):
    root = git_root()
    if root is None:
        if args.command == "read":
            return {"root": None}
        raise ValueError("Run save inside the confirmed Git worktree.")
    os.chdir(root)
    root_fd = os.open(".", DIRECTORY_FLAGS)
    try:
        saving = args.command == "save"
        fcntl.flock(root_fd, fcntl.LOCK_EX if saving else fcntl.LOCK_SH)
        reject_tracked_settings()
        with settings_directory(root_fd) as directory_fd:
            raw = read_file(directory_fd)
            data = parse_settings(raw)
            token = snapshot(root, root_fd, raw)
            git_data = data.get("git") or {}
            choices = {key: git_data.get(key) is True for key in OPTIONS}
            missing = [] if "git" in data and data["git"] is None else [
                key for key in OPTIONS if key not in git_data
            ]
            if not saving:
                effective = dict(choices)
                effective["pushDefaultBranch"] &= effective["push"]
                return {
                    "root": root, "snapshot": token, "git": choices,
                    "effective": effective, "missing": missing,
                }

            if token != args.snapshot:
                raise ValueError("Repository or settings changed since read. Start again.")
            selected = {
                key: getattr(args, key) == "yes"
                for key in OPTIONS
                if getattr(args, key) is not None
            }
            if selected.keys() - set(missing):
                raise ValueError("Save can only add missing Git settings.")
            if set(missing) - selected.keys():
                raise ValueError("Save requires a response for every missing Git setting.")
            if not selected:
                return {"root": root, "saved": True}
            data["git"] = {**git_data, **selected}
            encoded = (json.dumps(data, indent=2, ensure_ascii=True, allow_nan=False)
                       + "\n").encode()
            if directory_fd is not None:
                write_settings(directory_fd, encoded, raw)
            else:
                with settings_directory(root_fd, create=True) as new_directory_fd:
                    write_settings(new_directory_fd, encoded, raw)
            return {"root": root, "saved": True}
    finally:
        os.close(root_fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("read")
    save = commands.add_parser("save")
    save.add_argument("--snapshot", required=True)
    for key, flag in OPTIONS.items():
        save.add_argument(flag, dest=key, choices=("yes", "no"))
    try:
        result = run(parser.parse_args())
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"Git settings: {os.fsdecode(error.stderr).strip()}\n")
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(1, f"Git settings: {error}\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
