# 常见问题与失败模式

读取时机：转换报错、结果质量不达预期、或用户报告某种文档类型处理有问题时读。
正常转换不需要读本文件。

---

## Q: 转换后表格格式错乱？

使用 `--mode=hybrid`，它会自动处理复杂/无边框表格。

## Q: 扫描版 PDF 识别率低？

添加 `--ocr`，并确保同时使用 `--mode=hybrid`。中文扫描件用 `--ocr --ocr-lang=ch_sim`。

## Q: 大文件内存不足？

OpenDataLoader 会自动流式处理；如仍遇内存问题，改用 `--mode=fast`。
CLI 内部对内存类错误 (`"memory" in error_msg`) 也会自动降级到 fast 模式重试。

## Q: 图片没有正确提取？

确保 `--extract-images` 未被关闭（默认开启），并检查输出目录的 `images/` 文件夹。
CLI 会把 OpenDataLoader 生成的 `{filename}_images/` 目录整理为统一的 `images/`，
并同步改写 markdown 中的图片引用路径。

## Q: 数学公式显示不正确？

使用 `--mode=hybrid --formula`，公式会以 LaTeX 格式输出。

## Q: 中文 PDF 乱码？

数字版 PDF 应正常显示；扫描版 PDF 使用 `--ocr --ocr-lang=ch_sim`。

## Q: PDF 已加密？

CLI 检测到密码/加密错误时直接返回 `PDF 已加密，请先解密后再处理`，不会自动绕过。让用户先解密。

## Q: hybrid 后端起不来？

`opendataloader-pdf-hybrid` 命令缺失说明没装 hybrid 额外依赖，执行
`pip install -U "opendataloader-pdf[hybrid]"`。后端最多等待 30 秒探活
（轮询 `http://localhost:<port>/health`）；超时后 CLI 会打印 `Hybrid 后端启动失败，切换到 fast 模式`
并继续以 fast 转换，而不是整体失败。
