# 转录引擎：insanely-fast-whisper / faster-whisper

本文件是领域知识：为什么用 faster-whisper、模型与精度怎么选、依赖怎么装、常见失败模式。
**仅当需要调参、换模型、排查转录失败时加载。**

## insanely-fast-whisper 优势

基于 [faster-whisper](https://github.com/SYSTRAN/faster-whisper)，比原始 Whisper **快 2-4 倍**：

| 特性 | openai-whisper | faster-whisper |
|------|----------------|----------------|
| **速度** | 1x (基准) | 2-4x |
| **内存** | 较高 | 降低 50% |
| **精度** | 标准 | 相同 |
| **量化** | float32 | int8/int8_float16/float16/float32 |
| **VAD** | 无 | 内置 |
| **词级时间戳** | 无 | 支持 |

`scripts/insanely_fast_transcriber.py` 的 `InsanelyFastTranscriber` 默认
`compute_type="int8"`、`cpu_threads=4`、`num_workers=1`、`vad_filter=True`、
`word_timestamps=True`，VAD 参数为 threshold 0.5 / min_speech 250ms / min_silence 500ms /
speech_pad 400ms。设备在未显式指定时按 `torch.cuda.is_available()` 自动选 cuda 或 cpu。
模型名 `large` 会被映射为 `large-v3`。

`scripts/video_processor.py` 在 faster-whisper 不可用时会抛
`RuntimeError("faster-whisper 未安装。请运行: pip install faster-whisper")`——**没有** openai-whisper
兜底路径，所以缺依赖必须显式安装。

## 模型选择建议

| 模型 | 显存需求 | 速度 | 适合场景 |
|------|----------|------|----------|
| `tiny` | ~1GB | 最快 | 快速预览、实时测试 |
| `base` | ~1GB | 快 | **推荐**，平衡速度质量 |
| `small` | ~2GB | 中 | 更精准，慢 2x |
| `medium` | ~5GB | 慢 | 高精度，慢 4x |
| `large-v3` | ~10GB | 最慢 | 最佳质量，慢 8x |

CLI 的 `--model` 只接受 `tiny/base/small/medium/large`（`large` 即 `large-v3`）。配置文件里的
`whisper.model` 校验列表同为这五项。

## 设备与精度配置

```yaml
whisper:
  device: auto        # auto/cpu/cuda/mps
  compute_type: int8  # int8/int8_float16/float16/float32
```

- **int8**: 最快，内存占用最小，质量损失极小（推荐）
- **float16**: 更快，需要 GPU
- **float32**: 标准精度

> 注意：`whisper.device` 的 schema 声明支持 `mps`，但 `insanely_fast_transcriber` 只在
> `"cuda"` 与 `"cpu"` 之间自动选择；显式写 `mps` 会原样传给 faster-whisper，需自行确认可用性。

## 依赖安装

```bash
# ffmpeg
brew install ffmpeg              # macOS
sudo apt install ffmpeg          # Ubuntu
winget install Gyan.FFmpeg       # Windows

# Python 依赖
pip install -r requirements.txt
```

`requirements.txt` 内容：

```text
# 语音转文字 - 使用 faster-whisper (insanely-fast-whisper 的核心)
faster-whisper>=1.0.0

# 其他依赖
ffmpeg-python>=0.2.0
pyyaml>=6.0
requests>=2.31.0
jinja2>=3.1.0
python-dateutil>=2.8.0
yt-dlp>=2023.12.30
notion-client>=2.2.1

# 性能优化依赖
onnxruntime>=1.16.0
torch>=2.0.0
```

## 常见失败模式

| 现象 | 原因 | 处理 |
|------|------|------|
| Whisper 下载模型失败/超时 | 访问不到 HuggingFace | 设镜像 `export HF_ENDPOINT=https://hf-mirror.com`（旧文档写的 `WHISPER_MIRROR` 不被 faster-whisper 读取） |
| 视频无音频 | 容器无音频轨 | `ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of default=noprint_wrappers=1 input.mp4` |
| 分类不准确 | 启发式打分为主 | 手动指定 `--type meeting`，或调整 `classification.confidence_threshold` |
| 处理超时 | 视频过长 | 分段 `--segment-duration 1800`（30 分钟一段） |
| 显存不足 | 模型过大 | 换小模型或 `compute_type: int8` |
| CUDA 不可用 | 无 GPU | `device: cpu` + `compute_type: int8` |
| 音频提取失败 | 缺 ffmpeg | 安装 ffmpeg；提取命令为 `-vn -acodec pcm_s16le -ar 16000 -ac 1 -y` |
