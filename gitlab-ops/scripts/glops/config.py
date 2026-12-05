"""多实例 GitLab 配置与仓库上下文推断。

解析优先级（高到低）：
  1. 命令行显式参数 --instance / --url / --token / --ca-bundle
  2. 环境变量 GLOPS_INSTANCE、<instance>.token_env 指定的变量
  3. 配置文件 ~/.config/gitlab-ops/config.toml
  4. 当前 git 仓库 remote（仅用于推断 host 与 project 路径）

安全约束：token 不进入异常消息、不进入 stderr 警告、不进入 --json 输出。
"""

from __future__ import annotations

import os
import re
import stat
import subprocess
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

CONFIG_DIR = Path(
    os.environ.get("GLOPS_CONFIG_HOME") or (Path.home() / ".config" / "gitlab-ops")
)
CONFIG_PATH = CONFIG_DIR / "config.toml"

DEFAULT_TOKEN_ENV = "GITLAB_TOKEN"


class ConfigError(Exception):
    """配置缺失或非法。消息中不得包含 token。"""


@dataclass(frozen=True)
class Remote:
    """git remote 解析结果。"""

    host: str
    path: str
    port: int | None = None

    @property
    def project(self) -> str:
        return self.path


def parse_remote(url: str) -> Remote | None:
    """解析 remote URL，支持 ssh://、scp-like、http(s):// 三种写法。"""
    url = (url or "").strip()
    if not url:
        return None

    if "://" in url:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https", "ssh", "git"):
            return None
        host, port, path = parsed.hostname, parsed.port, parsed.path
    else:
        # scp-like: [user@]host:group/project.git
        match = re.match(r"^(?:[^@/]+@)?([^:/]+):(.+)$", url)
        if not match:
            return None
        host, port, path = match.group(1), None, match.group(2)

    if not host or not path:
        return None

    cleaned = re.sub(r"\.git$", "", path.strip("/"))
    if not cleaned:
        return None
    return Remote(host=host, path=cleaned, port=port)


def git_output(args: list[str], cwd: str | Path | None = None) -> str | None:
    """执行 git 命令并返回 stdout；失败返回 None（不抛异常）。"""
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def detect_remote(cwd: str | Path | None = None, remote_name: str = "origin") -> Remote | None:
    raw = git_output(["config", "--get", f"remote.{remote_name}.url"], cwd=cwd)
    return parse_remote(raw) if raw else None


def detect_repo_root(cwd: str | Path | None = None) -> Path | None:
    top = git_output(["rev-parse", "--show-toplevel"], cwd=cwd)
    return Path(top) if top else None


def detect_branch(cwd: str | Path | None = None) -> str | None:
    return git_output(["rev-parse", "--abbrev-ref", "HEAD"], cwd=cwd)


@dataclass
class Instance:
    """单个 GitLab 实例的连接参数。"""

    name: str
    url: str
    token: str | None = None
    token_env: str | None = None
    ca_bundle: str | None = None
    insecure: bool = False
    git_ssh_port: int | None = None
    default_project: str | None = None

    @property
    def api(self) -> str:
        return self.url.rstrip("/") + "/api/v4"

    @property
    def host(self) -> str:
        return urlparse(self.url).hostname or self.url

    def resolve_token(self, explicit: str | None = None) -> str | None:
        """显式参数 > 环境变量 > 配置文件。"""
        if explicit:
            return explicit
        env_name = self.token_env or DEFAULT_TOKEN_ENV
        from_env = os.environ.get(env_name)
        if from_env:
            return from_env
        return self.token

    def token_source(self, explicit: str | None = None) -> str:
        if explicit:
            return "--token"
        env_name = self.token_env or DEFAULT_TOKEN_ENV
        if os.environ.get(env_name):
            return f"env:{env_name}"
        if self.token:
            return f"config:{CONFIG_PATH}"
        return "none"


@dataclass
class Config:
    default_instance: str | None = None
    instances: dict[str, Instance] = field(default_factory=dict)

    def get(self, name: str) -> Instance:
        if name not in self.instances:
            known = ", ".join(sorted(self.instances)) or "(空)"
            raise ConfigError(f"未找到实例 '{name}'。已配置实例: {known}")
        return self.instances[name]


def _warn(message: str) -> None:
    print(f"[gitlab-ops] {message}", file=sys.stderr)


