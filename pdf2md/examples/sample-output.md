# 样例输出

读取时机：需要向用户展示"转换后长什么样"、或核对输出结构是否符合预期时读。
正常转换不需要读本文件。

---

## 输出目录结构

```text
output/
+-- document.md              # 主Markdown文件
+-- document.json            # 结构化JSON（含边界框坐标）
+-- summary.json             # 处理摘要
+-- images/                  # 提取的图片
    +-- image_001.png
    +-- image_002.png
    +-- ...
```

## Markdown 样例

```markdown
# 文档标题

## 第一章 介绍

这是一段正文内容。OpenDataLoader 会正确保留**粗体**和*斜体*。

### 表格示例

| 列1 | 列2 | 列3 |
|-----|-----|-----|
| A1  | B1  | C1  |
| A2  | B2  | C2  |

### 图片示例

![image](images/image_001.png)

### 数学公式

行内公式: $E = mc^2$

块级公式:
$$
\frac{f(x+h) - f(x)}{h}
$$

## 第二章 方法

...
```

## 每个元素的坐标

`document.json` 为每个元素保留边界框坐标，可用于溯源引用：把 markdown 片段映射回 PDF 的
具体位置。
