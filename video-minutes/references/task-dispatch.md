# 任务分发系统 (@tags) 与数据源集成

本文件是领域知识：@tag 语义、分发目标映射、确认流程，以及各数据源的接入现状。
**仅当需要把行动项派发给兄弟 skill，或要判断某来源是否被支持时加载。**

> **分发是可选能力**：`@article` / `@reminder` / `@meeting` / `@Codex` 等对应的
> `content-publisher` / `cron` / `gcal` / `calendar` / `image-gen` / `agent-swarm` / `transcribe`
> 兄弟技能在多数环境未安装。目标技能不可用时，只把行动项整理为**本地 TODO 清单（Markdown）**，
> 不强制分发；仅当对应技能确实可用时才尝试派发。

## 提取标签规则

AI 从视频中提取行动项时，自动识别并添加 @tags：

| Tag | 触发条件 | 分发给 |
|-----|----------|--------|
| `@user` | 指派给具体人员 | 用户通知 |
| `@assistant` | 需要 AI 执行 | 内置工具 |
| `@dev` | 代码相关任务 | 开发助手 |
| `@design` | 设计/前端任务 | 设计助手 |
| `@article` | 需要写文章 | content-publisher |
| `@reminder` | 需要提醒 | cron/gcal |
| `@research` | 需要调研 | web_search |
| `@design` | 需要设计稿 | image-gen |
| `@meeting` | 需要安排会议 | calendar |
| `@review` | 需要审核 | 通知相关人员 |

`scripts/dispatcher.py` 的 `TAG_MAPPING` 是上述映射的机器可读版本，另含
`@Codex` -> agent-swarm（代码）、`@Claude` -> agent-swarm（前端/设计）。未识别的 tag 会返回
`{"success": false, "message": "未知标签: ..."}`；`dispatch.confirm_before_dispatch` 为 true 时
先征求用户确认，`auto_dispatch_tags`（默认 `["@reminder"]`）内的标签可跳过确认自动分发。

## 确认机制流程

```text
视频处理完成
    |
提取行动项 + 自动标记 @tags
    |
向用户展示提取结果
    |
用户确认/修改/取消
    |
分发到对应 skill 执行
    |
更新任务追踪状态
```

## 示例交互

**AI**: 已从会议视频中提取以下行动项：

```markdown
### @dev
- [ ] 实现用户认证模块的 JWT 刷新机制 (deadline: 周五)
- [ ] 优化数据库查询性能，目标 QPS > 1000

### @article
- [ ] 撰写"微服务架构实践"技术博客 (deadline: 下周四)

### @reminder
- [ ] cron: 0 10 * * 1 周报提醒
- [ ] 2026-04-01 跟进 Q2 OKR 进度

### @meeting
- [ ] 安排下周与产品团队的评审会
```

**用户**: 第1项改成 @张三，第2项优先级降低

**AI**: 已更新，确认分发吗？

**用户**: 确认

**AI**: 正在分发任务...
- `@Codex` 任务已发送至 agent-swarm
- `@article` 草稿已创建在 ~/Drafts/
- `@reminder` 已添加到 cron
- `@meeting` 会议邀请已发送到日历

## 数据源集成现状

### 已支持

| 来源 | 接入方式 | 自动扫描 |
|------|----------|----------|
| 本地视频文件 (.mp4/.mov/.mkv/.avi) | 直接路径 | 否 |
| Zoom 录制 | `~/Documents/Zoom` | 是 |

批量模式（`--batch` 或传入目录）会递归匹配 `**/*.mp4|mov|mkv|avi`。

### 计划中

| 来源 | 接入方式 | 状态 |
|------|----------|------|
| 腾讯会议 | `~/Documents/腾讯会议` | 计划中 |
| 钉钉会议 | `~/Documents/DingTalk` | 计划中 |
| YouTube | yt-dlp + URL | 计划中 |
| Bilibili | yt-dlp + URL | 计划中 |
| 阿里云盘 | 分享链接解析 | 计划中 |
| 百度网盘 | 分享链接解析 | 计划中 |
| Google Drive | API 集成 | 计划中 |

`scripts/config_manager.py:detect_recording_paths()` 会自动探测 Zoom / 腾讯会议 / DingTalk
三个录制目录是否存在；只有存在的目录才会写入 `scanning.paths`。yt-dlp 已在
`requirements.txt` 中声明，但线上视频 URL 的下载接线尚未实现。
