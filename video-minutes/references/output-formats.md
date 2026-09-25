# 输出格式与输出内容

本文件是领域知识：四种输出格式的差异、各格式的落盘细节。**仅在用户指定/切换输出格式，
或需要确认文件保存位置与命名时加载。**

## Markdown (默认)

标准 Markdown 格式，兼容所有编辑器。`output.format = markdown`。

## Obsidian

带双链和标签，适合知识库（`output.format = obsidian`，配合 `integrations.obsidian_vault`）：

```markdown
---
date: {{date}}
type: {{video_type}}
tags: [video-minutes, {{type_tag}}]
source: {{video_path}}
duration: {{duration}}
---

# {{title}}

## 关联笔记
- [[相关笔记1]]
- [[相关笔记2]]

## 内容
{{content}}

## 行动项
- [ ] #task 任务1 @{{assignee}}
```

## Notion

自动创建数据库条目（`output.format = notion`，需 `integrations.notion_database_id`），包含：
- 标题、日期、类型、时长
- 内容块（Toggle 列表）
- 行动项（Checkbox）
- 嵌入视频链接

依赖 `notion-client`。

## 飞书文档

调用 Lark API 创建文档（`output.format = lark`，需 `integrations.lark_webhook`），支持：
- 富文本格式
- @提及用户
- 插入任务清单

## 输出内容选项

`content.*` 控制纪要正文包含哪些块（见 `references/config/config-schema.md` 的完整取值）：

| 选项 | 默认 | 含义 |
|------|------|------|
| `include_summary` | true | 一句话内容摘要 |
| `include_key_points` | true | 分点核心要点 |
| `include_timeline` | true | 带时间戳的详细时间线 |
| `include_action_items` | true | 行动项（TODO 列表） |
| `include_transcript` | true | 完整字幕 |
| `transcript_collapsed` | true | 字幕默认折叠 |
| `speaker_identification` | true | 发言人识别（如果可区分） |
| `max_summary_points` | 10 | 摘要要点最大数量 |

## 落盘路径与文件名

`video_processor._save_output()` 的行为（当前实现）：

- 输出目录取 `output.directory`（默认 `~/Documents/video-minutes`），不存在则自动创建。
- 文件名格式：`YYYY-MM-DD-<video_type>-<视频文件名>.md`。
- `--transcript-only` 走 `_save_transcript()`，输出 `<视频文件名>-transcript.txt`（纯文本，非 SRT）。

> 注意：配置里的 `output.filename_template`（默认 `{date}-{type}-{title}`）**尚未被
> `_save_output()` 读取**——当前文件名是硬编码的 `%Y-%m-%d-<type>-<stem>.md`。修改命名规则时以
> 代码为准。
