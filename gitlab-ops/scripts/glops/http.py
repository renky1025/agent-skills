"""GitLab REST v4 请求层：认证、TLS、分页、重试、错误映射。

重试策略（有意保守）：
- 仅对幂等方法（GET）重试，避免重复创建 issue / MR。
- 仅对 429 与 5xx、以及连接级异常重试，最多 `retries` 次，指数退避 1s/2s。
- 429 优先遵循 Retry-After，上限 5 秒，避免把限流拖成雪崩。
"""

from __future__ import annotations

import json
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

MAX_PER_PAGE = 100
RETRY_STATUS = frozenset({429, 500, 502, 503, 504})
REDACT_HEADERS = frozenset({"private-token", "authorization"})


class GitLabError(Exception):
    """API 调用失败。携带状态码与排查提示。"""

    def __init__(
        self,
        message: str,
        *,
        status: int | None = None,
        method: str | None = None,
        path: str | None = None,
        hint: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.method = method
        self.path = path
        self.hint = hint

    def render(self) -> str:
        head = ""
        if self.status and not self.message.startswith(str(self.status)):
            head = f"HTTP {self.status} "
        where = f"{self.method} /api/v4{self.path}" if self.method and self.path else ""
        text = f"{head}{self.message}"
        if where:
            text += f"\n  请求: {where}"
        if self.hint:
            text += f"\n  提示: {self.hint}"
        return text


class NetworkError(GitLabError):
    """连接层失败（DNS / TLS / 超时）。"""


def _warn_once(message: str) -> None:
    print(f"[gitlab-ops] {message}", file=sys.stderr)


def build_ssl_context(instance, *, warn: bool = True) -> ssl.SSLContext:
    """按实例配置构建 TLS 上下文。

    自托管 GitLab 常用内部 CA（如 Caddy internal CA），Python 默认上下文不读取
    macOS Keychain，因此必须显式配置 ca_bundle。
    """
    if instance.insecure:
        if warn:
            _warn_once(
                f"实例 '{instance.name}' 关闭了 TLS 校验（insecure=true），"
                "仅限内网临时排障使用"
            )
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx
    if instance.ca_bundle:
        try:
            return ssl.create_default_context(cafile=instance.ca_bundle)
        except (OSError, ssl.SSLError) as exc:
            raise NetworkError(
                f"无法加载 CA 证书 {instance.ca_bundle}: {exc}",
                hint="确认文件是 PEM 格式，或用 `glops doctor` 检查",
            ) from exc
    return ssl.create_default_context()


def _extract_message(payload: object, fallback: str) -> str:
    """GitLab 错误体既可能是 {"message": "x"}，也可能是字段级校验错误。"""
    if isinstance(payload, dict):
        for key in ("message", "error", "error_description"):
            value = payload.get(key)
            if isinstance(value, dict):
                parts = []
                for field, detail in value.items():
                    items = detail if isinstance(detail, list) else [detail]
                    parts.append(f"{field}: {', '.join(str(i) for i in items)}")
                return "; ".join(parts)
            if isinstance(value, list):
                return "; ".join(str(i) for i in value)
            if value:
                return str(value)
    if isinstance(payload, str) and payload.strip():
        return payload.strip()[:300]
    return fallback


def _hint_for(status: int) -> str:
    return {
        401: "token 缺失、过期或被吊销；检查 GITLAB_TOKEN 或 `glops doctor`",
        403: "token 权限不足；PAT 需要 api scope（只读场景可用 read_api）",
        404: "项目路径错误或 token 无权访问；确认 --project GROUP/NAME",
        405: "该资源不支持此操作（例如只读令牌写操作）",
        409: "资源冲突（重名或状态不允许）；先查询当前状态再操作",
        422: "参数校验失败，检查必填字段与取值",
        429: "触发限流，稍后重试或降低并发",
    }.get(status, "")


class Client:
    """轻量 GitLab 客户端。project 可为 'group/name' 或数字 id。"""

    def __init__(
        self,
        instance,
        project: str | None = None,
        *,
        token: str | None = None,
        timeout: int = 30,
        retries: int = 2,
        verbose: bool = False,
    ) -> None:
        self.instance = instance
        self.project = project
        self.timeout = timeout
        self.retries = max(0, retries)
        self.verbose = verbose
        self._token = instance.resolve_token(token)
        self._ssl = build_ssl_context(instance)

    # ---- 基础 ----------------------------------------------------------

    def _url(self, path: str, params: dict | None) -> str:
        url = self.instance.api + path
        if params:
            clean = {k: v for k, v in params.items() if v is not None}
            if clean:
                url += "?" + urllib.parse.urlencode(clean, doseq=True)
        return url

    def _open(self, method: str, url: str, body: bytes | None):
        headers = {"Accept": "application/json", "User-Agent": "gitlab-ops/1.0"}
        if self._token:
            headers["PRIVATE-TOKEN"] = self._token
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        return urllib.request.urlopen(request, timeout=self.timeout, context=self._ssl)

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        data: dict | None = None,
        raw: bool = False,
    ):
        method = method.upper()
        url = self._url(path, params)
        body = json.dumps(data).encode("utf-8") if data is not None else None
        idempotent = method in ("GET", "HEAD")
        attempt = 0

        while True:
            attempt += 1
            try:
                with self._open(method, url, body) as response:
                    payload = response.read()
                    if raw:
                        return payload
                    if not payload:
                        return None
                    return json.loads(payload.decode("utf-8"))
            except urllib.error.HTTPError as exc:
                detail = b""
                try:
                    detail = exc.read()
                except Exception:  # noqa: BLE001 - 读取错误体失败不应掩盖原始错误
                    detail = b""
                parsed = None
                if detail:
                    try:
                        parsed = json.loads(detail.decode("utf-8", "replace"))
                    except json.JSONDecodeError:
                        parsed = detail.decode("utf-8", "replace")[:300]

                retryable = idempotent and exc.code in RETRY_STATUS
                if retryable and attempt <= self.retries:
                    wait = self._retry_delay(exc, attempt)
                    if self.verbose:
                        _warn_once(f"HTTP {exc.code}，{wait:.1f}s 后重试（第 {attempt} 次）")
                    time.sleep(wait)
                    continue

                raise GitLabError(
                    _extract_message(parsed, f"请求失败（HTTP {exc.code}）"),
                    status=exc.code,
                    method=method,
                    path=path,
                    hint=_hint_for(exc.code),
                ) from None
            except (urllib.error.URLError, socket.timeout, ssl.SSLError) as exc:
                if idempotent and attempt <= self.retries:
                    time.sleep(self._retry_delay(None, attempt))
                    continue
                reason = getattr(exc, "reason", exc)
                raise NetworkError(
                    f"无法连接 {self.instance.url}: {reason}",
                    hint=(
                        "核对 /etc/hosts 或 DNS、确认实例可达；"
                        "自签/内部 CA 需在配置里设 ca_bundle"
                    ),
                ) from None

    @staticmethod
    def _retry_delay(exc: urllib.error.HTTPError | None, attempt: int) -> float:
        if exc is not None:
            header = exc.headers.get("Retry-After") if exc.headers else None
            if header:
                try:
                    return min(float(header), 5.0)
                except ValueError:
                    pass
        return min(2.0 ** (attempt - 1), 4.0)

    # ---- 项目域 --------------------------------------------------------

    def project_ref(self, project: str | None = None) -> str:
        target = project or self.project
        if not target:
            raise GitLabError(
                "未指定项目",
                hint="用 --project GROUP/NAME，或在仓库目录内使用（自动读 origin）",
            )
        if str(target).isdigit():
            return str(target)
        return urllib.parse.quote(str(target), safe="")

    def pget(self, suffix: str = "", project: str | None = None, **params):
        path = f"/projects/{self.project_ref(project)}{suffix}"
        return self.request("GET", path, params=params or None)

    def ppost(self, suffix: str, data: dict, project: str | None = None):
        return self.request("POST", f"/projects/{self.project_ref(project)}{suffix}", data=data)

    def pput(self, suffix: str, data: dict, project: str | None = None):
        return self.request("PUT", f"/projects/{self.project_ref(project)}{suffix}", data=data)

    def pdelete(self, suffix: str, project: str | None = None, **params):
        return self.request(
            "DELETE", f"/projects/{self.project_ref(project)}{suffix}", params=params or None
        )

    # ---- 分页 ----------------------------------------------------------

    def paginate(
        self,
        path: str,
        params: dict | None = None,
        *,
        limit: int | None = None,
    ) -> list:
        """按 X-Next-Page 翻页，最多取 limit 条。"""
        results: list = []
        page = 1
        base = dict(params or {})
        while True:
            query = {**base, "per_page": MAX_PER_PAGE, "page": page}
            url = self._url(path, query)
            try:
                with self._open("GET", url, None) as response:
                    chunk = json.loads(response.read().decode("utf-8") or "[]")
                    next_page = response.headers.get("X-Next-Page", "")
            except urllib.error.HTTPError as exc:
                detail = b""
                try:
                    detail = exc.read()
                except Exception:  # noqa: BLE001
                    detail = b""
                parsed = None
                if detail:
                    try:
                        parsed = json.loads(detail.decode("utf-8", "replace"))
                    except json.JSONDecodeError:
                        parsed = None
                raise GitLabError(
                    _extract_message(parsed, f"请求失败（HTTP {exc.code}）"),
                    status=exc.code,
                    method="GET",
                    path=path,
                    hint=_hint_for(exc.code),
                ) from None
            except (urllib.error.URLError, socket.timeout, ssl.SSLError) as exc:
                reason = getattr(exc, "reason", exc)
                raise NetworkError(f"无法连接 {self.instance.url}: {reason}") from None

            if isinstance(chunk, list):
                results.extend(chunk)
            else:
                return [chunk]

            if limit is not None and len(results) >= limit:
                return results[:limit]
            if not next_page or len(chunk) < MAX_PER_PAGE:
                return results
            page = int(next_page)

    def ppaginate(self, suffix: str = "", project: str | None = None, *, limit=None, **params):
        return self.paginate(
            f"/projects/{self.project_ref(project)}{suffix}", params, limit=limit
        )
