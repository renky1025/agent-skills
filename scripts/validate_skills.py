#!/usr/bin/env python3
"""Deterministic validator for the agent-skills repository.

Enforces the contract defined in docs/development-notes.md. Stdlib only. No network, no writes.

Usage:
    python3 scripts/validate_skills.py              # validate every skill
    python3 scripts/validate_skills.py grasp        # validate one skill
    python3 scripts/validate_skills.py --strict     # treat warnings as errors
    python3 scripts/validate_skills.py --list       # list discovered skills

Exit code is 0 when clean, 1 when any error (or warning under --strict) is found.
"""

from __future__ import annotations

import os
import re
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- contract ---

ALLOWED_FRONTMATTER_KEYS = {
    "name",
    "description",
    "version",
    "license",
    "allowed-tools",
    "agent_created",
    "user-invocable",
    "disable-model-invocation",
    "argument-hint",
}

REQUIRED_SECTIONS = [
    "Purpose",
    "When to Use",
    "When NOT to Use",
    "Workflow",
    "Decision Rules",
    "Constraints",
    "Verification",
    "Output",
    "References",
]

OPTIONAL_SECTIONS = {
    "Priority",
    "Stop Conditions",
    "Scripts",
    "Examples",
    "Related Skills",
    "Troubleshooting",
}

MAX_SKILL_LINES = 200
TARGET_SKILL_LINES = 150
MAX_SKILL_WORDS = 1800
TARGET_SKILL_WORDS = 1200
MAX_DESCRIPTION_CHARS = 1024
MAX_NAME_CHARS = 64

ASSET_DIRS = ("references", "examples", "scripts", "assets")
LINK_RE = re.compile(r"`?((?:references|examples|scripts|assets)/[A-Za-z0-9._\-/]+)`?")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
SECTION_RE = re.compile(r"^##\s+(.+?)\s*$")


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, skill: str, msg: str) -> None:
        self.errors.append(f"{skill}: {msg}")

    def warn(self, skill: str, msg: str) -> None:
        self.warnings.append(f"{skill}: {msg}")


# ------------------------------------------------------------------ parsing ---


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Return (top-level key -> raw value, body). Handles | and > block scalars."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}, text

    fields: dict[str, str] = {}
    i = 1
    while i < end:
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if line.startswith((" ", "\t")):
            i += 1  # continuation of a block scalar already captured
            continue
        match = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if not match:
            i += 1
            continue
        key, raw = match.group(1), match.group(2).strip()
        if raw in ("|", ">", "|-", ">-", "|+", ">+"):
            block = []
            i += 1
            while i < end and (not lines[i].strip() or lines[i].startswith((" ", "\t"))):
                block.append(lines[i].strip())
                i += 1
            fields[key] = " ".join(part for part in block if part)
            continue
        fields[key] = raw.strip("'\"")
        i += 1

    return fields, "\n".join(lines[end + 1 :])


def sections_outside_fences(body: str) -> list[str]:
    found: list[str] = []
    in_fence = False
    for line in body.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = SECTION_RE.match(line)
        if match:
            found.append(match.group(1).strip())
    return found


def code_fence_blocks(body: str) -> list[tuple[int, str]]:
    """Yield (1-based start line, block text) for every fenced block."""
    blocks: list[tuple[int, str]] = []
    in_fence = False
    start = 0
    buffer: list[str] = []
    for index, line in enumerate(body.splitlines(), start=1):
        if FENCE_RE.match(line):
            if in_fence:
                blocks.append((start, "\n".join(buffer)))
                buffer = []
            else:
                start = index
            in_fence = not in_fence
            continue
        if in_fence:
            buffer.append(line)
    return blocks


# -------------------------------------------------------------------- checks ---


