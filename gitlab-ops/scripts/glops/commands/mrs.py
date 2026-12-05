"""merge request 子命令：list / show / create / merge / approve / comment / diff / close。

merge 属于不可逆操作（历史已合并），必须 --yes。
"""

from __future__ import annotations

import json

from ..config import detect_branch
from ..formatting import short_date
from .base import labels_to_str, read_body, resolve_user_id, short, user_name


def register(subparsers, common) -> None:
    parser = subparsers.add_parser("mr", parents=[common], help="merge request 查询与管理")
    sub = parser.add_subparsers(dest="mr_cmd", required=True)

    p_list = sub.add_parser("list", parents=[common], help="列出 MR")
    p_list.add_argument("--state", default="opened", choices=["opened", "closed", "merged", "all"])
    p_list.add_argument("--source", help="源分支")
    p_list.add_argument("--target", help="目标分支")
    p_list.add_argument("-a", "--author", help="author username")
    p_list.add_argument("-l", "--label", action="append")
    p_list.add_argument("-n", "--limit", type=int, default=30)
    p_list.set_defaults(func=_cmd_list)

    p_show = sub.add_parser("show", parents=[common], help="查看 MR 详情")
    p_show.add_argument("iid", type=int)
    p_show.add_argument("--comments", action="store_true")
    p_show.add_argument("--changes", action="store_true", help="附带文件级 diff 统计")
    p_show.set_defaults(func=_cmd_show)

    p_create = sub.add_parser("create", parents=[common], help="创建 MR")
    p_create.add_argument("--source", help="源分支，默认取当前分支")
    p_create.add_argument("--target", help="目标分支，默认取项目 default_branch")
    p_create.add_argument("--title", required=True)
    p_create.add_argument("-d", "--description")
    p_create.add_argument("--body-file")
    p_create.add_argument("--draft", action="store_true")
    p_create.add_argument("--squash", action="store_true")
    p_create.add_argument("--remove-source-branch", action="store_true")
    p_create.add_argument("-l", "--label", action="append")
    p_create.add_argument("--assignee")
    p_create.add_argument("--close-issue", action="append", type=int, help="合并后自动关闭的 issue iid")
    p_create.set_defaults(func=_cmd_create)

    p_merge = sub.add_parser("merge", parents=[common], help="合并 MR（高风险，需 --yes）")
    p_merge.add_argument("iid", type=int)
    p_merge.add_argument("--squash", action="store_true")
    p_merge.add_argument("--remove-source-branch", action="store_true")
    p_merge.add_argument("--when-pipeline-succeeds", action="store_true",
                         help="流水线通过后自动合并")
    p_merge.set_defaults(func=_cmd_merge)

    for name, help_text in (("approve", "批准 MR"), ("close", "关闭 MR")):
        p = sub.add_parser(name, parents=[common], help=help_text)
        p.add_argument("iid", type=int)
        p.set_defaults(func=_cmd_approve if name == "approve" else _cmd_close)

    p_comment = sub.add_parser("comment", parents=[common], help="在 MR 上评论")
    p_comment.add_argument("iid", type=int)
    p_comment.add_argument("-m", "--message", required=True)
    p_comment.set_defaults(func=_cmd_comment)

    p_diff = sub.add_parser("diff", parents=[common], help="查看 MR 文件级变更")
    p_diff.add_argument("iid", type=int)
    p_diff.add_argument("--stat-only", action="store_true")
    p_diff.set_defaults(func=_cmd_diff)


# ---- 实现 -------------------------------------------------------------


def _project_default_branch(ctx) -> str:
    project = ctx.client.pget("", project=ctx.project)
    return project.get("default_branch") or "main"


