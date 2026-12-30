# SPDX-License-Identifier: MIT OR Apache-2.0
"""Take files and messages out of a Git repository, without changing it."""

import re
import subprocess

ALLOW = re.compile(r"^Nulskip-Allow:\s*(?P<rule>[a-z-]+)\s+(?P<subject>.+?)\s+because\s+(?P<reason>\S.*)$", re.MULTILINE | re.IGNORECASE)


class Trouble(Exception):
    """Git could not answer, so nothing was compared."""


def git(*words: str, given: bytes | None = None) -> bytes:
    """What Git answers."""
    try:
        done = subprocess.run(["git", *words], input=given, capture_output=True, check=False)
    except OSError as fault:
        raise Trouble(f"git did not start: {fault}") from fault
    if done.returncode:
        raise Trouble(done.stderr.decode(errors="replace").strip() or f"git {words[0]} failed")
    return done.stdout


def commit_of(name: str) -> str:
    """The commit behind a name. A name cannot be taken for an option."""
    return git("rev-parse", "--verify", "--quiet", "--end-of-options", name + "^{commit}").decode().strip()


def starting_point(base: str, head: str) -> str:
    """The commit where the work left the base. What others did there since is not part of the change."""
    try:
        return git("merge-base", commit_of(base), commit_of(head)).decode().strip()
    except Trouble as fault:
        raise Trouble(f"{base} and {head} have no common commit here. In CI, fetch the whole history. {fault}".strip()) from fault


def changed_files(old: str, new: str) -> tuple[dict[str, bytes], dict[str, bytes]]:
    """The files that differ, as they were and as they are. Links and submodules are left out."""
    fields = git("diff-tree", "-r", "-z", "--no-renames", old, new).decode(errors="surrogateescape").split("\0")
    before, after = {}, {}
    for head, path in zip(fields[::2], fields[1::2], strict=False):
        old_mode, new_mode, old_blob, new_blob, _ = head[1:].split(" ")
        for mode, blob, files in ((old_mode, old_blob, before), (new_mode, new_blob, after)):
            if mode.startswith("100"):
                files[path] = blob
    blobs = read_blobs(sorted({*before.values(), *after.values()}))
    return {path: blobs[blob] for path, blob in before.items()}, {path: blobs[blob] for path, blob in after.items()}


def read_blobs(names: list[str]) -> dict[str, bytes]:
    """The contents of all these files, with one call of Git."""
    data = git("cat-file", "--batch", given="".join(name + "\n" for name in names).encode())
    contents, place = {}, 0
    for name in names:
        end = data.index(b"\n", place)
        size = int(data[place:end].split()[2])
        contents[name] = data[end + 1 : end + 1 + size]
        place = end + size + 2
    return contents


def allowances(old: str, new: str) -> dict[tuple[str, str], str]:
    """What the messages of the commits allow, each with its reason."""
    text = git("log", "--format=%B", f"{old}..{new}").decode(errors="replace")
    return {(found["rule"].lower(), found["subject"]): found["reason"] for found in ALLOW.finditer(text)}