def check_frontmatter(skill: str, fields: dict[str, str], report: Report) -> None:
    if not fields:
        report.error(skill, "SKILL.md has no YAML frontmatter block")
        return

    for key in fields:
        if key not in ALLOWED_FRONTMATTER_KEYS:
            report.error(
                skill,
                f"frontmatter key '{key}' is not allowed "
                f"(see docs/development-notes.md section 4.1); fold its content into `description`",
            )

    name = fields.get("name", "")
    if not name:
        report.error(skill, "frontmatter is missing `name`")
    else:
        if name != skill:
            report.error(skill, f"frontmatter name '{name}' != directory name '{skill}'")
        if len(name) > MAX_NAME_CHARS:
            report.error(skill, f"name exceeds {MAX_NAME_CHARS} chars")
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
            report.error(skill, f"name '{name}' is not lowercase kebab-case")

    description = fields.get("description", "")
    if not description:
        report.error(skill, "frontmatter is missing `description`")
    elif len(description) > MAX_DESCRIPTION_CHARS:
        report.error(
            skill,
            f"description is {len(description)} chars, over the {MAX_DESCRIPTION_CHARS} limit",
        )
    elif len(description) < 40:
        report.warn(skill, "description is very short; it carries skill discovery, add WHAT + WHEN")


def check_sections(skill: str, body: str, report: Report) -> None:
    found = sections_outside_fences(body)
    if not found:
        report.error(skill, "no '## ' sections found (SKILL.md has no scannable structure)")
        return

    present = [s for s in found if s in REQUIRED_SECTIONS]
    missing = [s for s in REQUIRED_SECTIONS if s not in found]
    for section in missing:
        report.error(skill, f"missing required section '## {section}'")

    order = {name: index for index, name in enumerate(REQUIRED_SECTIONS)}
    last = -1
    for section in present:
        if order[section] < last:
            report.error(skill, f"section '## {section}' is out of the canonical order")
        last = max(last, order[section])

    known = set(REQUIRED_SECTIONS) | OPTIONAL_SECTIONS
    for section in found:
        if section not in known:
            report.warn(skill, f"unexpected section '## {section}' (not in the docs/development-notes.md contract)")


def check_length(skill: str, text: str, report: Report) -> None:
    lines = len(text.splitlines())
    words = len(text.split())
    if lines > MAX_SKILL_LINES:
        report.error(
            skill,
            f"SKILL.md is {lines} lines, over the hard limit of {MAX_SKILL_LINES}; "
            f"move knowledge into references/",
        )
    elif lines > TARGET_SKILL_LINES:
        report.warn(skill, f"SKILL.md is {lines} lines, above the {TARGET_SKILL_LINES}-line target")
    if words > MAX_SKILL_WORDS:
        report.error(skill, f"SKILL.md is {words} words, over the hard limit of {MAX_SKILL_WORDS}")
    elif words > TARGET_SKILL_WORDS:
        report.warn(skill, f"SKILL.md is {words} words, above the {TARGET_SKILL_WORDS}-word target")


def check_reference_links(skill: str, skill_dir: str, body: str, report: Report) -> None:
    referenced: set[str] = set()
    for _, block in code_fence_blocks(body):
        if re.search(r"\b(cat|cp|mv|ls|rm|find|grep)\b.*(references|examples|scripts|assets)", block):
            report.warn(skill, "SKILL.md suggests shell access to its own resource directories")

    for match in LINK_RE.finditer(body):
        rel = match.group(1).rstrip("/.,)`")
        referenced.add(rel)
        if not os.path.exists(os.path.join(skill_dir, rel)):
            report.error(skill, f"SKILL.md references '{rel}' but the path does not exist")

    # Orphan detection: resource files never mentioned by SKILL.md.
    for asset_dir in ASSET_DIRS:
        abs_dir = os.path.join(skill_dir, asset_dir)
        if not os.path.isdir(abs_dir):
            continue
        for current, _dirs, files in os.walk(abs_dir):
            for filename in files:
                if filename.startswith(".") or filename in ("__pycache__",):
                    continue
                rel = os.path.relpath(os.path.join(current, filename), skill_dir)
                if rel not in referenced and os.path.basename(rel) not in body:
                    report.warn(skill, f"'{rel}' exists but SKILL.md never mentions it")

    check_reference_conditions(skill, body, referenced, report)


