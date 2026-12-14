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
- invalid `org:` blocks, and README.md org chart / Org Position sections that are out of date
- the top-level `install` key: only `manual` or absent, and no misspelling of it; no `install`
  key below the top level or on an indented line; a profile with a `hooks/` folder must have
  top-level `install: manual`, parsed and as a raw top-level line (what the installer reads)
- unfinished drafts: any `*.draft.md` file under profiles/, and `TODO:` placeholder
  lines in a profile's SOUL.md or AGENTS.md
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

# `install: manual` (top level of profile.yaml) makes scripts/install_profiles.sh leave a profile
# alone. It is the only accepted value; the installer fails closed on anything else, and a key
# that looks like a misspelling of `install` is reported so the profile is not installed with
# every default by mistake.
INSTALL_VALUES = ("manual",)
INSTALL_LOOKALIKE = re.compile(r"^\W*inst\w*$", re.IGNORECASE)


def check_install_key(data: dict[str, Any], rel: str) -> list[str]:
    """Errors for the top-level `install` key of one profile.yaml (`rel` is its repo-relative path)."""
    errors: list[str] = []
    if "install" in data and data["install"] not in INSTALL_VALUES:
        errors.append(f"{rel}: install: must be `manual` or left out (found {data['install']!r})")
    for key in data:
        if key != "install" and isinstance(key, str) and INSTALL_LOOKALIKE.match(key):
            errors.append(f"{rel}: `{key}`: unknown key; did you mean `install: manual`?")
    errors.extend(check_nested_install(data, rel))
    return errors


# An `install` key anywhere but the top level is read by the installer as "no key", so the profile
# would be installed with every default. It is refused at any depth, in the parsed YAML and in
# the raw text (an indented `install:` line inside a block scalar is text to YAML but must still
# not look like the key).
NESTED_INSTALL_KEY = re.compile(r"^\W*install\w*$", re.IGNORECASE)
INDENTED_INSTALL_LINE = re.compile(r"^[ \t]+(?:-[ \t]+)?[\"']?install\w*[\"']?[ \t]*:", re.IGNORECASE)


def check_nested_install(data: Any, rel: str, where: str = "") -> list[str]:
    """Errors for an `install` key below the top level of a parsed profile.yaml."""
    errors: list[str] = []
    if isinstance(data, dict):
        for key, value in data.items():
            path = f"{where}.{key}" if where else str(key)
            if where and isinstance(key, str) and NESTED_INSTALL_KEY.match(key):
                errors.append(f"{rel}: `{path}`: an install key is read only at the top level; "
                              "write `install: manual` with no indentation")
            errors.extend(check_nested_install(value, rel, path))
    elif isinstance(data, list):
        for index, item in enumerate(data):
            errors.extend(check_nested_install(item, rel, f"{where}[{index}]" if where else f"[{index}]"))
    return errors


def check_install_lines(text: str, rel: str) -> list[str]:
    """Errors for indented `install:` lines in the raw text of a profile.yaml."""
    return [
        f"{rel}:{number}: indented `install` line; the key is read only at the top level, with no indentation"
        for number, line in enumerate(text.splitlines(), start=1)
        if INDENTED_INSTALL_LINE.match(line)
    ]


def check_hooks_need_manual(profile_dir: Path, data: dict[str, Any], rel: str, text: str | None = None) -> list[str]:
    """A profile that ships shell hooks must be set up by hand: top-level `install: manual`, in
    the parsed YAML and, when `text` is given, as a raw top-level line, which is what the
    installer reads (a merge key or flow style can set the parsed key without that line)."""
    if not (profile_dir / "hooks").exists():
        return []
    if data.get("install") != "manual" or (text is not None and not RAW_INSTALL_MANUAL.search(text)):
        return [f"{rel}: the profile has a hooks/ folder, so it needs top-level `install: manual` "
                "(hooks are wired and approved by hand; its README says how)"]
    return []


# The line the installer's install_mode reads: no indentation, optional quotes, optional comment.
RAW_INSTALL_MANUAL = re.compile(
    r"""^(?:install|"install"|'install')[ \t]*:[ \t]*(?:manual|"manual"|'manual')(?:[ \t]+#.*)?[ \t]*\r?$""",
    re.MULTILINE)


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


MAX_LINE = 4000  # check_root_markdown: longer lines are reported, not scanned (the link regex is quadratic)
MAX_SHOWN = 120  # check_root_markdown: longest link target echoed in an error line


