# 音频后处理与输出格式

本文件是领域知识：mlx-audio 不内置音效，用 ffmpeg 兜底的完整命令集。**仅在需要变调、混响、
变速、响度标准化或格式转换时加载。**

## 音色 / 效果（ffmpeg）

**变调（Pitch Shift）：**

```bash
# 升高 2 个半音（更尖）
ffmpeg -i input.wav -af "asetrate=48000*1.12,aresample=48000" output_high.wav

# 降低 2 个半音（更低沉）
ffmpeg -i input.wav -af "asetrate=48000*0.89,aresample=48000" output_low.wav
```

**混响（Reverb）：**

```bash
ffmpeg -i input.wav -af "aecho=0.8:0.9:1000:0.3" output_reverb.wav
```

**语速（Speed）：**

```bash
# 加速 1.2x
ffmpeg -i input.wav -af "atempo=1.2" output_fast.wav

# 减速 0.8x
ffmpeg -i input.wav -af "atempo=0.8" output_slow.wav
```

**响度标准化（Volume Normalize）：**

```bash
ffmpeg -i input.wav -af "loudnorm" output_normalized.wav
```

## 格式转换

```bash
# WAV -> MP3
ffmpeg -i input.wav -b:a 192k output.mp3

# WAV -> AAC（Apple 设备）
ffmpeg -i input.wav -c:a aac -b:a 192k output.m4a

# WAV -> FLAC（无损压缩）
ffmpeg -i input.wav output.flac

# WAV -> OGG Vorbis
ffmpeg -i input.wav -c:a libvorbis -q:a 6 output.ogg
```

## TTS 输出格式

- **默认**：WAV（48kHz, 16-bit）
- **可选**：`--audio-format wav|mp3|flac`

mlx-audio 默认只出 WAV；要 MP3/AAC/FLAC/OGG，用上面的 ffmpeg 转换命令（高质量 MP3 可用
`-b:a 256k`）。

## ASR 输出格式

`mlx_audio.stt.generate` 的 `--format` 取值：

- `--format txt`：纯文本（默认）
- `--format json`：带时间戳的 JSON
- `--format srt`：字幕格式