def load_config(path: Path | None = None) -> Config:
    path = path or CONFIG_PATH
    if not path.exists():
        return Config()

    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"配置文件语法错误 {path}: {exc}") from exc

    instances: dict[str, Instance] = {}
    for name, data in (raw.get("instances") or {}).items():
        if not isinstance(data, dict) or not data.get("url"):
            raise ConfigError(f"实例 '{name}' 缺少 url 字段（{path}）")
        instances[name] = Instance(
            name=name,
            url=str(data["url"]),
            token=data.get("token"),
            token_env=data.get("token_env"),
            ca_bundle=data.get("ca_bundle"),
            insecure=bool(data.get("insecure", False)),
            git_ssh_port=data.get("git_ssh_port"),
            default_project=data.get("default_project"),
        )

    config = Config(
        default_instance=raw.get("default_instance"), instances=instances
    )

    if config.default_instance and config.default_instance not in instances:
        raise ConfigError(
            f"default_instance = '{config.default_instance}' 未在 [instances] 中定义"
        )

    _check_permissions(path, bool(instances))
    return config


def _check_permissions(path: Path, has_instances: bool) -> None:
    """配置内含 token 时要求 600，否则提示一次（不阻断使用）。"""
    if not has_instances:
        return
    try:
        mode = stat.S_IMODE(path.stat().st_mode)
    except OSError:
        return
    if mode & 0o077:
        _warn(
            f"配置文件权限过宽（{oct(mode)}），其中可能含 token："
            f"chmod 600 {path}"
        )


def _toml_value(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    text = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{text}"'


def save_config(config: Config, path: Path | None = None) -> Path:
    """写回配置并强制 600 权限。字典序输出，保证 diff 稳定。"""
    path = path or CONFIG_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    lines: list[str] = []
    if config.default_instance:
        lines.append(f"default_instance = {_toml_value(config.default_instance)}")
        lines.append("")

    for name in sorted(config.instances):
        inst = config.instances[name]
        lines.append(f"[instances.{name}]")
        lines.append(f"url = {_toml_value(inst.url)}")
        if inst.token:
            lines.append(f"token = {_toml_value(inst.token)}")
        if inst.token_env:
            lines.append(f"token_env = {_toml_value(inst.token_env)}")
        if inst.ca_bundle:
            lines.append(f"ca_bundle = {_toml_value(inst.ca_bundle)}")
        if inst.insecure:
            lines.append("insecure = true")
        if inst.git_ssh_port:
            lines.append(f"git_ssh_port = {inst.git_ssh_port}")
        if inst.default_project:
            lines.append(f"default_project = {_toml_value(inst.default_project)}")
        lines.append("")

    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    os.chmod(path, 0o600)
    return path


def resolve_instance(
    config: Config,
    *,
    name: str | None = None,
    url: str | None = None,
    token: str | None = None,
    ca_bundle: str | None = None,
    insecure: bool | None = None,
    cwd: str | Path | None = None,
) -> Instance:
    """选定实例。--url 优先于 --instance，remote 只用于兜底匹配。"""
    if url:
        if name and name in config.instances:
            base = config.instances[name]
        else:
            base = Instance(name=name or "adhoc", url=url)
        return Instance(
            name=base.name,
            url=url,
            token=token or base.token,
            token_env=base.token_env,
            ca_bundle=ca_bundle or base.ca_bundle,
            insecure=base.insecure if insecure is None else insecure,
            git_ssh_port=base.git_ssh_port,
            default_project=base.default_project,
        )

    chosen = name or os.environ.get("GLOPS_INSTANCE") or config.default_instance
    if chosen:
        inst = config.get(chosen)
    elif len(config.instances) == 1:
        inst = next(iter(config.instances.values()))
    elif not config.instances:
        remote = detect_remote(cwd=cwd)
        hint = f"（默认 remote 指向 {remote.host}）" if remote else ""
        raise ConfigError(
            "尚未配置任何 GitLab 实例" + hint + "。先运行: glops init"
        )
    else:
        remote = detect_remote(cwd=cwd)
        matched = None
        if remote:
            matched = next(
                (
                    i
                    for i in config.instances.values()
                    if i.host == remote.host
                ),
                None,
            )
        if matched is None:
            known = ", ".join(sorted(config.instances))
            raise ConfigError(
                f"存在多个实例（{known}），请用 --instance 指定或用 glops init 设置 default_instance"
            )
        inst = matched

    return Instance(
        name=inst.name,
        url=inst.url,
        token=inst.token,
        token_env=inst.token_env,
        ca_bundle=ca_bundle or inst.ca_bundle,
        insecure=inst.insecure if insecure is None else insecure,
        git_ssh_port=inst.git_ssh_port,
        default_project=inst.default_project,
    )


def resolve_project(
    explicit: str | None = None,
    instance: Instance | None = None,
    cwd: str | Path | None = None,
) -> str:
    """项目标识解析：显式参数 > 实例默认 > origin remote。"""
    if explicit:
        return explicit
    if instance and instance.default_project:
        return instance.default_project
    remote = detect_remote(cwd=cwd)
    if remote:
        return remote.project
    raise ConfigError(
        "无法确定项目：当前目录不是 git 仓库或没有 origin remote，请用 --project GROUP/NAME 指定"
    )
