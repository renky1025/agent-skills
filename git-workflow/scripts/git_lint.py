#!/usr/bin/env python3
"""commit message 与 branch 命名校验的独立入口。

纯本地：不读网络、不读配置、不依赖第三方库，可在 git hook 与 CI 中安全调用。
退出码：0 = 通过（可能带 warning），1 = 存在 error（`--strict` 下任何 finding 都算失败）。

用法:
    python3 git_lint.py commit -m "feat(qa): ..."
    python3 git_lint.py commit -f .git/COMMIT_EDITMSG      # hook 用
    python3 git_lint.py commit --range origin/main..HEAD
    python3 git_lint.py branch                             # 校验当前分支
    python3 git_lint.py branch feat/12-fix
    python3 git_lint.py branch-name --title "..." --issue 12 --kind fix
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lint_rules as rules  # noqa: E402


def _git(args: list[str]) -> str:
    proc = subprocess.run(["git", *args], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} 失败: {proc.stderr.strip()}")
    return proc.stdout


def _report(findings: list[rules.Finding], *, json_mode: bool, subject: str, strict: bool) -> int:
    failed = rules.has_findings(findings, "error") or (strict and bool(findings))
    if json_mode:
        print(json.dumps(
            {"subject": subject, "ok": not failed, "findings": [f.__dict__ for f in findings]},
            ensure_ascii=False,
            indent=2,
        ))
    else:
        if not findings:
            print(f"OK  {subject}")
        for finding in findings:
            print(finding.render())
    return 1 if failed else 0


def cmd_commit(args: argparse.Namespace) -> int:
    if args.range:
        raw = _git(["log", "--format=%H%x00%B%x01", args.range])
        entries = [e for e in raw.split("\x01") if e.strip()]
        failing: list[str] = []
        for entry in entries:
            sha, _, body = entry.partition("\x00")
            findings = rules.validate_commit(body, require_issue_ref=args.require_issue_ref)
            if rules.has_findings(findings, "error") or (args.strict and findings):
                failing.append(sha[:8])
                if not args.json:
                    print(f"\n{sha[:8]}:")
                _report(findings, json_mode=args.json,
                        subject=(body.strip().splitlines() or [""])[0][:70], strict=args.strict)
        if args.json:
            print(json.dumps({"range": args.range, "commits": len(entries), "failing": failing},
                             ensure_ascii=False, indent=2))
        elif not failing:
            print(f"OK  {len(entries)} 个提交全部符合规范")
        return 1 if failing else 0

    if args.file:
        message = Path(args.file).read_text(encoding="utf-8")
    elif args.message is not None:
        message = args.message
    else:
        raise SystemExit("需要 -m / -f / --range 之一")

    findings = rules.validate_commit(message, require_issue_ref=args.require_issue_ref)
    subject = (message.strip().splitlines() or [""])[0][:70]
    return _report(findings, json_mode=args.json, subject=subject, strict=args.strict)


def cmd_branch(args: argparse.Namespace) -> int:
    name = args.name
    if not name:
        name = _git(["rev-parse", "--abbrev-ref", "HEAD"]).strip()
        if name == "HEAD":
            print("detached HEAD，跳过分支名校验")
            return 0
    findings = rules.validate_branch(name, allow_protected=args.allow_protected)
    return _report(findings, json_mode=args.json, subject=name, strict=args.strict)


def cmd_branch_name(args: argparse.Namespace) -> int:
    name = rules.suggest_branch(args.title, issue=args.issue, kind=args.kind)
    if args.json:
        print(json.dumps({"branch": name, "title": args.title}, ensure_ascii=False, indent=2))
    else:
        print(name)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="git-lint", description="commit / branch 规范校验（纯本地）")
    parser.add_argument("--json", action="store_true", help="输出 JSON（供脚本与 agent 解析）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_commit = sub.add_parser("commit", help="校验 commit message")
    p_commit.add_argument("-m", "--message", help="直接给出消息")
    p_commit.add_argument("-f", "--file", help="从文件读取（git hook 用）")
    p_commit.add_argument("--range", help="校验区间内所有提交，如 origin/main..HEAD")
    p_commit.add_argument("--require-issue-ref", action="store_true", help="要求 footer 含 Closes/Refs #N")
    p_commit.add_argument("--strict", action="store_true", help="把 warning 也视为失败")
    p_commit.set_defaults(func=cmd_commit)

    p_branch = sub.add_parser("branch", help="校验分支名")
    p_branch.add_argument("name", nargs="?", help="分支名，省略则检查当前分支")
    p_branch.add_argument("--allow-protected", action="store_true", help="允许 main/master 等保护分支名")
    p_branch.add_argument("--strict", action="store_true", help="把 warning 也视为失败")
    p_branch.set_defaults(func=cmd_branch)

    p_name = sub.add_parser("branch-name", help="从标题生成合规分支名")
    p_name.add_argument("--title", required=True)
    p_name.add_argument("--issue", help="issue 编号，作为分支名前缀")
    p_name.add_argument("--kind", default="feat", choices=list(rules.BRANCH_PREFIXES))
    p_name.set_defaults(func=cmd_branch_name)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
