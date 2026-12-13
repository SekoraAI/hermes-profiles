#!/usr/bin/env python3
"""Validate Hermes profile metadata and skill wiring.

This intentionally checks semantic drift that plain `yaml.safe_load` misses:
- duplicate YAML keys
- profile.yaml structure
- declared skills that do not exist in the shared skill pool
- declared skills that are not reachable from the profile's own skills/ directory
- bundled skill copies under profiles/*/skills/ that differ from the shared pool
- invalid shared-skill frontmatter
- broken or absolute symlinks
- invalid `org:` blocks, and ORG-CHART.md / Org Position sections that are out of date
- unfinished drafts: any `*.draft.md` file under profiles/, and `TODO:` placeholder
  lines in a profile's SOUL.md or AGENTS.md
- `repo_access` blocks in profile.yaml that are missing, malformed or name anything but a
  repo class
- `repo_access` declarations above the role's team ceiling, a class listed twice or in both
  `write` and `read`, and a review role without `review_only: true`
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from typing import Any

import yaml


class UniqueKeyLoader(yaml.SafeLoader):
    """YAML loader that rejects duplicate mapping keys."""


def construct_mapping(loader: UniqueKeyLoader, node: yaml.nodes.MappingNode, deep: bool = False) -> dict[str, Any]:
    mapping: dict[str, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise ValueError(f"duplicate key {key!r} at line {key_node.start_mark.line + 1}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct_mapping)


def load_yaml(path: Path) -> dict[str, Any]:
    try:
        # UniqueKeyLoader subclasses yaml.SafeLoader; yaml.load is used here only
        # to reject duplicate keys while preserving safe construction semantics.
        data = yaml.load(path.read_text(), Loader=UniqueKeyLoader)
    except Exception as exc:  # noqa: BLE001 - CLI validator should report path + failure
        raise ValueError(f"{path}: invalid YAML: {exc}") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected YAML mapping, got {type(data).__name__}")
    return data


def extract_frontmatter(path: Path) -> dict[str, Any]:
    text = path.read_text(errors="replace")
    if not text.startswith("---\n"):
        raise ValueError(f"{path}: missing YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError(f"{path}: frontmatter is not closed with ---")
    body = text[end + 5 :].strip()
    if not body:
        raise ValueError(f"{path}: missing body content")
    try:
        # UniqueKeyLoader subclasses yaml.SafeLoader; yaml.load is used here only
        # to reject duplicate keys while preserving safe construction semantics.
        fm = yaml.load(text[4:end], Loader=UniqueKeyLoader)
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"{path}: invalid frontmatter YAML: {exc}") from exc
    if not isinstance(fm, dict):
        raise ValueError(f"{path}: frontmatter must be a mapping")
    return fm


def skill_names_under(path: Path) -> set[str]:
    """Return skill names reachable under a skill root.

    pathlib's rglob does not reliably traverse symlinked directories on every
    platform, so profiles are handled by resolving each immediate entry first.
    Directory names are also counted because this repo sometimes links a skill
    category such as `architecture/` and declares that category in profile.yaml.
    """
    names: set[str] = set()
    if not path.exists():
        return names

    roots: list[Path]
    if path.name == "skills":
        roots = [entry.resolve() for entry in path.iterdir() if entry.is_dir()]
    else:
        roots = [path.resolve()]

    for root in roots:
        if not root.exists() or not root.is_dir():
            continue
        names.add(root.name)
        for skill_md in root.rglob("SKILL.md"):
            try:
                fm = extract_frontmatter(skill_md)
            except ValueError:
                # Let shared-skill validation report the detailed error.
                names.add(skill_md.parent.name)
                continue
            names.add(str(fm.get("name") or skill_md.parent.name))
    return names


def declared_skills(profile_yaml: dict[str, Any], profile_path: Path) -> set[str]:
    skills = profile_yaml.get("skills")
    if not isinstance(skills, dict):
        raise ValueError(f"{profile_path}: `skills` must be a mapping")
    declared: set[str] = set()
    for bucket in ("required", "recommended"):
        values = skills.get(bucket, [])
        if values is None:
            continue
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            raise ValueError(f"{profile_path}: `skills.{bucket}` must be a list of strings")
        declared.update(values)
    return declared


def reachable_profile_skills(profile_dir: Path) -> set[str]:
    skill_dir = profile_dir / "skills"
    if not skill_dir.exists():
        return set()
    return skill_names_under(skill_dir.resolve())


# A line that, after optional indentation and any mix of list (`-`, `*`), quote (`>`) and
# heading (`#` to `######`) markers, starts with `TODO:`, also in bold (`**TODO:**`,
# `**TODO**:`, `__TODO:__`). `TODO:` later in a line is prose and passes.
TODO_LINE = re.compile(r"^\s*(?:(?:[-*>]|#{1,6})\s+)*(?:\*\*|__)?TODO(?:\*\*|__)?:")


def check_unfinished_drafts(root: Path) -> list[str]:
    """Report drafts that must be installed or written before a merge.

    - any file under profiles/ (including skills/ copies) named `*.draft.md`, any case;
    - `TODO:` placeholder lines (see TODO_LINE) in each profile's SOUL.md and AGENTS.md
      (one error per file, with the first line number and the number of such lines).
      A UTF-8 byte order mark at the start of the file is dropped before matching, so
      it cannot hide a placeholder on the first line.
    """
    errors: list[str] = []
    profiles_dir = root / "profiles"
    if not profiles_dir.is_dir():
        return errors

    for path in sorted(profiles_dir.rglob("*")):
        if path.name.lower().endswith(".draft.md") and not path.is_dir():
            errors.append(
                f"{path.relative_to(root)}: draft file; install it over the real file "
                "(SOUL.md/AGENTS.md) and delete the draft before merge"
            )

    for profile_dir in sorted(p for p in profiles_dir.iterdir() if p.is_dir()):
        for name in ("SOUL.md", "AGENTS.md"):
            path = profile_dir / name
            if not path.is_file():
                continue
            lines = [
                number
                for number, line in enumerate(
                    path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), start=1
                )
                if TODO_LINE.match(line)
            ]
            if lines:
                errors.append(
                    f"{path.relative_to(root)}:{lines[0]}: TODO placeholder line ({len(lines)} in file); "
                    "write the content before merge"
                )
    return errors


# Repo classes a profile may declare in its `repo_access` block. A class is a name, never a
# path, host or address; each instance maps the classes to its own repositories.
REPO_CLASSES = ("profiles", "plugins", "website", "workflows", "infrastructure", "application")
REPO_ACCESS_KEYS = ("write", "read", "review_only")
REPO_ACCESS_FORBIDDEN = re.compile(r"[/.@:]")


def check_repo_access(root: Path) -> list[str]:
    """Check the `repo_access` block of every profiles/*/profile.yaml.

    - the block is present and is a mapping with exactly `write`, `read` and `review_only`;
    - `write` and `read` are lists of strings, `review_only` is a boolean;
    - no value contains `/`, `.`, `@` or `:` (a class is a name, not a path, host or address);
    - every value is one of REPO_CLASSES;
    - `review_only: true` requires `write: []`.
    A profile.yaml that is missing or is not valid YAML is reported by the main checks.
    """
    errors: list[str] = []
    profiles_dir = root / "profiles"
    if not profiles_dir.is_dir():
        return errors

    for profile_dir in sorted(p for p in profiles_dir.iterdir() if p.is_dir()):
        path = profile_dir / "profile.yaml"
        if not path.is_file():
            continue
        try:
            data = load_yaml(path)
        except ValueError:
            continue
        rel = path.relative_to(root)
        if "repo_access" not in data:
            errors.append(f"{rel}: repo_access: missing; every profile declares write, read and review_only")
            continue
        block = data["repo_access"]
        if not isinstance(block, dict):
            errors.append(f"{rel}: repo_access: must be a mapping with write, read and review_only")
            continue
        for key in sorted(set(block) - set(REPO_ACCESS_KEYS), key=str):
            errors.append(f"{rel}: repo_access.{key}: unknown key; only write, read and review_only are allowed")
        for key in REPO_ACCESS_KEYS:
            if key not in block:
                errors.append(f"{rel}: repo_access.{key}: required")
        for key in ("write", "read"):
            if key not in block:
                continue
            values = block[key]
            if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
                errors.append(f"{rel}: repo_access.{key}: must be a list of class names (strings); [] when none")
                continue
            for value in values:
                if REPO_ACCESS_FORBIDDEN.search(value):
                    errors.append(
                        f"{rel}: repo_access.{key}: {value!r} contains '/', '.', '@' or ':'; "
                        "declare a class name, never a repository path, host or address"
                    )
                elif value not in REPO_CLASSES:
                    errors.append(
                        f"{rel}: repo_access.{key}: {value!r} is not a repo class; use one of "
                        + ", ".join(REPO_CLASSES)
                    )
        if "review_only" in block:
            review_only = block["review_only"]
            if not isinstance(review_only, bool):
                errors.append(f"{rel}: repo_access.review_only: must be true or false")
            elif review_only and "write" in block and block["write"] != []:
                errors.append(f"{rel}: repo_access: review_only is true, so write must be []")
    return errors


# Team ceilings: the most a team's profiles may declare. Class names only, never a path; each
# row is (write ceiling, read ceiling), and a write class may always be read. A ceiling grants
# nothing; widening a row needs the owner's explicit approval. Limits a class name cannot
# express (for example `website` CI files only for the platform team) live in each instance's
# own records, not here.
REPO_ACCESS_TEAM_CEILINGS: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "Platform & Reliability": (
        frozenset({"profiles", "plugins", "infrastructure", "website"}), frozenset(REPO_CLASSES)),
    "Delivery": (frozenset({"profiles", "plugins", "application", "website"}), frozenset({"workflows"})),
    "Automation": (frozenset({"workflows", "profiles"}), frozenset()),
    "Developer Experience": (frozenset({"profiles", "plugins"}), frozenset({"application", "website"})),
    "Content Studio": (frozenset({"profiles", "website"}), frozenset()),
    "Marketing": (frozenset({"website"}), frozenset()),
    "Architecture & Planning, Data & ML": (
        frozenset({"application"}), frozenset({"profiles", "plugins", "application"})),
    "Quality & Security, verifier, cto": (frozenset(), frozenset(REPO_CLASSES)),
    "Executives and staff": (frozenset(), frozenset()),
}

# The ceiling row of each role. A role not listed here gets "Executives and staff" (nothing),
# so a new role that needs repo access is added here in the same pull request, where the
# owner sees it.
REPO_ACCESS_ROLE_TEAMS: dict[str, str] = {
    "platform-engineer": "Platform & Reliability",
    "site-reliability-engineer": "Platform & Reliability",
    "backend-engineer": "Delivery",
    "debugger": "Delivery",
    "frontend-engineer": "Delivery",
    "spec-driven-development": "Delivery",
    "automation-manager": "Automation",
    "n8n-engineer": "Automation",
    "oss-contributor": "Developer Experience",
    "technical-writer": "Developer Experience",
    "copy-editor": "Content Studio",
    "editor": "Content Studio",
    "writer": "Content Studio",
    "brand-designer": "Marketing",
    "seo-specialist": "Marketing",
    "data-architect": "Architecture & Planning, Data & ML",
    "data-engineer": "Architecture & Planning, Data & ML",
    "data-scientist": "Architecture & Planning, Data & ML",
    "implementation-planner": "Architecture & Planning, Data & ML",
    "ml-engineer": "Architecture & Planning, Data & ML",
    "technical-architect": "Architecture & Planning, Data & ML",
    "cto": "Quality & Security, verifier, cto",
    "qa-engineer": "Quality & Security, verifier, cto",
    "reviewer": "Quality & Security, verifier, cto",
    "security-engineer": "Quality & Security, verifier, cto",
    "verifier": "Quality & Security, verifier, cto",
}
REPO_ACCESS_DEFAULT_TEAM = "Executives and staff"

# Review roles: they read and review, never push, so `review_only` must be true.
REPO_ACCESS_REVIEW_ROLES = ("cto", "qa-engineer", "reviewer", "security-engineer", "verifier")


def check_repo_access_limits(root: Path) -> list[str]:
    """Check each profiles/*/profile.yaml `repo_access` block against its role's limits.

    - no class appears twice in `write` or in `read`, and none is in both (write implies read);
    - every `write` class is within the role's write ceiling, every `read` class within its
      write or read ceiling (REPO_ACCESS_TEAM_CEILINGS, REPO_ACCESS_ROLE_TEAMS);
    - the review roles (REPO_ACCESS_REVIEW_ROLES) declare `review_only: true`.
    A missing or malformed block, or an unknown class, is reported by check_repo_access();
    this check looks only at the well-formed parts.
    """
    errors: list[str] = []
    profiles_dir = root / "profiles"
    if not profiles_dir.is_dir():
        return errors

    for profile_dir in sorted(p for p in profiles_dir.iterdir() if p.is_dir()):
        path = profile_dir / "profile.yaml"
        if not path.is_file():
            continue
        try:
            data = load_yaml(path)
        except ValueError:
            continue
        block = data.get("repo_access")
        if not isinstance(block, dict):
            continue
        rel = path.relative_to(root)
        role = profile_dir.name
        team = REPO_ACCESS_ROLE_TEAMS.get(role, REPO_ACCESS_DEFAULT_TEAM)
        write_ceiling, read_ceiling = REPO_ACCESS_TEAM_CEILINGS[team]

        lists: dict[str, list[str]] = {}
        for key in ("write", "read"):
            values = block.get(key)
            if isinstance(values, list) and all(isinstance(v, str) for v in values):
                lists[key] = values
                for value in sorted({v for v in values if values.count(v) > 1}):
                    errors.append(f"{rel}: repo_access.{key}: {value!r} is listed more than once")
        if "write" in lists and "read" in lists:
            for value in sorted(set(lists["write"]) & set(lists["read"])):
                errors.append(
                    f"{rel}: repo_access: {value!r} is in both write and read; "
                    "list it only in write (write implies read)"
                )

        for key, allowed in (("write", write_ceiling), ("read", write_ceiling | read_ceiling)):
            above = sorted({v for v in lists.get(key, []) if v in REPO_CLASSES and v not in allowed},
                           key=REPO_CLASSES.index)
            if above:
                ceiling = ", ".join(c for c in REPO_CLASSES if c in allowed) or "none"
                errors.append(
                    f"{rel}: repo_access.{key}: {', '.join(above)} above the {key} ceiling for {role} "
                    f"({team}: {ceiling}); going above a ceiling needs the owner's explicit approval "
                    "and a change to the ceiling table in scripts/validate_profiles.py and in the instance's "
                    "repo-access matrix"
                )

        if role in REPO_ACCESS_REVIEW_ROLES and block.get("review_only") is not True:
            errors.append(f"{rel}: repo_access.review_only: {role} is a review role, so review_only must be true")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="Repository root")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    profiles_dir = root / "profiles"
    skills_dir = root / "skills"
    errors: list[str] = []

    shared_skills = skill_names_under(skills_dir)

    # Shared skill frontmatter must be valid Hermes-style skill metadata.
    for skill_md in sorted(skills_dir.rglob("SKILL.md")):
        try:
            fm = extract_frontmatter(skill_md)
            name = fm.get("name")
            description = fm.get("description")
            if not isinstance(name, str) or not name.strip():
                errors.append(f"{skill_md.relative_to(root)}: missing non-empty frontmatter `name`")
            if not isinstance(description, str) or not description.strip():
                errors.append(f"{skill_md.relative_to(root)}: missing non-empty frontmatter `description`")
            elif len(description) > 1024:
                errors.append(f"{skill_md.relative_to(root)}: `description` exceeds 1024 characters")
        except ValueError as exc:
            errors.append(str(exc).replace(str(root) + os.sep, ""))

    for profile_dir in sorted(p for p in profiles_dir.iterdir() if p.is_dir()):
        rel = profile_dir.relative_to(root)
        for required_file in ("SOUL.md", "profile.yaml", "README.md", "AGENTS.md", "CLAUDE.md"):
            if not (profile_dir / required_file).is_file():
                errors.append(f"{rel}: missing {required_file}")

        profile_yaml_path = profile_dir / "profile.yaml"
        if not profile_yaml_path.exists():
            continue
        try:
            data = load_yaml(profile_yaml_path)
            declared = declared_skills(data, profile_yaml_path.relative_to(root))
        except ValueError as exc:
            errors.append(str(exc).replace(str(root) + os.sep, ""))
            continue

        missing_from_repo = sorted(declared - shared_skills)
        if missing_from_repo:
            errors.append(
                f"{profile_yaml_path.relative_to(root)}: declares skills not present in shared pool: "
                + ", ".join(missing_from_repo)
            )

        reachable = reachable_profile_skills(profile_dir)
        missing_from_profile = sorted(declared - reachable)
        if missing_from_profile:
            errors.append(
                f"{profile_yaml_path.relative_to(root)}: declares skills not reachable from profile skills/: "
                + ", ".join(missing_from_profile)
            )

    # Org chart: every profile.yaml `org:` block is valid and the generated files are current.
    from sync_org import check as check_org

    errors.extend(check_org(root))

    # Skill copies: every profiles/*/skills/<entry> is identical to skills/<entry>.
    from sync_skill_copies import check as check_skill_copies

    errors.extend(check_skill_copies(root))

    # Unfinished drafts: *.draft.md files and TODO: placeholder lines in SOUL.md/AGENTS.md.
    errors.extend(check_unfinished_drafts(root))

    # Repo access: every profile.yaml declares the repo classes it may write and read.
    errors.extend(check_repo_access(root))

    # Repo access limits: no duplicates, each role within its team ceiling, review roles review only.
    errors.extend(check_repo_access_limits(root))

    for link in sorted(profiles_dir.rglob("*")):
        if not link.is_symlink():
            continue
        target = os.readlink(link)
        if os.path.isabs(target):
            errors.append(f"{link.relative_to(root)}: symlink target is absolute: {target}")
        if not link.exists():
            errors.append(f"{link.relative_to(root)}: broken symlink -> {target}")

    if errors:
        print("Profile validation failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    print(
        f"Profile validation passed: {len(list(profiles_dir.iterdir()))} profiles, "
        f"{len(shared_skills)} shared skills."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