def _cmd_list(ctx, args) -> int:
    params = {
        "state": args.state,
        "source_branch": args.source,
        "target_branch": args.target,
        "labels": ",".join(args.label) if args.label else None,
        "order_by": "updated_at",
        "sort": "desc",
    }
    if args.author:
        params["author_username"] = args.author
    mrs = ctx.client.ppaginate("/merge_requests", project=ctx.project, limit=args.limit, **params)
    rows = [
        [
            f"!{m.get('iid')}",
            m.get("state", ""),
            short(m.get("title"), 50),
            f"{m.get('source_branch', '')} -> {m.get('target_branch', '')}",
            "DRAFT" if m.get("draft") or m.get("work_in_progress") else "",
            user_name(m.get("author")),
            short_date(m.get("updated_at")),
        ]
        for m in mrs
    ]
    ctx.emit(
        ["iid", "state", "title", "branches", "flag", "author", "updated"],
        rows,
        mrs,
        max_widths=[8, 7, 50, 44, 6, 14, 16],
    )
    return 0


def _cmd_show(ctx, args) -> int:
    mr = ctx.client.pget(f"/merge_requests/{args.iid}", project=ctx.project)
    payload = dict(mr)
    if args.comments:
        payload["notes"] = ctx.client.ppaginate(
            f"/merge_requests/{args.iid}/notes", project=ctx.project, limit=100, sort="asc"
        )
    if args.changes:
        payload["changes"] = ctx.client.pget(
            f"/merge_requests/{args.iid}/changes", project=ctx.project
        )

    if ctx.json_mode:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"!{mr.get('iid')}  {mr.get('title')}")
    print(f"state    : {mr.get('state')}"
          + (" (draft)" if mr.get("draft") or mr.get("work_in_progress") else ""))
    print(f"branches : {mr.get('source_branch')} -> {mr.get('target_branch')}")
    print(f"author   : {user_name(mr.get('author'))}")
    print(f"assignee : {user_name(mr.get('assignee')) or '-'}")
    print(f"reviewers: {', '.join(user_name(r) for r in mr.get('reviewers') or []) or '-'}")
    print(f"merge    : {mr.get('merge_status') or '-'}"
          + (" / has conflicts" if mr.get("has_conflicts") else ""))
    print(f"pipeline : {(mr.get('head_pipeline') or {}).get('status') or '-'}")
    print(f"labels   : {labels_to_str(mr.get('labels')) or '-'}")
    print(f"url      : {mr.get('web_url')}")
    body = (mr.get("description") or "").strip()
    print("\n--- description ---")
    print(body or "(空)")

    if args.changes:
        changes = (payload.get("changes") or {}).get("changes") or []
        print(f"\n--- changes ({len(changes)} files) ---")
        for item in changes:
            marker = "new" if item.get("new_file") else ("del" if item.get("deleted_file") else "mod")
            print(f"  [{marker}] {item.get('new_path')}")

    if args.comments:
        print("\n--- notes ---")
        for note in payload.get("notes", []):
            if note.get("system"):
                continue
            print(f"[{short_date(note.get('created_at'))}] {user_name(note.get('author'))}: "
                  f"{(note.get('body') or '').strip()}")
    return 0


def _cmd_create(ctx, args) -> int:
    source = args.source or detect_branch(cwd=ctx.cwd)
    if not source or source == "HEAD":
        raise SystemExit("无法确定源分支：不在 git 仓库或处于 detached HEAD，请用 --source 指定")

    if ctx.dry_run:
        # 预览不查默认分支、不解析 assignee，保证零请求
        target = args.target or "<project default>"
        if source == target:
            raise SystemExit(f"源分支与目标分支相同（{source}），无法创建 MR")
        ctx.note(f"[dry-run] 将创建 MR {source} -> {target}: {args.title}")
        return 0

    target = args.target or _project_default_branch(ctx)
    if source == target:
        raise SystemExit(f"源分支与目标分支相同（{source}），无法创建 MR")

    data = {
        "source_branch": source,
        "target_branch": target,
        "title": args.title,
        "description": read_body(args.description, args.body_file),
        "squash": args.squash or None,
        "remove_source_branch": args.remove_source_branch or None,
    }
    if args.label:
        data["labels"] = ",".join(args.label)
    if args.assignee:
        data["assignee_id"] = resolve_user_id(ctx.client, args.assignee)
    if args.close_issue:
        data["description"] = (data.get("description") or "") + "".join(
            f"\n\nCloses #{iid}" for iid in args.close_issue
        )

    if args.draft and data["title"] and not data["title"].lower().startswith(("draft:", "wip:")):
        data["title"] = f"Draft: {data['title']}"

    mr = ctx.client.ppost("/merge_requests", data, project=ctx.project)
    if ctx.json_mode:
        print(json.dumps(mr, ensure_ascii=False, indent=2))
    else:
        print(f"已创建 !{mr.get('iid')}: {mr.get('title')}")
        print(f"url: {mr.get('web_url')}")
    return 0


