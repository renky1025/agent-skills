"""输出渲染：表格（等宽、中文对齐）与 JSON。

表格面向人读，JSON 面向 AI 与脚本解析；两者必须携带同一批字段，
避免"人看到的"与"模型读到的"信息量不一致。
"""

from __future__ import annotations

import json
import unicodedata

ELLIPSIS = ".."


def display_width(text: str) -> int:
    """按终端显示宽度计算，全角/宽字符按 2 计。"""
    width = 0
    for char in text:
        width += 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
    return width


def truncate(text: str, limit: int) -> str:
    if limit <= 0:
        return ""
    if display_width(text) <= limit:
        return text
    out = ""
    width = 0
    for char in text:
        char_width = 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
        if width + char_width > limit - len(ELLIPSIS):
            break
        out += char
        width += char_width
    return out + ELLIPSIS


def _pad(text: str, width: int, align: str) -> str:
    gap = width - display_width(text)
    if gap <= 0:
        return text
    if align == "right":
        return " " * gap + text
    return text + " " * gap


def render_table(
    headers: list[str],
    rows: list[list[str]],
    *,
    aligns: list[str] | None = None,
    max_widths: list[int] | None = None,
) -> str:
    if not rows:
        return "(无结果)"

    cols = len(headers)
    aligns = aligns or ["left"] * cols
    cells = [[truncate(str(c) if c is not None else "", (max_widths or [0] * cols)[i] or 10**6)
              for i, c in enumerate(row[:cols])] for row in rows]

    widths = []
    for i in range(cols):
        widths.append(max([display_width(headers[i])] + [display_width(r[i]) for r in cells]))

    lines = [
        "  ".join(_pad(headers[i], widths[i], aligns[i]) for i in range(cols)).rstrip(),
        "  ".join("-" * widths[i] for i in range(cols)),
    ]
    for row in cells:
        lines.append(
            "  ".join(_pad(row[i], widths[i], aligns[i]) for i in range(cols)).rstrip()
        )
    return "\n".join(lines)


def to_json(payload: object, *, pretty: bool = True) -> str:
    return json.dumps(
        payload, ensure_ascii=False, indent=2 if pretty else None, sort_keys=False
    )


def bullet_list(items: list[str], *, marker: str = "-") -> str:
    return "\n".join(f"{marker} {item}" for item in items)


def short_date(value: str | None) -> str:
    """GitLab 返回 ISO8601；表格里只保留 YYYY-MM-DD HH:MM。"""
    if not value:
        return ""
    text = value.replace("T", " ")
    return text[:16]
