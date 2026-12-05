"""argparse 装配与顶层错误处理。

全局选项在主 parser 与各级子 parser 上同时注册（default=SUPPRESS），
因此 `glops --json issue list` 与 `glops issue list --json` 等价。
"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .commands import (
    base,
    conventions_cmd,
    diagnostics,
    issues,
    mrs,
    project,
    repo,
)
from .config import ConfigError
from .http import GitLabError


def add_global_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--instance", default=argparse.SUPPRESS,
                        help="配置中的实例名（默认取 default_instance）")
    parser.add_argument("--url", default=argparse.SUPPRESS,
                        help="临时覆盖实例 URL")
    parser.add_argument("--token", default=argparse.SUPPRESS,
                        help="临时覆盖 token（优先于配置；勿写入脚本）")
    parser.add_argument("--ca-bundle", default=argparse.SUPPRESS,
                        help="内部 CA 的 PEM 路径")
    parser.add_argument("--insecure", action="store_true", default=argparse.SUPPRESS,
                        help="关闭 TLS 校验（不推荐，仅排障）")
    parser.add_argument("--project", default=argparse.SUPPRESS,
                        help="项目标识 GROUP/NAME 或数字 id（默认取 origin remote）")
    parser.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                        help="输出 JSON（AI 与脚本用）")
    parser.add_argument("--yes", action="store_true", default=argparse.SUPPRESS,
                        help="确认高风险操作")
    parser.add_argument("--dry-run", action="store_true", default=argparse.SUPPRESS,
                        help="只打印将执行的动作，不落库")
    parser.add_argument("-v", "--verbose", action="store_true", default=argparse.SUPPRESS)


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    add_global_options(common)

    parser = argparse.ArgumentParser(
        prog="glops",
        parents=[common],
        description="GitLab 操作工具集：issue / merge request / 仓库 / 规范校验。",
        epilog=(
            "示例:\n"
            "  glops doctor\n"
            "  glops issue list --state opened -l bug\n"
            "  glops issue create --title 'fix: ...' -d @body.md -l bug\n"
            "  glops mr create --title 'feat(qa): ...' --close-issue 12\n"
            "  glops lint commit -m 'feat(qa): 新增 3.578 用例'\n"
            "  glops lint branch-name --title '修正 restart 竞态' --issue 12\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"glops {__version__}")

    sub = parser.add_subparsers(dest="command", required=True, metavar="<command>")
    for module in (
        diagnostics,
        project,
        issues,
        mrs,
        repo,
        conventions_cmd,
    ):
        module.register(sub, common)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    ctx = base.Context(args)

    handler = getattr(args, "func", None)
    if handler is None:  # 只给到分组（如 `glops issue`）时打印该组帮助
        parser.parse_args([*(argv or sys.argv[1:]), "--help"])
        return 1

    try:
        return handler(ctx, args) or 0
    except GitLabError as exc:
        print(exc.render(), file=sys.stderr)
        return 2
    except ConfigError as exc:
        print(f"配置错误: {exc}", file=sys.stderr)
        print("  提示: 先运行 `glops init --url <URL>` 完成初始化，或 `glops doctor` 检查", file=sys.stderr)
        return 3
    except KeyboardInterrupt:
        print("已中断", file=sys.stderr)
        return 130
    except BrokenPipeError:
        return 0
