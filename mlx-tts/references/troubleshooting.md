# 故障排除与性能提示

本文件是失败模式知识。**仅在生成失败、音质异常，或需要性能调优时加载。**

## 常见问题

| 现象 | 解决 |
|------|------|
| 模型下载失败/超时 | 用 `HF_ENDPOINT=https://hf-mirror.com` 或 ModelScope（见 `references/install-apple-silicon.md`） |
| 内存不足 (OOM) | 模型已是 8-bit 量化；关闭其他应用；长文本改用分块 |
| Command not found | 重启终端或运行 `uv tool update-shell` |
| 音频格式不支持 | 先转换：`ffmpeg -i input.mp3 output.wav` |
| M1/M2 报错 | 确认 macOS 14.0+；MLX 仅支持 Apple Silicon |
| 模型路径错误 | 用绝对路径或 `realpath` |
| 音色质量差 | 换不同的 `--instruct`；通常越简单越好 |
| 音频被截断 | 文本过长；超过 500 字用分块（见 `references/batch-and-long-text.md`） |
| 发音错误 | 用音近拼写或连字符：`"AI" -> "A I"`、`"COVID" -> "Co-vid"` |

## 性能提示

1. **首跑慢**：首次使用会下载约 2GB 模型。
2. **保持句子完整**：不要在句子中间切分。
3. **提示词简单更好**：避免过于复杂的指令。
4. **用 `--verbose`**：需要调试时看详细输出。

## 调试模式

```bash
# 详细输出
mlx_audio.tts.generate --verbose --text "Hello" --output test.wav

# 查看模型缓存
ls -la ~/.cache/huggingface/hub/ | grep mlx

# 查看磁盘空间
df -h ~/.cache/huggingface/

# 最小化测试
mlx_audio.tts.generate --text "Test" --output /tmp/test.wav
```
