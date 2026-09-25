# Voicebox 与 MLX-TTS 对比、外链

本文件是选型知识。**仅在用户犹豫"用哪个 TTS 工具"，或需要官方链接时加载。**

## 对比

| 特性 | Voicebox | MLX-TTS (Qwen3-TTS) |
|------|----------|---------------------|
| **平台** | macOS/Windows/Linux | 仅 Apple Silicon |
| **GUI** | 桌面应用 | 仅 CLI |
| **多引擎** | 5 个引擎 (Qwen3, Lux, Chatterbox, TADA) | 仅 Qwen3-TTS |
| **语音克隆** | 支持（从参考音频） | 不支持（仅提示词） |
| **音效** | 内置（混响/变调/延迟） | 靠 ffmpeg 后处理 |
| **时间线编辑器** | 支持（Stories 编辑器） | 无 |
| **批处理** | 支持 | 脚本化 |
| **API** | REST API | 无 |
| **安装** | 下载 DMG/MSI | 一条命令 |
| **速度** | 快 | 快（MLX 优化） |
| **内存** | 可配置 | ~8GB |
| **隐私** | 本地 | 本地 |

## 何时用 Voicebox

- 需要 GUI 与可视化时间线
- 需要从音频做语音克隆
- 需要内置音效
- 需要多平台支持

## 何时用 MLX-TTS

- 只用 Apple Silicon Mac
- 偏好 CLI 与脚本化
- 想快速安装（`brew install`）
- 想要轻量方案

## 官方链接

- [MLX-Audio GitHub](https://github.com/Blaizzy/mlx-audio)
- [Qwen3-TTS Model](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit)
- [Qwen3-ASR Model](https://huggingface.co/mlx-community/Qwen3-ASR-0.6B-bf16)
- [ModelScope](https://www.modelscope.cn/)
- [HuggingFace Mirror](https://hf-mirror.com/)
