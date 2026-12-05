"""仓库子命令：branch / commit / file / tag。

分支删除不可逆（远端引用消失），必须 --yes。
"""

from __future__ import annotations

import json
import sys
import urllib.parse

from ..formatting import short_date
from .base import short, user_name


def register(subparsers, common) -> None:
    p_branch = subparsers.add_parser("branch", parents=[common], help="分支查询与管理")
    bsub = p_branch.add_subparsers(dest="branch_cmd", required=True)

    p_list = bsub.add_parser("list", parents=[common], help="列出分支")
    p_list.add_argument("-s", "--search")
    p_list.add_argument("-n", "--limit", type=int, default=50)
    p_list.set_defaults(func=_cmd_branch_list)

    p_create = bsub.add_parser("create", parents=[common], help="创建分支")
    p_create.add_argument("name")
    p_create.add_argument("--ref", help="起点分支或 sha，默认项目 default_branch")
    p_create.set_defaults(func=_cmd_branch_create)

    p_del = bsub.add_parser("delete", parents=[common], help="删除分支（高风险，需 --yes）")
    p_del.add_argument("name")
    p_del.set_defaults(func=_cmd_branch_delete)

    p_commit = subparsers.add_parser("commit", parents=[common], help="提交历史")
    csub = p_commit.add_subparsers(dest="commit_cmd", required=True)
    p_cl = csub.add_parser("list", parents=[common], help="列出提交")
    p_cl.add_argument("--ref", help="分支名或 sha，默认 default_branch")
    p_cl.add_argument("-n", "--limit", type=int, default=20)
    p_cl.add_argument("--since", help="ISO8601，例如 2026-10-01T00:00:00Z")
    p_cl.add_argument("--author", help="按作者过滤")
    p_cl.set_defaults(func=_cmd_commit_list)

    p_file = subparsers.add_parser("file", parents=[common], help="读取仓库文件")
    fsub = p_file.add_subparsers(dest="file_cmd", required=True)
    p_get = fsub.add_parser("get", parents=[common], help="输出文件内容到 stdout")
    p_get.add_argument("path")
    p_get.add_argument("--ref", help="分支/tag/sha，默认 default_branch")
    p_get.set_defaults(func=_cmd_file_get)

    p_tag = subparsers.add_parser("tag", parents=[common], help="tag 查询与创建")
    tsub = p_tag.add_subparsers(dest="tag_cmd", required=True)
    p_tl = tsub.add_parser("list", parents=[common], help="列出 tag")
    p_tl.add_argument("-n", "--limit", type=int, default=30)
    p_tl.set_defaults(func=_cmd_tag_list)
    p_tc = tsub.add_parser("create", parents=[common], help="创建 tag")
    p_tc.add_argument("name")
    p_tc.add_argument("--ref", required=True, help="分支或 sha")
    p_tc.add_argument("-m", "--message", help="附注 tag 的说明")
    p_tc.set_defaults(func=_cmd_tag_create)


def _default_branch(ctx, explicit: str | None) -> str:
    if explicit:
        return explicit
    project = ctx.client.pget("", project=ctx.project)
    return project.get("default_branch") or "main"


def _cmd_branch_list(ctx, args) -> int:
    branches = ctx.client.ppaginate(
        "/repository/branches", project=ctx.project, limit=args.limit, search=args.search
    )
    rows = [
        [
            b.get("name", ""),
            "yes" if b.get("protected") else "",
            "yes" if b.get("merged") else "",
            short((b.get("commit") or {}).get("title"), 50),
            short_date((b.get("commit") or {}).get("committed_date")),
        ]
        for b in branches
    ]
    ctx.emit(
        ["branch", "protected", "merged", "last commit", "date"],
        rows,
        branches,
        max_widths=[44, 9, 6, 50, 16],
    )
    return 0


def _cmd_branch_create(ctx, args) -> int:
    ref = _default_branch(ctx, args.ref)
    if ctx.dry_run:
        ctx.note(f"[dry-run] 将从 {ref} 创建分支 {args.name}")
        return 0
    branch = ctx.client.ppost(
        "/repository/branches", {"branch": args.name, "ref": ref}, project=ctx.project
    )
    print(f"已创建分支 {branch.get('name')}（来自 {ref}）")
    return 0


def _cmd_branch_delete(ctx, args) -> int:
    if not ctx.require_confirm(f"删除远端分支 {args.name}"):
        return 0
    ctx.client.pdelete(
        f"/repository/branches/{urllib.parse.quote(args.name, safe='')}",
        project=ctx.project,
    )
    print(f"已删除分支 {args.name}")
    return 0


def _cmd_commit_list(ctx, args) -> int:
    ref = _default_branch(ctx, args.ref)
    commits = ctx.client.ppaginate(
        "/repository/commits",
        project=ctx.project,
        limit=args.limit,
        ref_name=ref,
        since=args.since,
        author=args.author,
    )
    rows = [
        [
            (c.get("short_id") or "")[:8],
            short(c.get("title"), 58),
            c.get("author_name", ""),
            short_date(c.get("committed_date") or c.get("created_at")),
        ]
        for c in commits
    ]
    ctx.emit(
        ["sha", "title", "author", "date"],
        rows,
        commits,
        max_widths=[9, 58, 16, 16],
    )
    return 0


def _cmd_file_get(ctx, args) -> int:
    ref = _default_branch(ctx, args.ref)
    path = urllib.parse.quote(args.path, safe="")
    raw = ctx.client.request(
        "GET",
        f"/projects/{ctx.client.project_ref(ctx.project)}/repository/files/{path}/raw",
        params={"ref": ref},
        raw=True,
    )
    sys.stdout.write(raw.decode("utf-8", "replace"))
    if not raw.endswith(b"\n"):
        sys.stdout.write("\n")
    return 0


def _cmd_tag_list(ctx, args) -> int:
    tags = ctx.client.ppaginate(
        "/repository/tags", project=ctx.project, limit=args.limit
    )
    rows = [
        [
            t.get("name", ""),
            (t.get("commit") or {}).get("short_id", ""),
            short((t.get("commit") or {}).get("title"), 48),
            short_date((t.get("commit") or {}).get("committed_date")),
        ]
        for t in tags
    ]
    ctx.emit(["tag", "sha", "commit", "date"], rows, tags, max_widths=[24, 9, 48, 16])
    return 0


def _cmd_tag_create(ctx, args) -> int:
    data = {"tag_name": args.name, "ref": args.ref}
    if args.message:
        data["message"] = args.message
    if ctx.dry_run:
        ctx.note(f"[dry-run] 将创建 tag {args.name} 于 {args.ref}")
        return 0
    tag = ctx.client.ppost("/repository/tags", data, project=ctx.project)
    if ctx.json_mode:
        print(json.dumps(tag, ensure_ascii=False, indent=2))
    else:
        print(f"已创建 tag {args.name} -> {(tag.get('commit') or {}).get('short_id', '')}")
    return 0