def check_reference_conditions(
    skill: str, body: str, referenced: set[str], report: Report
) -> None:
    """A References/Examples section must attach a load condition to each entry."""
    lines = body.splitlines()
    in_fence = False
    active: str | None = None
    entries: list[tuple[str, str]] = []
    for line in lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = SECTION_RE.match(line)
        if match:
            active = match.group(1).strip()
            continue
        if active in ("References", "Examples", "Scripts") and line.strip():
            entries.append((active, line))

    if not entries:
        if referenced & {r for r in referenced if r.split("/")[0] in ("references", "examples")}:
            report.warn(
                skill,
                "resource files are referenced outside a '## References' / '## Examples' section",
            )
        return

    for _section, line in entries:
        if not LINK_RE.search(line):
            continue
        # A usable entry carries explanatory context next to the path. Strip the paths and
        # markdown punctuation; whatever remains is the load condition. A bare link such as
        # "- `references/a.md`" leaves nothing behind and is the failure this check targets.
        residual = LINK_RE.sub(" ", line)
        residual = re.sub(r"[`*_\-–—:()\[\]/|.,;，。；：、\s]+", "", residual)
        if len(residual) < 8:
            report.error(
                skill,
                f"reference entry lacks a load condition: {line.strip()[:80]!r} "
                f"(state when to read it)",
            )


def check_conditional_sections(skill: str, skill_dir: str, body: str, report: Report) -> None:
    """`## Examples` / `## Scripts` are required once the matching directory is populated."""
    found = sections_outside_fences(body)
    for section, asset_dir in (("Examples", "examples"), ("Scripts", "scripts")):
        abs_dir = os.path.join(skill_dir, asset_dir)
        if not os.path.isdir(abs_dir):
            continue
        populated = any(
            not filename.startswith(".")
            for _root, _dirs, files in os.walk(abs_dir)
            for filename in files
        )
        if populated and section not in found:
            report.error(
                skill,
                f"'{asset_dir}/' contains files but SKILL.md has no '## {section}' section "
                f"listing them with load conditions",
            )


def check_encoding(skill: str, path: str, text: str, report: Report) -> None:
    if "\ufffd" in text:
        report.error(skill, f"{path} contains U+FFFD replacement characters (corrupted text)")
    box = {ch for ch in text if 0x2500 <= ord(ch) <= 0x257F}
    if box:
        sample = "".join(sorted(box)[:6])
        report.error(skill, f"{path} contains Box Drawing characters ({sample}); use ASCII - | +")

    # Arrows are only a hazard inside fenced blocks (diagrams, shell, pseudo-structure),
    # where ASCII alignment matters. In prose they render fine.
    for start_line, block in code_fence_blocks(body=text):
        for offset, line in enumerate(block.splitlines()):
            for char, replacement in (("\u2192", "->"), ("\u2190", "<-"), ("\u21d2", "=>")):
                if char in line:
                    report.warn(
                        skill,
                        f"{path}:{start_line + offset + 1} uses '{char}' inside a code fence; "
                        f"prefer '{replacement}'",
                    )
                    break


def check_references_section_shape(skill: str, body: str, report: Report) -> None:
    """Reject 'read all of these first' instructions."""
    lines = body.splitlines()
    in_fence = False
    active: str | None = None
    for line in lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = SECTION_RE.match(line)
        if match:
            active = match.group(1).strip()
            continue
        if active != "References":
            continue
        lowered = line.lower()
        if "before starting" in lowered or "read all" in lowered or "全部阅读" in lowered:
            report.error(skill, "'## References' instructs reading everything up front")


# ----------------------------------------------------------------- skill walk ---


def discover_skills() -> list[str]:
    names = []
    for entry in sorted(os.listdir(REPO_ROOT)):
        if entry.startswith(".") or entry == "scripts":
            continue
        if os.path.isfile(os.path.join(REPO_ROOT, entry, "SKILL.md")):
            names.append(entry)
    return names