def check_root_markdown(root: Path) -> list[str]:
    """Report broken hand-written links in the top-level *.md files and README.md's entry table.

    - every relative link or reference definition in a top-level `*.md` file (README.md,
      INSTALL.md, CONTRIBUTING.md, AGENTS.md, ...) points to an existing file or directory
      (exact case, inside the repository); a `#anchor` on a `.md` target, or alone, must match
      a GitHub-style slug of an ATX heading (or an `id`/`name` attribute) in that file.
      URLs with a scheme (`https:`, `mailto:` ...) are skipped, and so are fenced code blocks
      and inline code;
    - every row of README.md's `## Where to start` table names at least one existing profile
      directory under profiles/ in its "Start with" cell (read from the raw cell, so a
      backticked name counts, as in sync_org.py).

    Link targets and anchors are printed through repr() and cut to MAX_SHOWN characters, so a
    decoded `%0A` cannot start a new CI log line; a line longer than MAX_LINE characters is
    reported instead of scanned. Footnote definitions (`[^1]: text`) are skipped and a `?query`
    is dropped from a file link. Known false positives, all failing closed: parentheses in a
    link path, links in HTML comments or indented code blocks (they are checked), setext
    (underlined) headings (not anchors), and a `## Where to start ...` heading with any text
    after it (no rows found).
    """
    errors: list[str] = []
    from urllib.parse import unquote

    fence_re = re.compile(r"^ {0,3}(`{3,}|~{3,})")
    code_re = re.compile(r"(`+)(?:(?!\1).)+?\1")
    link_re = re.compile(r"\]\(\s*(<[^>\n]*>|[^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)")
    ref_re = re.compile(r"^ {0,3}\[(?!\^)[^\]]+\]:\s*(<[^>\n]*>|\S+)")  # not footnotes ([^1]: text)
    heading_re = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")
    id_re = re.compile(r"""<[^>]*\b(?:id|name)\s*=\s*["']([^"']+)["']""")
    slug_cache: dict[Path, set[str]] = {}

    def show(text: str) -> str:  # one safe log token: no raw line breaks, bounded length
        return repr(text if len(text) <= MAX_SHOWN else text[:MAX_SHOWN] + "...")

    def prose_lines(path: Path) -> list[tuple[int, str, str]]:
        """(line number, raw text, text with inline code blanked) outside fenced code blocks."""
        out, fence = [], ""
        for number, line in enumerate(path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
            m = fence_re.match(line)
            if fence:
                if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) \
                        and not line.strip().lstrip(fence[0]):
                    fence = ""
                continue
            if m:
                fence = m.group(1)
                continue
            # An over-long line gets no blanked copy (no regex runs on it); the link loop reports it.
            out.append((number, line, code_re.sub("``", line) if len(line) <= MAX_LINE else ""))
        return out

    def slugs(path: Path) -> set[str]:
        if path not in slug_cache:
            found: set[str] = set()
            seen: dict[str, int] = {}
            for _, raw, line in prose_lines(path):
                found.update(id_re.findall(line))
                m = heading_re.match(raw) if len(raw) <= MAX_LINE else None
                if not m:
                    continue
                text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", m.group(2))  # links keep their text
                text = re.sub(r"<[^>]+>", "", text).strip().lower()
                slug = re.sub(r"[^\w\- ]", "", text).replace(" ", "-")
                n = seen.get(slug, 0)
                seen[slug] = n + 1
                found.add(slug if n == 0 else f"{slug}-{n}")
            slug_cache[path] = found
        return slug_cache[path]

    def exists_exact(rel: Path) -> bool:  # case-sensitive even on a case-insensitive disk
        here = root
        for part in rel.parts:
            if part in ("", "."):
                continue
            if part == ".." or not here.is_dir() or part not in os.listdir(here):
                return False
            here = here / part
        return True

    for md in sorted(p for p in root.glob("*.md") if p.is_file()):
        for number, raw, line in prose_lines(md):
            if len(raw) > MAX_LINE:
                errors.append(f"{md.name}:{number}: line is {len(raw)} characters long; links are not "
                              f"checked on lines over {MAX_LINE} characters, wrap it")
                continue
            for target in link_re.findall(line) + ref_re.findall(line):
                target = target[1:-1] if target.startswith("<") else target
                if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target) or target.startswith("//"):
                    continue
                file_part, _, anchor = target.partition("#")
                file_part = unquote(file_part.partition("?")[0])
                anchor = unquote(anchor)
                where = f"{md.name}:{number}: link {show(unquote(target))}"
                dest = md
                if file_part:  # top-level files: relative and /-rooted links both start at the root
                    rel = Path(os.path.normpath(file_part.lstrip("/")))
                    if rel.parts[:1] == ("..",) or not exists_exact(rel):
                        errors.append(f"{where}: {show(file_part)} does not exist in the repository")
                        continue
                    dest = root / rel
                if anchor and dest.is_file() and dest.suffix.lower() == ".md":
                    if anchor not in slugs(dest):
                        errors.append(f"{where}: no heading with anchor {show('#' + anchor)} "
                                      f"in {dest.relative_to(root)}")

    readme = root / "README.md"
    profiles_dir = root / "profiles"
    profiles = {p.name for p in profiles_dir.iterdir() if p.is_dir()} if profiles_dir.is_dir() else set()
    if readme.is_file():
        rows, section, column = [], False, None
        for number, line, _ in prose_lines(readme):  # raw line: keep `backticked` names in the cells
            if line.startswith("## "):
                section = line[3:].strip() == "Where to start"
                continue
            if not section or not line.strip().startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if column is None:
                column = cells.index("Start with") if "Start with" in cells else len(cells) - 1
            elif not all(re.fullmatch(r":?-+:?", c) for c in cells):
                rows.append((number, cells))
        if not rows:
            errors.append("README.md: no `## Where to start` table rows found")
        for number, cells in rows:
            cell = cells[column] if column is not None and column < len(cells) else ""
            if not any(name in profiles for name in re.findall(r"[a-z][a-z-]+", cell)):  # as sync_org.py
                errors.append(f"README.md:{number}: `Where to start` row {show(cells[0])} names no existing "
                              f"profile under profiles/ (Start with: {show(cell)})")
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

        errors.extend(check_install_key(data, str(profile_yaml_path.relative_to(root))))
        errors.extend(check_install_lines(profile_yaml_path.read_text(errors="replace"),
                                          str(profile_yaml_path.relative_to(root))))
        errors.extend(check_hooks_need_manual(profile_dir, data, str(profile_yaml_path.relative_to(root)),
                                              profile_yaml_path.read_text(errors="replace")))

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

    # Hand-written top-level *.md: relative links and anchors resolve; README "Where to start" names profiles.
    errors.extend(check_root_markdown(root))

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
