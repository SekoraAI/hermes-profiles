#!/usr/bin/env python3
"""Keep the skill copies in profiles/*/skills/ identical to the shared pool in skills/.

The pool in skills/ is canonical. Every directory profiles/<profile>/skills/<entry>
is a committed copy of skills/<entry>. This script reports copies that differ from
the pool and replaces them with a fresh copy.

It only refreshes entries a profile already bundles. It does not add or remove
bundles; profile.yaml declarations decide that and validate_profiles.py checks them.

Before writing, it refuses to replace a copy that has uncommitted changes (modified,
staged or untracked files), because an edit made in a copy instead of the pool would
be lost and git could not bring it back. Move the edit to skills/ first, or pass
--force. Where git does not track the files (no checkout), the guard is skipped.

Usage (from the repo root; standard library only):

    python3 scripts/sync_skill_copies.py           # replace copies that differ
    python3 scripts/sync_skill_copies.py --check   # exit 1 if any copy differs
    python3 scripts/sync_skill_copies.py --force   # also replace copies with uncommitted changes
"""
from __future__ import annotations

import argparse
import filecmp
import fnmatch
import shutil
import subprocess
import sys
from pathlib import Path

IGNORE = (".DS_Store", "__pycache__", "*.pyc")  # the names .gitignore excludes
FIX = "run `python3 scripts/sync_skill_copies.py`"
MAX_LISTED = 3


def ignored(name: str) -> bool:
    return any(fnmatch.fnmatch(name, pattern) for pattern in IGNORE)


def files_under(base: Path) -> set[str]:
    """Relative paths of every file under base, skipping ignored names."""
    found: set[str] = set()
    for path in base.rglob("*"):
        rel = path.relative_to(base)
        if any(ignored(part) for part in rel.parts):
            continue
        if path.is_file():
            found.add(rel.as_posix())
    return found


def copies(root: Path) -> list[tuple[Path, Path]]:
    """Every (copy, pool entry) pair. Symlinked entries are skipped; they cannot drift."""
    pairs: list[tuple[Path, Path]] = []
    for skills_dir in sorted((root / "profiles").glob("*/skills")):
        for copy in sorted(skills_dir.iterdir()):
            if copy.is_dir() and not copy.is_symlink() and not ignored(copy.name):
                pairs.append((copy, root / "skills" / copy.name))
    return pairs


def differences(copy: Path, pool: Path) -> list[str]:
    """How a copy differs from its pool entry; empty when they match."""
    in_copy, in_pool = files_under(copy), files_under(pool)
    found = [f"missing {name}" for name in sorted(in_pool - in_copy)]
    found += [f"extra {name}" for name in sorted(in_copy - in_pool)]
    found += [
        f"differs {name}"
        for name in sorted(in_copy & in_pool)
        if not filecmp.cmp(copy / name, pool / name, shallow=False)
    ]
    return found


def scan(root: Path) -> tuple[list[str], list[tuple[Path, Path, list[str]]]]:
    """Return (copies with no pool entry, copies that differ from their pool entry)."""
    orphans: list[str] = []
    drifted: list[tuple[Path, Path, list[str]]] = []
    for copy, pool in copies(root):
        if not pool.is_dir():
            orphans.append(
                f"{copy.relative_to(root)}: no skills/{copy.name} in the shared pool; "
                "add the skill to skills/ or remove this copy"
            )
            continue
        found = differences(copy, pool)
        if found:
            drifted.append((copy, pool, found))
    return orphans, drifted


def describe(found: list[str]) -> str:
    shown = ", ".join(found[:MAX_LISTED])
    more = len(found) - MAX_LISTED
    return shown + (f" and {more} more" if more > 0 else "")


def check(root: Path) -> list[str]:
    """Return a list of problems; empty when every copy matches the shared pool."""
    orphans, drifted = scan(root)
    return orphans + [
        f"{copy.relative_to(root)}: differs from skills/{copy.name} ({describe(found)}); {FIX}"
        for copy, _pool, found in drifted
    ]


def git(root: Path, *args: str) -> str | None:
    """Output of a git command run in root, or None when git is missing or the command fails."""
    try:
        result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False)
    except OSError:
        return None
    return result.stdout if result.returncode == 0 else None


def git_tracks_copies(root: Path) -> bool:
    """True when root is in a git checkout that tracks files under profiles/.

    False outside a checkout, and also when root merely sits inside some other
    repository that does not track these files; git cannot protect edits there.
    """
    return bool((git(root, "ls-files", "--", "profiles") or "").strip())


def uncommitted(root: Path, copy: Path) -> list[str]:
    """Paths under copy with uncommitted changes (modified, staged or untracked)."""
    out = git(root, "status", "--porcelain", "--untracked-files=all", "--", str(copy.relative_to(root))) or ""
    return [line[3:] for line in out.splitlines() if line.strip()]


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="report copies that differ and exit 1 instead of writing")
    ap.add_argument("--force", action="store_true", help="replace copies even when they have uncommitted changes")
    ap.add_argument("root", nargs="?", default=Path(__file__).resolve().parent.parent, type=Path)
    args = ap.parse_args()
    root = args.root.resolve()

    if args.check:
        problems = check(root)
        for p in problems:
            print(f"- {p}", file=sys.stderr)
        return 1 if problems else 0

    orphans, drifted = scan(root)
    if orphans:
        for e in orphans:
            print(f"- {e}", file=sys.stderr)
        return 1

    if drifted and not args.force:
        blocked: list[str] = []
        if not git_tracks_copies(root):
            print("git does not track these files here: skipping the uncommitted-changes guard", file=sys.stderr)
        else:
            for copy, _pool, _found in drifted:
                blocked.extend(uncommitted(root, copy))
        if blocked:
            print("Refusing to replace skill copies that have uncommitted changes:", file=sys.stderr)
            for path in blocked:
                print(f"- {path}", file=sys.stderr)
            print(
                "If these are edits, move them to the matching file under skills/ and run this again.\n"
                "If they are only the result of an earlier sync, run this again with --force.",
                file=sys.stderr,
            )
            return 1

    for copy, pool, found in drifted:
        shutil.rmtree(copy)
        shutil.copytree(pool, copy, ignore=shutil.ignore_patterns(*IGNORE))
        print(f"updated {copy.relative_to(root)} ({describe(found)})")
    print(f"skill copies in sync ({len(copies(root))} copies, {len(drifted)} updated)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