def _cmd_merge(ctx, args) -> int:
    if not ctx.require_confirm(f"合并 MR !{args.iid}" + ("（squash）" if args.squash else "")):
        return 0
    data = {
        "squash": args.squash or None,
        "should_remove_source_branch": args.remove_source_branch or None,
        "merge_when_pipeline_succeeds": args.when_pipeline_succeeds or None,
    }
    mr = ctx.client.pput(
        f"/merge_requests/{args.iid}/merge",
        {k: v for k, v in data.items() if v is not None},
        project=ctx.project,
    )
    print(f"!{mr.get('iid')} 状态: {mr.get('state')}")
    if mr.get("merge_commit_sha"):
        print(f"merge commit: {mr.get('merge_commit_sha')}")
    return 0


def _cmd_approve(ctx, args) -> int:
    result = ctx.client.ppost(
        f"/merge_requests/{args.iid}/approve", {}, project=ctx.project
    )
    print(f"已批准 !{args.iid}")
    if isinstance(result, dict) and result.get("approved_by"):
        print("approvers: " + ", ".join(user_name(u) for u in result["approved_by"]))
    return 0


def _cmd_close(ctx, args) -> int:
    mr = ctx.client.pput(
        f"/merge_requests/{args.iid}", {"state_event": "close"}, project=ctx.project
    )
    print(f"!{mr.get('iid')} 状态: {mr.get('state')}")
    return 0


def _cmd_comment(ctx, args) -> int:
    body = read_body(args.message, None)
    if not body or not body.strip():
        raise SystemExit("评论内容为空")
    note = ctx.client.ppost(
        f"/merge_requests/{args.iid}/notes", {"body": body}, project=ctx.project
    )
    print(f"已评论 !{args.iid}（note id {note.get('id')}）")
    return 0


def _cmd_diff(ctx, args) -> int:
    diffs = ctx.client.ppaginate(
        f"/merge_requests/{args.iid}/diffs", project=ctx.project, limit=500
    )
    rows = []
    for item in diffs:
        body = item.get("diff") or ""
        adds = sum(1 for line in body.splitlines() if line.startswith("+") and not line.startswith("+++"))
        dels = sum(1 for line in body.splitlines() if line.startswith("-") and not line.startswith("---"))
        marker = "new" if item.get("new_file") else ("del" if item.get("deleted_file") else "mod")
        rows.append([marker, item.get("new_path", ""), f"+{adds}", f"-{dels}"])

    if ctx.json_mode:
        print(json.dumps(diffs, ensure_ascii=False, indent=2))
        return 0
    if args.stat_only:
        headers = ["flag", "file", "add", "del"]
        ctx.emit(headers, rows, diffs, aligns=["left", "left", "right", "right"])
        total_a = sum(int(r[2][1:]) for r in rows)
        total_d = sum(int(r[3][1:]) for r in rows)
        ctx.note(f"\n{len(rows)} 个文件，+{total_a} / -{total_d}")
        return 0
    for item in diffs:
        print(f"\n===== {item.get('new_path')} =====")
        print(item.get("diff") or "(binary or empty)")
    return 0
