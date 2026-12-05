"""诊断子命令：init（写入配置）与 doctor（连通性/权限自检）。

doctor 的价值在于把"环境问题"和"权限问题"分开：
  TLS 失败 -> 证书问题（内部 CA）
  401      -> token 无效
  403/404  -> token 有效但对该项目无权限
这三类的修复动作完全不同，混在一起会误导使用者。
"""

from __future__ import annotations

import getpass
import json
import os
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

from ..config import (
    CONFIG_PATH,
    Config,
    ConfigError,
    Instance,
    detect_remote,
    load_config,
    save_config,
)
from ..http import Client, GitLabError, NetworkError, build_ssl_context


def register(subparsers, common) -> None:
    # init 刻意不继承全局选项：它的 --url/--token 是"要写入什么"，
    # 而全局同名选项是"本次调用用哪个"，语义冲突。
    p_init = subparsers.add_parser("init", help="写入 / 更新实例配置")
    p_init.add_argument("--name", default="default", help="要写入的实例名，默认 default")
    p_init.add_argument("--url", help="例如 https://gitlab.eitdev.internal")
    p_init.add_argument("--token", help="PAT；缺省时交互输入（不回显）")
    p_init.add_argument("--token-env", help="改为从环境变量读取 token")
    p_init.add_argument("--ca-bundle", help="内部 CA 的 PEM 路径")
    p_init.add_argument("--insecure", action="store_true", help="关闭 TLS 校验（不推荐）")
    p_init.add_argument("--git-ssh-port", type=int, help="git over SSH 端口，如 2222")
    p_init.add_argument("--set-default", action="store_true", help="设为 default_instance")
    p_init.set_defaults(func=_cmd_init)

    p_doc = subparsers.add_parser("doctor", parents=[common], help="检查配置、TLS、token 与项目可达性")
    p_doc.add_argument("--skip-network", action="store_true")
    p_doc.set_defaults(func=_cmd_doctor)

    p_who = subparsers.add_parser("whoami", parents=[common], help="当前 token 对应的用户")
    p_who.set_defaults(func=_cmd_whoami)


def _cmd_init(ctx, args) -> int:
    config = load_config()
    name = args.name
    existing = config.instances.get(name)

    url = args.url or (existing.url if existing else None)
    if not url:
        if not sys.stdin.isatty():
            raise SystemExit(
                "缺少 --url。用法示例:\n"
                "  glops init --instance eitdev --url https://gitlab.eitdev.internal "
                "--ca-bundle ~/.config/gitlab-ops/caddy-root.crt --git-ssh-port 2222 --set-default"
            )
        url = input("GitLab URL（如 https://gitlab.example.com）: ").strip()
    if not url.startswith(("http://", "https://")):
        raise SystemExit(f"URL 必须以 http(s):// 开头: {url}")

    token = args.token
    token_env = args.token_env
    if not token and not token_env:
        if existing and existing.token:
            token = existing.token
        elif sys.stdin.isatty():
            entered = getpass.getpass("Paste PAT（输入不回显，可留空改用环境变量）: ").strip()
            token = entered or None
            if not token:
                token_env = "GITLAB_TOKEN"
        else:
            token_env = "GITLAB_TOKEN"

    ca_bundle = args.ca_bundle or (existing.ca_bundle if existing else None)
    instance = Instance(
        name=name,
        url=url.rstrip("/"),
        token=token,
        token_env=token_env,
        ca_bundle=str(Path(ca_bundle).expanduser()) if ca_bundle else None,
        insecure=args.insecure,
        git_ssh_port=args.git_ssh_port or (existing.git_ssh_port if existing else None),
        default_project=existing.default_project if existing else None,
    )

    config.instances[name] = instance
    if args.set_default or not config.default_instance:
        config.default_instance = name

    probe = _probe(instance)
    path = save_config(config)
    print(f"配置已写入 {path}（权限 600）")
    print(f"实例: {name}  url: {instance.url}  token 来源: {instance.token_source()}")
    if instance.ca_bundle:
        print(f"CA bundle: {instance.ca_bundle}")
    if instance.git_ssh_port:
        print(f"git SSH 端口: {instance.git_ssh_port}")
    if config.default_instance == name:
        print("已设为默认实例")

    if not probe["ok"]:
        print(f"\n连通性检查未通过: {probe['detail']}")
        if probe["kind"] == "tls":
            print(
                "  内部 CA 需要显式指定。macOS 上可导出 Caddy 根证书:\n"
                "    security find-certificate -a -p -c \"Caddy Local Authority\" "
                "/Library/Keychains/System.keychain > ~/.config/gitlab-ops/root.crt\n"
                "  然后: glops init --ca-bundle ~/.config/gitlab-ops/root.crt"
            )
        return 1
    print(f"\n连通性 OK（GitLab {probe.get('version', 'unknown')}）")
    return 0


