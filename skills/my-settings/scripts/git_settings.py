"""Read or add Git confirmation preferences for the current local repository."""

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
SHARED_FILENAME = "my-skills-git-permissions.json"
OPTIONS = {
    "commit": "--commit",
    "push": "--push",
    "pushDefaultBranch": "--push-default-branch",
    "createPullRequest": "--create-pull-request",
    "mergePullRequest": "--merge-pull-request",
}
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def git(*args, check=True, cwd=None):
    return subprocess.run(
        ["git", *args], check=check, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        cwd=cwd, env={**os.environ, "LC_ALL": "C"},
    )


def git_root(cwd=None):
    result = git("rev-parse", "--show-toplevel", check=False, cwd=cwd)
    if result.returncode == 0:
        return os.fsdecode(result.stdout.removesuffix(b"\n"))
    if b"not a git repository" in result.stderr:
        return None
    result.check_returncode()


def reject_tracked_settings(cwd=None):
    path = f":(top,icase){DIRECTORY}"
    indexed = git("ls-files", "--cached", "-z", "--", path, cwd=cwd).stdout
    removed = git(
        "diff", "--cached", "--no-renames", "--name-only", "--diff-filter=D", "-z",
        "--", path, cwd=cwd,
    ).stdout
    directory = DIRECTORY.casefold()
    settings = f"{directory}/{FILENAME}"
    for entry in (indexed + removed).split(b"\0"):
        name = os.fsdecode(entry).casefold()
        if name in (directory, settings) or name.startswith(f"{settings}/"):
            raise ValueError("The settings path is tracked in the index or HEAD.")


@contextmanager
def settings_directory(root_fd):
    try:
        directory_fd = os.open(DIRECTORY, DIRECTORY_FLAGS, dir_fd=root_fd)
    except FileNotFoundError:
        yield None
        return
    try:
        yield directory_fd
    finally:
        os.close(directory_fd)


def read_file(directory_fd, filename=FILENAME):
    if directory_fd is None:
        return None
    try:
        fd = os.open(
            filename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory_fd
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


def common_directory(cwd=None):
    result = git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=cwd)
    return os.path.realpath(os.fsdecode(result.stdout.removesuffix(b"\n")))


def snapshot(root, root_fd, common, common_fd, raw, legacy):
    digest = hashlib.sha256(os.fsencode(root) + b"\0")
    digest.update(os.fsencode(common) + b"\0")
    for fd in (root_fd, common_fd):
        info = os.fstat(fd)
        digest.update(f"{info.st_dev}:{info.st_ino}\0".encode())
    digest.update(b"legacy\0" if legacy else b"shared\0")
    digest.update(b"missing" if raw is None else b"present\0" + raw)
    return digest.hexdigest()


def write_settings(directory_fd, filename, encoded, previous, verify):
    temporary = f".settings-{secrets.token_hex(16)}.tmp"
    fd = os.open(
        temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory_fd
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        verify()
        if read_file(directory_fd, filename) != previous:
            raise ValueError("Settings changed during save. Read them again.")
        os.replace(temporary, filename, src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
    finally:
        try:
            os.unlink(temporary, dir_fd=directory_fd)
        except FileNotFoundError:
            pass


def legacy_settings(root_fd):
    with settings_directory(root_fd) as directory_fd:
        return read_file(directory_fd)


def verify_legacy_choices(selected):
    # Consult each registered worktree before first sharing previously local choices.
    common = common_directory()
    records = git("worktree", "list", "--porcelain", "-z").stdout.split(b"\0\0")
    for record in records:
        fields = record.split(b"\0")
        if not fields[0].startswith(b"worktree ") or b"bare" in fields:
            continue
        path = os.fsdecode(fields[0][len(b"worktree "):])
        if any(field.startswith(b"prunable") for field in fields) and not os.path.lexists(path):
            continue
        try:
            if git_root(cwd=path) != path or common_directory(cwd=path) != common:
                raise ValueError("The registered worktree could not be verified.")
            reject_tracked_settings(cwd=path)
            fd = os.open(path, DIRECTORY_FLAGS)
            try:
                data = parse_settings(legacy_settings(fd))
            finally:
                os.close(fd)
            previous = data.get("git", {})
            if previous is None or any(
                type(previous[key]) is not bool or previous[key] != selected[key]
                for key in OPTIONS if key in previous
            ):
                raise ValueError("Existing Git choices conflict or contain invalid values.")
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            raise ValueError(f"Cannot share Git settings with {path}: {error}") from error


def run(args):
    if {"GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"} & os.environ.keys():
        raise ValueError("Run Git settings without Git location or index overrides.")
    root = git_root()
    if root is None:
        if args.command == "read":
            return {"root": None}
        raise ValueError("Run save inside the confirmed Git worktree.")
    os.chdir(root)
    common = common_directory()
    root_fd = os.open(".", DIRECTORY_FLAGS)
    try:
        common_fd = os.open(common, DIRECTORY_FLAGS)
        try:
            return run_locked(args, root, root_fd, common, common_fd)
        finally:
            os.close(common_fd)
    finally:
        os.close(root_fd)


def run_locked(args, root, root_fd, common, common_fd):
    saving = args.command == "save"
    lock = fcntl.LOCK_EX if saving else fcntl.LOCK_SH
    fcntl.flock(common_fd, lock)
    reject_tracked_settings()
    shared_raw = read_file(common_fd, SHARED_FILENAME)
    legacy_raw = None
    if shared_raw is None and not args.shared:
        if not os.path.samestat(os.fstat(root_fd), os.fstat(common_fd)):
            fcntl.flock(root_fd, lock)
        legacy_raw = legacy_settings(root_fd)
    legacy_data = parse_settings(legacy_raw)
    legacy = "git" in legacy_data
    raw = legacy_raw if legacy else shared_raw
    data = legacy_data if legacy else parse_settings(shared_raw)
    token = snapshot(root, root_fd, common, common_fd, raw, legacy)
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
            "source": "worktree" if legacy else "repository",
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
    encoded = (json.dumps(data, indent=2, ensure_ascii=True, allow_nan=False) + "\n").encode()

    def verify():
        reject_tracked_settings()
        if git_root() != root or common_directory() != common or not (
            os.path.samestat(os.stat(root), os.fstat(root_fd))
            and os.path.samestat(os.stat(common), os.fstat(common_fd))
        ):
            raise ValueError("Repository changed during save. Read the settings again.")
        if shared_raw is None and not legacy:
            verify_legacy_choices(selected)

    if legacy:
        with settings_directory(root_fd) as directory_fd:
            if directory_fd is None:
                raise ValueError("Settings changed during save. Read them again.")
            write_settings(directory_fd, FILENAME, encoded, raw, verify)
    else:
        write_settings(common_fd, SHARED_FILENAME, encoded, raw, verify)
    return {"root": root, "saved": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    read = commands.add_parser("read")
    read.add_argument("--shared", action="store_true")
    save = commands.add_parser("save")
    save.add_argument("--shared", action="store_true")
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
