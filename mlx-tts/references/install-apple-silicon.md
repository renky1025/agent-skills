# 安装与 Apple Silicon 环境要求

本文件是环境知识：安装命令、验证方式、模型标识与国内下载加速。**仅在首次安装、换机、
或模型下载失败时加载。**

## 环境要求

- Apple Silicon Mac（M1 / M2 / M3 / M4）。Intel Mac、Windows、Linux 不适用。
- macOS 14.0+（MLX 要求）。
- 内存 16GB 起；模型已做 8-bit 量化，约 8GB 常驻。低于 16GB 可能能跑但更慢。

## 一条命令安装

```bash
brew install ffmpeg uv && uv tool install --force "mlx-audio" --prerelease=allow
```

## 验证安装

```bash
uv tool list | grep mlx
# 应显示: mlx-audio v0.4.2
```

若命令找不到，重启终端或运行 `uv tool update-shell`。

## 模型下载

首次运行时自动下载，总量约 2GB，落在 `~/.cache/huggingface/hub/`：

- `mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit`
- `mlx-community/Qwen3-ASR-0.6B-bf16`

`dub_segments.py` 等下游脚本默认使用 `mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit`。

### 中国大陆加速下载

方案 1 - HuggingFace 镜像：

```bash
export HF_ENDPOINT=https://hf-mirror.com
```

方案 2 - ModelScope（更快）：

```bash
pip install modelscope

# 下载 TTS 模型
modelscope download \
  --model mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit \
  --local_dir ~/.cache/huggingface/hub/Qwen3-TTS

# 下载 ASR 模型
modelscope download \
  --model mlx-community/Qwen3-ASR-0.6B-bf16 \
  --local_dir ~/.cache/huggingface/hub/Qwen3-ASR
```

## 排查缓存与磁盘

```bash
# 查看模型缓存
ls -la ~/.cache/huggingface/hub/ | grep mlx

# 查看磁盘空间
df -h ~/.cache/huggingface/

# 最小化验证（下载是否可用）
mlx_audio.tts.generate --text "Test" --output /tmp/test.wav
```