def validate_skill(skill: str, report: Report) -> None:
    skill_dir = os.path.join(REPO_ROOT, skill)
    skill_md = os.path.join(skill_dir, "SKILL.md")
    try:
        with open(skill_md, encoding="utf-8") as handle:
            text = handle.read()
    except OSError as exc:
        report.error(skill, f"cannot read SKILL.md: {exc}")
        return

    fields, body = parse_frontmatter(text)
    check_frontmatter(skill, fields, report)
    check_sections(skill, body, report)
    check_length(skill, text, report)
    check_reference_links(skill, skill_dir, body, report)
    check_references_section_shape(skill, body, report)
    check_conditional_sections(skill, skill_dir, body, report)
    check_encoding(skill, "SKILL.md", text, report)

    for asset_dir in ASSET_DIRS:
        abs_dir = os.path.join(skill_dir, asset_dir)
        if not os.path.isdir(abs_dir):
            continue
        for current, _dirs, files in os.walk(abs_dir):
            for filename in files:
                if filename.startswith("."):
                    continue
                full = os.path.join(current, filename)
                try:
                    with open(full, "rb") as handle:
                        raw = handle.read()
                except OSError:
                    continue
                try:
                    decoded = raw.decode("utf-8")
                except UnicodeDecodeError:
                    continue  # binary asset
                rel = os.path.relpath(full, skill_dir)
                check_encoding(skill, rel, decoded, report)


# -------------------------------------------------------------------- README ---


def check_readme(report: Report, skills: list[str]) -> None:
    total = len(skills)
    patterns = [
        (r"(\d+)\s+Skills\b", "English heading"),
        (r"(\d+)\s+[Ss]kills\b", "English heading"),
        (r"(\d+)\s*个技能", "Chinese heading"),
    ]
    for filename, lang in (("README.md", "EN"), ("README.zh-CN.md", "ZH")):
        path = os.path.join(REPO_ROOT, filename)
        if not os.path.isfile(path):
            report.error("README", f"{filename} is missing")
            continue
        with open(path, encoding="utf-8") as handle:
            text = handle.read()

        declared = {int(m.group(1)) for m in re.finditer(patterns[2][0], text)}
        declared |= {int(m.group(1)) for m in re.finditer(r"(\d+)\s+Skills\b", text)}
        for value in sorted(declared):
            if value != total:
                report.error(
                    "README",
                    f"{filename} ({lang}) declares {value} skills but {total} exist",
                )

        if not declared:
            report.warn("README", f"{filename} ({lang}) declares no skill count")

        for skill in skills:
            if skill not in text:
                report.warn("README", f"{filename} ({lang}) does not mention skill '{skill}'")

    report_declared = os.path.join(REPO_ROOT, "SKILLS-UPGRADE-AUDIT.md")
    if not os.path.exists(report_declared):
        for filename in ("README.md", "README.zh-CN.md"):
            path = os.path.join(REPO_ROOT, filename)
            if not os.path.isfile(path):
                continue
            with open(path, encoding="utf-8") as handle:
                if "SKILLS-UPGRADE-AUDIT.md" in handle.read():
                    report.error(
                        "README",
                        f"{filename} links SKILLS-UPGRADE-AUDIT.md, which does not exist",
                    )


# ---------------------------------------------------------------------- main ---


def main(argv: list[str]) -> int:
    strict = "--strict" in argv
    args = [a for a in argv if not a.startswith("--")]
    skills = discover_skills()

    if "--list" in argv:
        for skill in skills:
            print(skill)
        return 0

    if args:
        unknown = [a for a in args if a not in skills]
        if unknown:
            print(f"unknown skill(s): {', '.join(unknown)}")
            return 1
        targets = args
    else:
        targets = skills

    report = Report()
    for skill in targets:
        validate_skill(skill, report)
    if not args:
        check_readme(report, skills)

    for message in report.errors:
        print(f"ERROR   {message}")
    for message in report.warnings:
        print(f"WARNING {message}")

    print(
        f"\nvalidated {len(targets)} skill(s): "
        f"{len(report.errors)} error(s), {len(report.warnings)} warning(s)"
    )
    if report.errors or (strict and report.warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
