"""issue 子命令：list / show / create / update / comment / close / reopen。"""

from __future__ import annotations

import json

from ..formatting import short_date
from .base import (
    labels_to_str,
    read_body,
    resolve_milestone_id,
    resolve_user_id,
    short,
    user_name,
)


def register(subparsers, common) -> None:
    parser = subparsers.add_parser("issue", parents=[common], help="issue 查询与管理")
    sub = parser.add_subparsers(dest="issue_cmd", required=True)

    p_list = sub.add_parser("list", parents=[common], help="列出 issue")
    p_list.add_argument("--state", default="opened", choices=["opened", "closed", "all"])
    p_list.add_argument("-l", "--label", action="append", help="按 label 过滤，可重复")
    p_list.add_argument("-s", "--search", help="按标题/描述搜索")
    p_list.add_argument("-a", "--assignee", help="按 assignee username 过滤")
    p_list.add_argument("-m", "--milestone", help="按 milestone 标题过滤")
    p_list.add_argument("-n", "--limit", type=int, default=30)
    p_list.add_argument("--sort", default="updated_at")
    p_list.add_argument("--order", default="desc", choices=["asc", "desc"])
    p_list.set_defaults(func=_cmd_list)

    p_show = sub.add_parser("show", parents=[common], help="查看 issue 详情")
    p_show.add_argument("iid", type=int)
    p_show.add_argument("--comments", action="store_true", help="同时输出评论")
    p_show.set_defaults(func=_cmd_show)

    p_create = sub.add_parser("create", parents=[common], help="创建 issue")
    p_create.add_argument("--title", required=True)
    p_create.add_argument("-d", "--description", help="正文，支持 @文件 与 -（stdin）")
    p_create.add_argument("--body-file", help="从文件读取正文")
    p_create.add_argument("-l", "--label", action="append")
    p_create.add_argument("-a", "--assignee", help="assignee username 或 id")
    p_create.add_argument("-m", "--milestone", help="milestone 标题或 id")
    p_create.add_argument("--due-date", help="YYYY-MM-DD")
    p_create.add_argument("--confidential", action="store_true")
    p_create.set_defaults(func=_cmd_create)

    p_update = sub.add_parser("update", parents=[common], help="修改 issue 字段")
    p_update.add_argument("iid", type=int)
    p_update.add_argument("--title")
    p_update.add_argument("-d", "--description")
    p_update.add_argument("--body-file")
    p_update.add_argument("-l", "--label", action="append", help="整体替换 label 集合")
    p_update.add_argument("-a", "--assignee")
    p_update.add_argument("-m", "--milestone")
    p_update.set_defaults(func=_cmd_update)

    p_comment = sub.add_parser("comment", parents=[common], help="追加评论")
    p_comment.add_argument("iid", type=int)
    p_comment.add_argument("-m", "--message", required=True, help="支持 @文件 与 -（stdin）")
    p_comment.set_defaults(func=_cmd_comment)

    for name, help_text in (("close", "关闭 issue"), ("reopen", "重新打开 issue")):
        p = sub.add_parser(name, parents=[common], help=help_text)
        p.add_argument("iid", type=int)
        p.set_defaults(func=_cmd_toggle, state_event="close" if name == "close" else "reopen")


# ---- 实现 -------------------------------------------------------------


def _cmd_list(ctx, args) -> int:
    params = {
        "state": args.state,
        "labels": ",".join(args.label) if args.label else None,
        "search": args.search,
        "assignee_username": args.assignee,
        "milestone": args.milestone,
        "order_by": args.sort,
        "sort": args.order,
    }
    issues = ctx.client.ppaginate("/issues", project=ctx.project, limit=args.limit, **params)
    rows = [
        [
            str(i.get("iid")),
            i.get("state", ""),
            short(i.get("title"), 56),
            labels_to_str(i.get("labels")),
            user_name(i.get("assignee")),
            short_date(i.get("updated_at")),
        ]
        for i in issues
    ]
    ctx.emit(
        ["iid", "state", "title", "labels", "assignee", "updated"],
        rows,
        issues,
        max_widths=[6, 7, 56, 24, 14, 16],
    )
    if not ctx.json_mode and issues:
        opened = sum(1 for i in issues if i.get("state") == "opened")
        ctx.note(f"\n共 {len(issues)} 条（opened {opened}）")
    return 0


