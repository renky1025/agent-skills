# 上游、依赖与许可

读取时机：需要安装依赖、核对上游版本/出处、或用户问"这是什么工具 / 许可怎么算 / 有没有轻量替代"时读。

---

## 定位

基于 [OpenDataLoader PDF](https://github.com/opendataloader-project/opendataloader-pdf) 的高精度
PDF 解析器封装，把 PDF 转换为 Markdown，特别适合 AI / RAG 工作流。

## 依赖说明

- **Java 11+**：解析引擎基于 Java。
- **Python 3.10+**：Python 接口。
- **OpenDataLoader PDF**：`pip install -U opendataloader-pdf`
- **hybrid 模式额外依赖**：`pip install -U "opendataloader-pdf[hybrid]"`

## 自动安装

环境检查失败时，CLI 会自动执行安装（`--install` 也可显式触发）：

```bash
pip install -U opendataloader-pdf
pip install -U "opendataloader-pdf[hybrid]"
```

## 能力来源

以下能力由 CLI 脚本 `scripts/pdf2md.py` 一并实现，文档与源码不重复维护以避免漂移：
环境检查、单文件/批量转换、混合模式后端、OCR、公式、图片与表格后处理、失败重试。

## 备选方案

- **原生 PDF 读取**：对于简单的数字版 PDF，当前模型可直接读取 PDF 内容并输出 Markdown，
  无需安装 OpenDataLoader 工具链。适合快速处理少量简单文档。复杂表格、公式、扫描件仍需
  hybrid 模式。

## 相关链接

- [OpenDataLoader GitHub](https://github.com/opendataloader-project/opendataloader-pdf)
- [官方文档](https://opendataloader.org/docs)
- [Benchmark 结果](https://github.com/opendataloader-project/opendataloader-bench)

## License

Apache 2.0，与 OpenDataLoader PDF 保持一致。
