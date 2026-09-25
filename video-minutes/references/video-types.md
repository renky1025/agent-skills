# 视频类型分类系统 (Video Type Classification)

本文件是领域知识：为什么这样分类、每类输出什么、自动分类如何打分。**仅在需要理解或调整
分类结果时加载**；日常流程直接看 `SKILL.md` 的路由表即可。

## 自动分类逻辑

```text
视频文件
    |
音频指纹分析 + 内容采样
    |
分类模型 (Gemini/本地模型)
    |
类型判断 + 置信度评分
    |
选择对应模板生成纪要
```

> 实现说明：`scripts/classifier.py` 当前的自动分类是**启发式**的——它综合文件名关键词、
> 目录名提示和视频时长打分，`_get_video_metadata()` 目前返回的是占位元数据 (1800s / 1920x1080)，
> 未真正调用 ffprobe。置信度低于 `classification.confidence_threshold`（默认 `0.7`）或分类为
> 空时，流程回退到 `note` 类型，并以 `--type` 手动指定为准。

## 分类维度

| 维度 | 检测指标 | 影响 |
|------|----------|------|
| **说话人数量** | 单/双/多人 | note/podcast vs meeting/interview |
| **对话模式** | 独白/问答/讨论 | lecture vs interview vs meeting |
| **内容特征** | 任务/知识点/观点 | 提取 TODO vs 知识图谱 vs 金句 |
| **视觉线索** | PPT/白板/屏幕分享 | presentation vs tutorial |
| **时长** | <15min/15-60min/>60min | 详略程度 |

## 七种类型：特征、输出重点、模板

模板文件位于 `references/templates/`，`video_processor._apply_template()` 按
`references/templates/<video_type>.md` 取用，缺省回退 `note.md`。

### 1. Meeting (会议录像)
**特征**: 多人参与、任务分配、决策讨论
**输出重点**:
- 参会人员列表
- 核心决议清单
- 行动项追踪表（含负责人、截止日期）
- 待跟进事项

模板: `references/templates/meeting.md`

### 2. Lecture (课程/讲座)
**特征**: 单/双主讲人、结构化内容、知识点密集
**输出重点**:
- 课程大纲/目录
- 核心概念图谱
- 重点摘录（带时间戳）
- 延伸阅读建议

模板: `references/templates/lecture.md`

### 3. Interview (访谈/采访)
**特征**: 问答形式、双方观点、深入探讨
**输出重点**:
- Q&A 结构化整理
- 双方核心观点对比
- 金句摘录
- 话题索引

模板: `references/templates/interview.md`

### 4. Presentation (演讲/汇报)
**特征**: PPT 辅助、数据展示、观点阐述
**输出重点**:
- 核心论点（金字塔结构）
- 关键数据/图表描述
- 结论与建议
- 演讲技巧点评（可选）

模板: `references/templates/presentation.md`

### 5. Podcast (播客/对话)
**特征**: 轻松对话、话题跳跃、金句频出
**输出重点**:
- 话题时间索引
- 金句摘录
- 推荐片段（高光时刻）
- 相关资源链接

模板: `references/templates/podcast.md`

### 6. Tutorial (教程/演示)
**特征**: 步骤演示、操作指导、屏幕录制
**输出重点**:
- 步骤清单（可勾选）
- 关键截图提示
- 常见问题/踩坑点
- 快捷键/命令汇总

模板: `references/templates/tutorial.md`

### 7. Note (个人录屏/语音备忘)
**特征**: 自言自语、快速记录、想法片段
**输出重点**:
- 清理格式化文本
- 想法归类标签
- 待办提取
- 关联笔记链接

模板: `references/templates/note.md`

## 分类器内置的时长区间与关键词（来自 `scripts/classifier.py`）

分类器对每种类型维护 `keywords` / `indicators` / `duration_range`，用于启发式打分
（文件名关键词 +0.3，路径目录提示 +0.2，时长落入区间 +0.2，越界按比例扣分，最后归一化）：

| 类型 | 命中关键词（片段） | 时长区间 |
|------|--------------------|----------|
| meeting | 会议 / 讨论 / 周会 / 例会 / review / sync / standup / 站会 | 300–7200s |
| lecture | 课程 / 讲座 / 教学 / tutorial / lecture / lesson / class | 900–10800s |
| interview | 面试 / 访谈 / 采访 / interview / q&a / 问答 | 600–5400s |
| presentation | 演讲 / 汇报 / presentation / talk / keynote / slide | 300–3600s |
| podcast | 播客 / podcast / 对话 / conversation / chat | 1800–14400s |
| tutorial | 教程 / 演示 / 操作 / howto / tutorial / demo / guide | 60–3600s |
| note | 备忘 / 记录 / 想法 / note / memo / idea | 30–600s |

路径目录提示映射：meeting -> `meeting` / `会议` / `zoom` / `腾讯会议`；lecture -> `lecture` /
`课程` / `教学` / `lesson` / `course`；tutorial -> `tutorial` / `教程` / `demo` / `演示`。
文件名中出现 `YYYY-MM-DD` 或 `meeting|会议|周会|例会|review` 时额外标记为会议线索。
