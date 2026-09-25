# 流水线设计与关键取舍

本文件是领域知识：为什么这样设计、每一步的产物是什么。**仅当需要解释或调整流水线行为时加载。**

## 流水线

```text
视频 -> 抽音轨(16kHz) -> ASR(whisper) -> AI翻译 -> TTS(dub_segments) -> 合并音轨 -> 烧录硬字幕
```

## 关键设计决策

| 原则 | 原因 |
|------|------|
| **保留原始 ASR 时间戳** | 它们天然对齐视频画面；对配音重新 ASR 会漂移。 |
| **分段变速**（0.88–1.20x） | 对整条配音做全局 atempo 会听起来很机械；分段调整更自然。 |
| **硬字幕（烧录进画面）** | 软字幕并非所有平台都显示；烧录后一定可见。 |
| **ASR 用 16kHz 单声道** | Whisper 期望这个格式；更高采样率只浪费算力，不提升准确率。 |
| **首段作音色参考保证音色一致** | mlx-tts 支持 `--ref_audio`；第一段设定后续所有段的音色。 |
| **默认不做人声分离 (Demucs)** | 对典型旁白/讲话类视频，去除背景音乐是不必要的开销。 |
| **用 `large-v3-turbo` 模型** | 准确率/速度平衡最佳；对专有名词和快速语速明显优于 `base`。 |

`dub_segments.py` 的实现细节：`TTS_MODEL` 固定为
`mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit`，`TTS_INSTRUCT` 为
`"a professional male narrator, clear and natural, conversational pace"`，单段 TTS 超时
`TTS_TIMEOUT = 120s`（失败重试一次，再失败用等长静音占位），相邻间隔小于 `GAP_BRIDGE_S = 1.0s`
时把下一段提前桥接；输出混音采样率 24kHz 单声道。

## 产物文件

| 文件 | 说明 |
|------|------|
| `output_final.mp4` | 最终视频：配音音轨 + 硬字幕 |
| `subtitle_synced.srt` | 同步字幕（原始时间戳 + 译文） |
| `dubbing.wav` | 逐段对齐后的配音音轨 |

`dub.py` 端到端运行时，中间产物放在 `<视频名>_dubbed/` 目录；翻译步骤会先生成
`to_translate.txt` 并**要求 AI 翻译**后写入 `translated.txt`（每段一行），随后重跑同一命令继续。
输出默认命名为 `<视频名>_<目标语言>.mp4`。

## 依赖

| 组件 | 安装 | 用途 |
|------|------|------|
| `ffmpeg` | `brew install ffmpeg` | 抽音轨、合并音轨 |
| `openai-whisper` | `pip install openai-whisper` | 语音识别 (ASR) |
| `moviepy` | `pip install moviepy` | 把字幕烧进视频 |
| `mlx-audio` | `pip install mlx-audio` | Apple Silicon 上的 TTS |
| `qwen-asr` | `pip install qwen-asr`（可选） | 更好的中文 ASR |
