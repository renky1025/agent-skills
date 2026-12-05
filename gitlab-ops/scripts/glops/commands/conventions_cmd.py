"""规范子命令（lint 域）：commit message 与 branch 命名校验、分支名生成。

这些命令只读本地信息，不访问 API，可安全在 git hook 与 CI 中调用。
退出码：0 = 通过（可能有 warning），1 = 存在 error。
"""

from __future__ import annotations

import json
import subprocess

from .. import conventions as cv


def register(subparsers, common) -> None:
    parser = subparsers.add_parser("lint", parents=[common], help="commit / branch 规范校验（纯本地）")
    sub = parser.add_subparsers(dest="lint_cmd", required=True)

    p_commit = sub.add_parser("commit", parents=[common], help="校验 commit message")
    p_commit.add_argument("-m", "--message", help="直接给出消息")
    p_commit.add_argument("-f", "--file", help="从文件读取（git hook 用）")
    p_commit.add_argument("--range", help="校验区间内所有提交，如 origin/main..HEAD")
    p_commit.add_argument("--require-issue-ref", action="store_true",
                          help="要求 footer 含 Closes/Refs #N")
    p_commit.add_argument("--strict", action="store_true",
                          help="把 warning 也视为失败")
    p_commit.set_defaults(func=_cmd_commit_check)

    p_branch = sub.add_parser("branch", parents=[common], help="校验分支名")
    p_branch.add_argument("name", nargs="?", help="分支名，省略则检查当前分支")
    p_branch.add_argument("--allow-protected", action="store_true")
    p_branch.add_argument("--strict", action="store_true")
    p_branch.set_defaults(func=_cmd_branch_check)

    p_name = sub.add_parser("branch-name", parents=[common], help="从标题生成合规分支名")
    p_name.add_argument("--title", required=True)
    p_name.add_argument("--issue", help="issue iid，作为前缀")
    p_name.add_argument("--kind", default="feat", choices=list(cv.BRANCH_PREFIXES))
    p_name.set_defaults(func=_cmd_branch_name)


def _read_git(args: list[str]) -> str:
    proc = subprocess.run(["git", *args], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} 失败: {proc.stderr.strip()}")
    return proc.stdout


def _report(findings: list[cv.Finding], *, json_mode: bool, subject: str, strict: bool) -> int:
    errors = cv.has_findings(findings, "error")
    failed = errors or (strict and bool(findings))
    if json_mode:
        print(json.dumps(
            {
                "subject": subject,
                "ok": not failed,
                "findings": [f.__dict__ for f in findings],
            },
            ensure_ascii=False,
            indent=2,
        ))
    else:
        if not findings:
            print(f"OK  {subject}")
        for finding in findings:
            print(finding.render())
    return 1 if failed else 0


def _cmd_commit_check(ctx, args) -> int:
    if args.range:
        raw = _read_git(["log", "--format=%H%x00%B%x01", args.range])
        entries = [e for e in raw.split("\x01") if e.strip()]
        exit_code = 0
        failing: list[str] = []
        for entry in entries:
            sha, _, body = entry.partition("\x00")
            findings = cv.validate_commit(body, require_issue_ref=args.require_issue_ref)
            if cv.has_findings(findings, "error") or (args.strict and findings):
                failing.append(sha[:8])
                if not ctx.json_mode:
                    print(f"\n{sha[:8]}:")
                _report(
                    findings,
                    json_mode=ctx.json_mode,
                    subject=(body.strip().splitlines() or [""])[0][:70],
                    strict=args.strict,
                )
                exit_code = 1
        if ctx.json_mode:
            print(json.dumps(
                {"range": args.range, "commits": len(entries), "failing": failing},
                ensure_ascii=False, indent=2,
            ))
        elif not failing:
            print(f"OK  {len(entries)} 个提交全部符合规范")
        return exit_code

    if args.file:
        with open(args.file, encoding="utf-8") as handle:
            message = handle.read()
    elif args.message is not None:
        message = args.message
    else:
        raise SystemExit("需要 --message / --file / --range 之一")

    findings = cv.validate_commit(message, require_issue_ref=args.require_issue_ref)
    subject = (message.strip().splitlines() or [""])[0][:70]
    return _report(findings, json_mode=ctx.json_mode, subject=subject, strict=args.strict)


def _cmd_branch_check(ctx, args) -> int:
    name = args.name
    if not name:
        proc = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            raise SystemExit("不在 git 仓库内，且未提供分支名")
        name = proc.stdout.strip()
        if name == "HEAD":
            print("detached HEAD，跳过分支名校验")
            return 0
    findings = cv.validate_branch(name, allow_protected=args.allow_protected)
    return _report(findings, json_mode=ctx.json_mode, subject=name, strict=args.strict)


def _cmd_branch_name(ctx, args) -> int:
    name = cv.suggest_branch(args.title, issue=args.issue, kind=args.kind)
    if ctx.json_mode:
        print(json.dumps({"branch": name, "title": args.title}, ensure_ascii=False, indent=2))
    else:
        print(name)
    return 0
