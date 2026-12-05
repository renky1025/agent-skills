"""命令层共享上下文：懒加载客户端、输出分发、危险操作确认。

懒加载是刻意的：`lint` 系列命令必须在无配置、无网络（git hook / CI 前置校验）
的环境下可用，不能因为解析不到实例就整体失败。

风险分级（AI 必须遵守，写进 SKILL.md）：
  - 低风险、可逆：create / comment / update / approve -> 直接执行
  - 高风险：merge MR、delete branch、任何 DELETE -> 必须 --yes
非交互环境下缺少 --yes 一律硬失败，不静默降级为"假设同意"。
"""

from __future__ import annotations

import sys
from pathlib import Path

from ..config import load_config, resolve_instance, resolve_project
from ..formatting import render_table, to_json


class Context:
    def __init__(self, args) -> None:
        self.args = args
        self.cwd = Path.cwd()
        self.json_mode = bool(getattr(args, "json", False))
        self.yes = bool(getattr(args, "yes", False))
        self.dry_run = bool(getattr(args, "dry_run", False))
        self.verbose = bool(getattr(args, "verbose", False))
        self.token_explicit = getattr(args, "token", None)
        self._instance = None
        self._client = None
        self._project: str | None = None

    # ---- 惰性资源 ------------------------------------------------------

    @property
    def instance(self):
        if self._instance is None:
            self._instance = resolve_instance(
                load_config(),
                name=getattr(self.args, "instance", None),
                url=getattr(self.args, "url", None),
                token=getattr(self.args, "token", None),
                ca_bundle=getattr(self.args, "ca_bundle", None),
                insecure=getattr(self.args, "insecure", None),
                cwd=self.cwd,
            )
        return self._instance

    @property
    def project(self) -> str:
        if self._project is None:
            explicit = getattr(self.args, "project", None)
            self._project = resolve_project(explicit, self.instance, self.cwd)
        return self._project

    @property
    def client(self):
        if self._client is None:
            from ..http import Client

            # 只传已解析的 project：whoami / doctor 等命令不依赖项目上下文，
            # 不应因为不在 git 仓库内就失败。
            self._client = Client(
                self.instance,
                self._project,
                token=getattr(self.args, "token", None),
                verbose=self.verbose,
            )
        return self._client

    # ---- 输出 ----------------------------------------------------------

    def emit(self, headers, rows, payload, *, aligns=None, max_widths=None) -> None:
        if self.json_mode:
            print(to_json(payload))
        else:
            print(render_table(headers, rows, aligns=aligns, max_widths=max_widths))

    def note(self, message: str) -> None:
        """人类可读旁注；json 模式走 stderr，避免污染机器可读输出。"""
        if self.json_mode:
            print(f"[gitlab-ops] {message}", file=sys.stderr)
        else:
            print(message)

    # ---- 危险操作闸门 --------------------------------------------------

    def require_confirm(self, action: str) -> bool:
        if self.dry_run:
            self.note(f"[dry-run] 将执行: {action}")
            return False
        if self.yes:
            return True
        if sys.stdin.isatty():
            answer = input(f"确认 {action}? 输入 yes 继续: ").strip().lower()
            if answer == "yes":
                return True
            self.note("已取消")
            return False
        raise SystemExit(
            f"拒绝执行高风险操作: {action}\n"
            "  AI / 非交互环境必须显式加 --yes 确认，或先加 --dry-run 预览"
        )


def labels_to_str(labels) -> str:
    if not labels:
        return ""
    return ",".join(labels) if isinstance(labels, list) else str(labels)


def user_name(user: dict | None) -> str:
    if not user:
        return ""
    return user.get("username") or user.get("name") or ""


def short(text: str | None, limit: int = 70) -> str:
    if not text:
        return ""
    flat = " ".join(str(text).split())
    return flat if len(flat) <= limit else flat[: limit - 2] + ".."


def read_body(value: str | None, file_path: str | None) -> str | None:
    """正文可来自参数、文件（@path 或 --body-file）或 stdin（-）。"""
    if file_path:
        if file_path == "-":
            return sys.stdin.read()
        return Path(file_path).expanduser().read_text(encoding="utf-8")
    if value and value.startswith("@") and len(value) > 1:
        return Path(value[1:]).expanduser().read_text(encoding="utf-8")
    if value == "-":
        return sys.stdin.read()
    return value


def resolve_user_id(client, username: str) -> int:
    if not username:
        raise SystemExit("需要 username 或数字 id")
    if str(username).isdigit():
        return int(username)
    users = client.request("GET", "/users", params={"username": username}) or []
    exact = [u for u in users if u.get("username") == username]
    if not exact:
        raise SystemExit(f"未找到用户 '{username}'")
    if len(exact) > 1:
        raise SystemExit(f"用户 '{username}' 匹配到多个结果，请改用数字 id")
    return exact[0]["id"]


def resolve_milestone_id(client, project: str, milestone: str) -> int:
    if str(milestone).isdigit():
        return int(milestone)
    items = client.ppaginate("/milestones", project=project, state="active", limit=100) or []
    exact = [m for m in items if m.get("title") == milestone]
    if not exact:
        titles = ", ".join(m.get("title", "") for m in items[:10])
        raise SystemExit(f"未找到 milestone '{milestone}'。可用: {titles or '(无)'}")
    return exact[0]["id"]
