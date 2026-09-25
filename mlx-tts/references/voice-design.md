# 模型能力与提示词音色设计

本文件是领域知识：Qwen3-TTS 能做什么、`--instruct` 怎么写。**仅在需要设计/微调音色，
或用户问"能不能克隆某人的声音"时加载。**

## 模型概述

Qwen3-TTS 是面向 Apple Silicon 的 1.7B TTS 模型，通过 MLX 框架运行：

- **推理快**：利用 Apple Neural Engine
- **提示词音色设计**：用文字描述想要的音色，不需要参考音频
- **含 ASR**：自带语音转文字
- **低内存**：8-bit 量化，16GB Mac 可跑
- **纯本地**：无云端、无 API key、完全私密
- **语音克隆**：不支持。只能"用提示词描述音色"，不能从参考音频复刻真人声音

## 提示词音色示例

| 风格 | 提示词 |
|------|--------|
| 自信少女 | `"a confident teenage girl, German-Japanese, EVA pilot"` |
| 温柔女声 | `"a warm, gentle female voice, slightly soft"` |
| 磁性男声 | `"a deep, masculine voice with authority"` |
| 儿童声音 | `"a cheerful little child, about 5 years old"` |
| 新闻播报 | `"a professional news anchor, clear and authoritative"` |
| 温柔妈妈 | `"a caring mother, warm and soothing"` |
| 神秘低语 | `"a mysterious whisper, soft and intimate, close to microphone"` |
| 激动演讲 | `"an energetic public speaker, passionate and enthusiastic"` |
| 悲伤叙述 | `"a melancholic storyteller, slow and reflective"` |

## 演绎指令（Qwen3-TTS 支持）

- `"speak slowly and clearly"`
- `"whisper gently"`
- `"speak with excitement"`
- `"calm and soothing tone"`
- `"fast-paced, energetic delivery"`

## 组合多个描述词

```bash
--instruct "a warm female voice, slightly soft, speak slowly with gentle pauses"
```

经验：提示词越简单越稳，过度复杂的指令反而降低音色质量。
