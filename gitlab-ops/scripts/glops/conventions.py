"""Commit message 与 branch 命名规范校验。

规范采用 Conventional Commits 1.0.0 的收敛子集，只保留能机器判定、
且对 review 与 changelog 生成真正有用的约束；风格偏好（语言、大小写）
不强制。完整规范见 references/conventions.md。

同一份逻辑同时服务三个调用方，避免口径漂移：
  - AI 自查（glops commit check / glops branch check）
  - git hook（scripts/hooks/commit-msg）
  - CI 校验（glops commit check --range origin/main..HEAD）
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

TYPES = (
    "feat",
    "fix",
    "docs",
    "style",
    "refactor",
    "perf",
    "test",
    "build",
    "ci",
    "chore",
    "revert",
)

BRANCH_PREFIXES = (
    "feat",
    "fix",
    "hotfix",
    "docs",
    "refactor",
    "perf",
    "test",
    "build",
    "ci",
    "chore",
    "release",
    "experiment",
)

PROTECTED_BRANCHES = frozenset({"main", "master", "develop", "release"})

MAX_HEADER_WIDTH = 72
MAX_BRANCH_LENGTH = 60

HEADER_RE = re.compile(
    r"^(?P<type>[a-zA-Z]+)"
    r"(?:\((?P<scope>[^()]+)\))?"  # 宽松捕获，scope 合法性交给 E_SCOPE 精确诊断
    r"(?P<breaking>!)?"
    r":\s(?P<subject>.+)$"
)
MERGE_RE = re.compile(r"^Merge (branch|remote-tracking branch|pull request|tag) ")
REVERT_RE = re.compile(r'^Revert "')
TRAILER_RE = re.compile(r"^(BREAKING[ -]CHANGE|Closes|Fixes|Refs|Reviewed-by|Co-authored-by)\b", re.I)
ISSUE_REF_RE = re.compile(r"(?:Closes|Fixes|Refs)\s+#(\d+)", re.I)


@dataclass
class Finding:
    level: str  # "error" | "warning"
    code: str
    message: str

    def render(self) -> str:
        return f"[{self.level}] {self.code}: {self.message}"


def display_width(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(c) in ("W", "F") else 1 for c in text)


def is_auto_message(header: str) -> bool:
    return bool(MERGE_RE.match(header) or REVERT_RE.match(header))


def parse_header(header: str) -> dict | None:
    match = HEADER_RE.match(header)
    if not match:
        return None
    return {
        "type": match.group("type").lower(),
        "scope": match.group("scope"),
        "breaking": bool(match.group("breaking")),
        "subject": match.group("subject").strip(),
    }


def validate_commit(
    message: str,
    *,
    allow_merge: bool = True,
    require_issue_ref: bool = False,
) -> list[Finding]:
    findings: list[Finding] = []
    text = (message or "").strip()
    if not text:
        return [Finding("error", "E_EMPTY", "commit message 为空")]

    lines = text.splitlines()
    header = lines[0].rstrip()
    rest = [line for line in lines[1:]]

    if is_auto_message(header):
        if allow_merge:
            return findings
        return [Finding("error", "E_AUTO", "不允许直接提交 merge/revert 自动消息")]

    if not header.strip():
        findings.append(Finding("error", "E_HEADER_EMPTY", "第一行（header）为空"))
        return findings

    if display_width(header) > MAX_HEADER_WIDTH:
        findings.append(
            Finding(
                "error",
                "E_HEADER_LEN",
                f"header 显示宽度 {display_width(header)} 超过 {MAX_HEADER_WIDTH}；"
                "把细节移到 body",
            )
        )

    parsed = parse_header(header)
    if parsed is None:
        findings.append(
            Finding(
                "error",
                "E_FORMAT",
                "header 必须形如 'type(scope): subject'，例如 'fix(qa): 修正 3.451 容差判据'",
            )
        )
        return findings

    if parsed["type"] not in TYPES:
        findings.append(
            Finding(
                "error",
                "E_TYPE",
                f"type '{parsed['type']}' 不在允许集合内: {', '.join(TYPES)}",
            )
        )

    subject = parsed["subject"]
    if not subject:
        findings.append(Finding("error", "E_SUBJECT_EMPTY", "subject 为空"))
    else:
        if subject.endswith(("。", ".", "．")):
            findings.append(
                Finding("error", "E_SUBJECT_DOT", "subject 结尾不要加句号")
            )
        if subject[0].isupper() and subject.isascii():
            findings.append(
                Finding(
                    "warning",
                    "W_SUBJECT_CASE",
                    "建议 subject 小写开头（祈使语气），保持历史一致性",
                )
            )

    scope = parsed["scope"]
    if scope and not re.fullmatch(r"[a-z0-9][a-z0-9._/-]*", scope):
        findings.append(
            Finding("error", "E_SCOPE", f"scope '{scope}' 只允许小写字母、数字与 . _ / -")
        )

    # body 与 header 之间要求空行，否则 git log --oneline 之外的可读性受损
    if rest and rest[0].strip():
        findings.append(
            Finding("error", "E_BODY_GAP", "header 与 body 之间必须有一个空行")
        )

    body_lines = [line for line in rest if line.strip()]
    if body_lines and all(len(line) > 100 for line in body_lines):
        findings.append(
            Finding("warning", "W_BODY_WRAP", "body 建议按 72-100 列手工换行")
        )

    if require_issue_ref and not ISSUE_REF_RE.search(text):
        findings.append(
            Finding(
                "error",
                "E_ISSUE_REF",
                "缺少 issue 关联：在 footer 写 'Closes #<iid>' 或 'Refs #<iid>'",
            )
        )

    return findings


def validate_branch(name: str, *, allow_protected: bool = False) -> list[Finding]:
    findings: list[Finding] = []
    branch = (name or "").strip()
    if not branch:
        return [Finding("error", "E_BRANCH_EMPTY", "分支名为空")]

    if branch in PROTECTED_BRANCHES:
        if allow_protected:
            # 受保护分支天然不符合 feature 分支命名，放行时不做后续校验
            return findings
        findings.append(
            Finding(
                "error",
                "E_PROTECTED",
                f"'{branch}' 是受保护分支，禁止直接提交；请开 feature 分支",
            )
        )
        return findings

    if len(branch) > MAX_BRANCH_LENGTH:
        findings.append(
            Finding(
                "error",
                "E_BRANCH_LEN",
                f"分支名 {len(branch)} 字符超过 {MAX_BRANCH_LENGTH}",
            )
        )

    if " " in branch or any(ord(c) > 127 for c in branch):
        findings.append(
            Finding(
                "error",
                "E_BRANCH_CHARSET",
                "分支名只允许 ASCII：小写字母、数字、. _ / -（不要空格或中文）",
            )
        )

    if branch.count("/") != 1:
        findings.append(
            Finding(
                "error",
                "E_BRANCH_SHAPE",
                "分支名必须为 '<type>/<slug>' 两段式，例如 'feat/qa-453-tolerance'",
            )
        )
        return findings

    prefix, slug = branch.split("/", 1)
    if prefix not in BRANCH_PREFIXES:
        findings.append(
            Finding(
                "error",
                "E_BRANCH_PREFIX",
                f"前缀 '{prefix}' 不在允许集合内: {', '.join(BRANCH_PREFIXES)}",
            )
        )
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", slug):
        findings.append(
            Finding(
                "error",
                "E_BRANCH_SLUG",
                f"slug '{slug}' 只能包含小写字母、数字与 . _ -，且以字母或数字开头",
            )
        )
    return findings


def slugify(text: str, *, max_length: int = 40) -> str:
    """把标题压成 kebab slug。非 ASCII 字符直接丢弃，全丢弃时回退为空串。"""
    lowered = text.lower()
    ascii_only = "".join(c if c.isascii() else " " for c in lowered)
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_only).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    return slug[:max_length].strip("-")


def suggest_branch(
    title: str,
    *,
    issue: int | str | None = None,
    kind: str = "feat",
) -> str:
    """从 issue 标题生成分支名，例如 feat/12-fix-restart-race。"""
    prefix = kind if kind in BRANCH_PREFIXES else "feat"
    slug = slugify(title)
    parts = [str(issue)] if issue else []
    if slug:
        parts.append(slug)
    name = "-".join(parts) or "work"
    if len(f"x/{name}") > MAX_BRANCH_LENGTH:
        name = name[: MAX_BRANCH_LENGTH - 3].strip("-")
    return f"{prefix}/{name}"


def suggest_commit(kind: str, scope: str | None, subject: str) -> str:
    prefix = kind if kind in TYPES else "chore"
    head = f"{prefix}({scope})" if scope else prefix
    return f"{head}: {subject.strip().rstrip('。.')}"


def extract_issue_refs(message: str) -> list[int]:
    return [int(m) for m in ISSUE_REF_RE.findall(message or "")]


def has_findings(findings: list[Finding], level: str | None = None) -> bool:
    if level is None:
        return bool(findings)
    return any(f.level == level for f in findings)
