# 常见错误与排查

本文件是失败模式知识。**仅在实际报错、音画不同步或字幕没出现时加载。**

| 错误做法 | 为什么会失败 | 正确做法 |
|---------|-------------|---------|
| ffmpeg 不带 `-map` | 会选中原视频的音轨，配音被忽略 | 始终用 `-map 0:v:0 -map 1:a:0` |
| 对整条配音做全局 atempo | 所有语音被统一变速（EN->ZH 约 0.8x），听感机械 | 分段对齐（`dub_segments.py`） |
| 对配音重新 ASR 取时间戳 | 时间戳与画面漂移 | 复用 Step 1 的原始时间戳 |
| 译文行数 ≠ SRT 段数 | `dub_segments.py` 要求严格 1:1 | 先数 SRT 段数，再逐段翻译，行数必须一致 |
| 用 whisper 的 `base`/`tiny` | 专有名词错误、快速语音漏字 | 用 `large-v3-turbo` 或 `turbo` |
| 未确认 FFmpeg 的 libass 就烧字幕 | `subtitles=` 滤镜会静默失败 | 用 `scripts/burn_subtitles.py`（moviepy） |
| 乱序翻译 | 字幕在错误时间出现 | 保持段序：每段一行译文 |
| 跳过验证 | 音轨可能没被替换 | 用 ffprobe 确认视频流和音频流都在 |
| 字幕字体缺失 | 中文烧录成方框 | `burn_subtitles.py` 会自动探测 PingFang / Noto / 微软雅黑等中文字体，可用 `--font` 覆盖 |

验证音轨是否已被替换：

```bash
ffprobe -v error -show_entries stream=codec_type -of csv=p=0 output_temp.mp4
# 应显示: video, audio
```