def _cmd_show(ctx, args) -> int:
    issue = ctx.client.pget(f"/issues/{args.iid}", project=ctx.project)
    payload = dict(issue)
    if args.comments:
        payload["notes"] = ctx.client.ppaginate(
            f"/issues/{args.iid}/notes", project=ctx.project, limit=100, sort="asc"
        )

    if ctx.json_mode:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"#{issue.get('iid')}  {issue.get('title')}")
    print(f"state    : {issue.get('state')}")
    print(f"author   : {user_name(issue.get('author'))}")
    print(f"assignee : {user_name(issue.get('assignee')) or '-'}")
    print(f"labels   : {labels_to_str(issue.get('labels')) or '-'}")
    milestone = issue.get("milestone") or {}
    print(f"milestone: {milestone.get('title') or '-'}")
    print(f"updated  : {short_date(issue.get('updated_at'))}")
    print(f"url      : {issue.get('web_url')}")
    body = (issue.get("description") or "").strip()
    print("\n--- description ---")
    print(body or "(空)")
    if args.comments:
        print("\n--- notes ---")
        for note in payload.get("notes", []):
            if note.get("system"):
                continue
            print(f"[{short_date(note.get('created_at'))}] {user_name(note.get('author'))}: "
                  f"{(note.get('body') or '').strip()}")
    return 0


def _cmd_create(ctx, args) -> int:
    data = {
        "title": args.title,
        "description": read_body(args.description, args.body_file),
        "confidential": args.confidential or None,
        "due_date": args.due_date,
    }
    if args.label:
        data["labels"] = ",".join(args.label)

    if ctx.dry_run:
        # 预览不解析 username / milestone 的 id，避免发起任何请求
        preview = {k: v for k, v in data.items() if v is not None}
        if args.assignee:
            preview["assignee"] = args.assignee
        if args.milestone:
            preview["milestone"] = args.milestone
        ctx.note(f"[dry-run] 将创建 issue: {args.title}")
        print(json.dumps(preview, ensure_ascii=False, indent=2))
        return 0

    client = ctx.client
    if args.assignee:
        data["assignee_ids"] = [resolve_user_id(client, args.assignee)]
    if args.milestone:
        data["milestone_id"] = resolve_milestone_id(client, ctx.project, args.milestone)

    issue = client.ppost("/issues", data, project=ctx.project)
    if ctx.json_mode:
        print(json.dumps(issue, ensure_ascii=False, indent=2))
    else:
        print(f"已创建 #{issue.get('iid')}: {issue.get('title')}")
        print(f"url: {issue.get('web_url')}")
    return 0


def _cmd_update(ctx, args) -> int:
    data = {
        "title": args.title,
        "description": read_body(args.description, args.body_file),
    }
    if args.label is not None:
        data["labels"] = ",".join(args.label)

    if ctx.dry_run:
        preview = {k: v for k, v in data.items() if v is not None}
        if args.assignee:
            preview["assignee"] = args.assignee
        if args.milestone:
            preview["milestone"] = args.milestone
        if not preview:
            raise SystemExit("没有要修改的字段")
        ctx.note(f"[dry-run] 将更新 #{args.iid}: {', '.join(preview)}")
        return 0

    if args.assignee:
        data["assignee_ids"] = [resolve_user_id(ctx.client, args.assignee)]
    if args.milestone:
        data["milestone_id"] = resolve_milestone_id(ctx.client, ctx.project, args.milestone)

    data = {k: v for k, v in data.items() if v is not None}
    if not data:
        raise SystemExit("没有要修改的字段")

    issue = ctx.client.pput(f"/issues/{args.iid}", data, project=ctx.project)
    if ctx.json_mode:
        print(json.dumps(issue, ensure_ascii=False, indent=2))
    else:
        print(f"已更新 #{issue.get('iid')}（字段: {', '.join(data)}）")
    return 0


def _cmd_comment(ctx, args) -> int:
    body = read_body(args.message, None)
    if not body or not body.strip():
        raise SystemExit("评论内容为空")
    if ctx.dry_run:
        ctx.note(f"[dry-run] 将在 #{args.iid} 留言 {len(body)} 字符")
        return 0
    note = ctx.client.ppost(
        f"/issues/{args.iid}/notes", {"body": body}, project=ctx.project
    )
    if ctx.json_mode:
        print(json.dumps(note, ensure_ascii=False, indent=2))
    else:
        print(f"已评论 #{args.iid}（note id {note.get('id')}）")
    return 0


def _cmd_toggle(ctx, args, state_event: str = "close") -> int:
    if ctx.dry_run:
        ctx.note(f"[dry-run] 将 {'关闭' if state_event == 'close' else '重开'} #{args.iid}")
        return 0
    issue = ctx.client.pput(
        f"/issues/{args.iid}", {"state_event": state_event}, project=ctx.project
    )
    print(f"#{issue.get('iid')} 现在状态: {issue.get('state')}")
    return 0