def _probe(instance: Instance) -> dict:
    """最小连通性探测：区分 TLS 失败与认证失败。"""
    try:
        context = build_ssl_context(instance, warn=False)
        request = urllib.request.Request(
            instance.api + "/version", headers={"Accept": "application/json"}
        )
        token = instance.resolve_token()
        if token:
            request.add_header("PRIVATE-TOKEN", token)
        with urllib.request.urlopen(request, timeout=10, context=context) as response:
            payload = json.loads(response.read().decode("utf-8") or "{}")
            return {"ok": True, "version": payload.get("version", "unknown")}
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            return {"ok": False, "kind": "auth", "detail": "token 无效或已过期（HTTP 401）"}
        return {"ok": False, "kind": "http", "detail": f"HTTP {exc.code}"}
    except ssl.SSLError as exc:
        return {"ok": False, "kind": "tls", "detail": f"TLS 校验失败: {exc.reason}"}
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", exc)
        kind = "tls" if "CERTIFICATE" in str(reason).upper() else "network"
        return {"ok": False, "kind": kind, "detail": str(reason)}
    except OSError as exc:
        return {"ok": False, "kind": "network", "detail": str(exc)}


def _line(status: str, name: str, detail: str) -> tuple[str, str, str]:
    return (status, name, detail)


def _cmd_doctor(ctx, args) -> int:
    rows: list[tuple[str, str, str]] = []
    ok = True

    config_state = str(CONFIG_PATH) if CONFIG_PATH.exists() else "未创建（本次使用命令行参数）"
    rows.append(_line("OK", "config", config_state))
    instance = ctx.instance
    rows.append(_line("OK", "instance", f"{instance.name} -> {instance.url}"))
    rows.append(_line("OK", "token", instance.token_source(ctx.token_explicit)))
    if instance.token_source(ctx.token_explicit) == "none":
        rows.append(_line("FAIL", "token", "未配置 token，无法调用写接口"))
        ok = False
    if instance.ca_bundle:
        exists = Path(instance.ca_bundle).exists()
        rows.append(_line("OK" if exists else "FAIL", "ca_bundle",
                          instance.ca_bundle + ("" if exists else " (文件不存在)")))
        ok = ok and exists
    if instance.insecure:
        rows.append(_line("WARN", "tls", "insecure=true，已关闭证书校验"))

    if args.skip_network:
        _print_rows(rows, ctx.json_mode)
        return 0 if ok else 1

    probe = _probe(instance)
    if probe["ok"]:
        rows.append(_line("OK", "connect", f"GitLab {probe.get('version')}"))
    else:
        rows.append(_line("FAIL", "connect", probe["detail"]))
        ok = False
        _print_rows(rows, ctx.json_mode)
        return 1

    client = ctx.client
    try:
        me = client.request("GET", "/user")
        rows.append(_line("OK", "identity", f"{me.get('username')} (id {me.get('id')})"))
    except GitLabError as exc:
        rows.append(_line("FAIL", "identity", exc.message))
        ok = False

    try:
        project = client.pget("", project=ctx.project)
        rows.append(_line("OK", "project", f"{project.get('path_with_namespace')} "
                                           f"(default: {project.get('default_branch')})"))
    except GitLabError as exc:
        rows.append(_line("FAIL", "project", f"{exc.message}（--project {ctx.project}）"))
        ok = False

    remote = detect_remote(cwd=ctx.cwd)
    if remote:
        rows.append(_line("OK", "git remote", f"{remote.host} -> {remote.path}"))
        if instance.git_ssh_port:
            ssh_url = f"ssh://git@{remote.host}:{instance.git_ssh_port}/{remote.path}.git"
            proc = subprocess.run(
                ["git", "ls-remote", ssh_url, "HEAD"],
                capture_output=True, text=True, check=False, timeout=20,
            )
            if proc.returncode == 0:
                rows.append(_line("OK", "git ssh", ssh_url))
            else:
                rows.append(_line("WARN", "git ssh", proc.stderr.strip()[:120]))
    else:
        rows.append(_line("WARN", "git remote", "当前目录无 origin，--project 无法自动推断"))

    _print_rows(rows, ctx.json_mode)
    return 0 if ok else 1


def _print_rows(rows: list[tuple[str, str, str]], json_mode: bool) -> None:
    if json_mode:
        print(json.dumps(
            [{"status": s, "check": n, "detail": d} for s, n, d in rows],
            ensure_ascii=False, indent=2,
        ))
        return
    from ..formatting import render_table

    print(render_table(["status", "check", "detail"], [list(r) for r in rows],
                       max_widths=[6, 12, 90]))


def _cmd_whoami(ctx, args) -> int:
    me = ctx.client.request("GET", "/user")
    if ctx.json_mode:
        print(json.dumps(me, ensure_ascii=False, indent=2))
    else:
        print(f"{me.get('username')} (id {me.get('id')}) - {me.get('name')}")
        print(f"email: {me.get('email') or '(未公开)'}")
    return 0
