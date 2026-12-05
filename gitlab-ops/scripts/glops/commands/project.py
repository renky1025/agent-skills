"""项目子命令：查看项目元信息、搜索项目、列出 label。"""

from __future__ import annotations

import json

from ..formatting import short_date
from .base import short


def register(subparsers, common) -> None:
    parser = subparsers.add_parser("project", parents=[common], help="项目元信息")
    sub = parser.add_subparsers(dest="project_cmd", required=True)

    p_show = sub.add_parser("show", parents=[common], help="当前项目详情")
    p_show.set_defaults(func=_cmd_show)

    p_search = sub.add_parser("search", parents=[common], help="按关键字搜索项目")
    p_search.add_argument("keyword")
    p_search.add_argument("-n", "--limit", type=int, default=20)
    p_search.set_defaults(func=_cmd_search)

    p_labels = sub.add_parser("labels", parents=[common], help="列出项目 label")
    p_labels.add_argument("-s", "--search")
    p_labels.set_defaults(func=_cmd_labels)


def _cmd_show(ctx, args) -> int:
    project = ctx.client.pget("", project=ctx.project)
    if ctx.json_mode:
        print(json.dumps(project, ensure_ascii=False, indent=2))
        return 0
    print(f"project    : {project.get('path_with_namespace')}  (id {project.get('id')})")
    print(f"name       : {project.get('name')}")
    print(f"default    : {project.get('default_branch')}")
    print(f"visibility : {project.get('visibility')}")
    print(f"issues     : {'on' if project.get('issues_enabled') else 'off'}")
    print(f"last active: {short_date(project.get('last_activity_at'))}")
    print(f"ssh        : {project.get('ssh_url_to_repo')}")
    print(f"http       : {project.get('http_url_to_repo')}")
    print(f"web        : {project.get('web_url')}")
    return 0


def _cmd_search(ctx, args) -> int:
    projects = ctx.client.paginate(
        "/projects",
        {"search": args.keyword, "order_by": "last_activity_at", "sort": "desc"},
        limit=args.limit,
    )
    rows = [
        [
            str(p.get("id")),
            p.get("path_with_namespace", ""),
            short(p.get("description") or "", 40),
            short_date(p.get("last_activity_at")),
        ]
        for p in projects
    ]
    ctx.emit(
        ["id", "path", "description", "last active"],
        rows,
        projects,
        aligns=["right", "left", "left", "left"],
        max_widths=[7, 40, 40, 16],
    )
    return 0


def _cmd_labels(ctx, args) -> int:
    labels = ctx.client.ppaginate(
        "/labels", project=ctx.project, limit=100, search=args.search
    )
    rows = [[l.get("name", ""), l.get("color", ""), short(l.get("description") or "", 40)] for l in labels]
    ctx.emit(["label", "color", "description"], rows, labels, max_widths=[28, 9, 40])
    if not ctx.json_mode:
        ctx.note(f"\n共 {len(labels)} 个 label")
    return 0
