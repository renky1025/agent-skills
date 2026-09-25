# 背景：版本历史、路线图与备选方案

本文件是背景知识，不影响主流程。**仅在用户询问能力边界、版本差异，或要评估"是否值得走完整
ASR 流水线"时加载。**

## 能力概览

- AI 自动分类：自动识别视频类型（会议/课程/访谈等），应用对应模板
- 智能总结：提取核心要点、行动项、关键决策
- 任务分发：通过 @tags 将待办分发给其他 skill（见 `references/task-dispatch.md`）
- 多源支持：本地文件、Zoom/腾讯会议录制、在线视频链接
- 多语言：自动检测语言，支持中英日等 99+ 语言
- 多种输出：Markdown/Obsidian/Notion/飞书文档（见 `references/output-formats.md`）

## 版本历史

### v2.0.0 (2026-03-25) - 当前
- 新增 insanely-fast-whisper 支持 - 基于 faster-whisper，速度提升 2-4 倍
- 性能优化 - 支持 int8 量化、VAD 过滤、词级时间戳
- 内存优化 - 显存占用降低 50%
- 新配置项 - `compute_type` 支持多种精度模式

### v1.2.0 (2026-03-21)
- 新增视频类型自动分类系统 (7 种类型)
- 新增任务分发集成 (@tags)
- 新增 Obsidian/Notion/飞书多格式输出
- 新增首次设置向导
- 新增自动扫描队列系统
- 新增发言人识别

### v1.1.0 (2026-03-15)
- 重构配置系统 (YAML 格式)
- 支持多语言自动检测
- 优化 Whisper 模型选择逻辑

### v1.0.0 (2026-03-01)
- 初始版本
- 基础视频转文字
- Markdown 纪要生成
- 命令行接口

> 版本口径提示：`scripts/generate_minutes.py --version` 打印 `1.2.0`，而
> `config_manager.DEFAULT_CONFIG.version` 与 `config-schema.md` 示例写作 `1.1.0`/`1.2.0`。
> 本文件按 README 与 SKILL 文档口径记为 v2.0.0。以代码内字符串为准判断脚本版本。

## 已知缺陷与限制

**模板引擎只做标量替换**（`scripts/video_processor.py: _apply_template`）。
它用 `str.replace` 逐个替换 `{{key}}` 形式的标量占位符，**不解析** `references/templates/`
中的 `{{#each ...}}` 循环块。因此循环段落在生成的纪要里会以未展开的 mustache 语法原样
保留，需要调用方自行展开或改用真正的模板引擎。

- 影响范围：仅 `tutorial` / `meeting` 等含列表型章节的模板会受影响；纯标量模板正常。
- 移除条件：当 `_apply_template` 换成 Jinja2 或等价渲染器时，本节与相关的
  `{{#each}}` 说明一并删除。
- 历史记录：该函数在 2026-09-25 之前还存在一处 `SyntaxError`（`placeholder` 被误写成
  f-string，导致 `video_processor.py` 在 Python 3.12+ 无法导入）。已修复为普通字符串，
  并在代码内以注释说明 f-string 前缀为何会破坏 `str.format` 的转义语义。

## Roadmap

- 实时转录 (直播场景)
- 多模态分析 (PPT 内容提取)
- 视频摘要生成 (短视频)
- 团队协作功能 (共享队列)
- 移动端支持 (iOS Shortcuts)

## 备选方案：多模态视频理解

对于 2 小时以内的短视频，多模态模型可直接理解视频内容并生成纪要，**无需**完整的
ASR -> 转录 -> LLM 流水线，适合快速预览和简单总结场景。长视频（>2 小时）或需要精确字幕的
场景仍推荐使用本技能的完整处理流程。
