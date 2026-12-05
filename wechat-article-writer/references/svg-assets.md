# 配图与封面：SVG 绘制 → PNG 交付

**在写完正文、去 AI 味通过后执行。** 配图与封面一律先画 SVG，再转 PNG；聊天交付 PNG，并保留 SVG 源文件便于改稿。

## 尺寸

| 用途 | 推荐画布 | 说明 |
|------|----------|------|
| 公众号列表封面 | `900×383`（约 2.35:1） | 后台「封面」主图 |
| 备选横图封面 | `1080×608`（约 16:9） | 分享卡片更清晰 |
| 正文配图 | 宽 `1080`，高按内容（建议 600–1400） | 文内插图；每篇 1–3 张 |
| 方图备选 | `1080×1080` | 少数栏目/二次分发 |

导出 PNG 时默认用 2× 清晰度（脚本 `--scale 2`），或直接指定像素宽高。

## 何时配图

- **封面（必做）**：每篇交付 1 张封面 PNG + SVG。
- **正文配图（默认做）**：在结构转折、概念对比、流程步骤处插图；观点文至少 1 张，教程/方法论 2–3 张。
- **用户只要文字**：跳过本步，但在交付里注明「未出图」。

## 视觉原则

1. **杂志风扁平插画**：大色块、少渐变、少投影；不要拟物、不要照片拼贴感。
2. **字少图清**：封面主标题 ≤ 14 字；正文配图文字 ≤ 6 处短标签。
3. **字体**：中文 `Noto Sans CJK SC`，英文/数字可用 `Noto Sans`；SVG 里写 `font-family="Noto Sans CJK SC, Noto Sans, sans-serif"`。
4. **配色跟情绪**：沉思 slate/indigo；锐利 coral；温暖 forest；科技 purple；国风低饱和青绿/朱砂。全文配图共用同一色板。
5. **不编造品牌**：不要伪造微信/公众号官方 UI；不要塞假二维码、假头像。
6. **可读优先**：对比度足够；小字 ≥ 24px（在 1× 画布上）；重要信息远离边缘 48px 安全区。

## SVG 写法要点

```xml
<svg xmlns="http://www.w3.org/2000/svg" width="900" height="383" viewBox="0 0 900 383">
  <rect width="900" height="383" fill="#0F172A"/>
  <!-- 装饰几何 / 简笔图标 / 标题 -->
  <text x="64" y="200" font-family="Noto Sans CJK SC, sans-serif"
        font-size="48" font-weight="700" fill="#F8FAFC">标题</text>
</svg>
```

- 用 `viewBox` + 固定 `width/height`，方便缩放。
- 图标用手绘 path / 简单几何，**不要**外链 CDN 图片或 Web Component。
- 中文务必在本机渲染（本机已装 Noto CJK）；转 PNG 前用脚本，不要截浏览器窗口凑合（除非 cairosvg 缺字）。

## 封面构图模板（选一）

1. **大标题左对齐**：左 60% 标题+副标，右 40% 抽象几何/隐喻图形。
2. **居中金句**：一句金句居中，上下留白，角落轻量装饰。
3. **对比分栏**：左右两色对比（Before/After、旧/新），中间短标题。
4. **数据冲击**：超大数字 + 一行解释，适合数据开头的文章。

## 正文配图类型（选合适的）

- **流程**：纵向 3–5 步，圆点编号 + 短句。
- **对比**：两栏或「坑 vs 解法」。
- **概念图**：中心词 + 3–4 个辐射要点。
- **清单卡**：3 条要点卡片，适合方法论小结处。

在正文 Markdown 里用占位标注插入位置，例如：

```markdown
![配图1：三步流程](illustrations/01-flow.png)
```

## 文件与转换

工作目录建议：

```
/workspace/wechat-articles/<slug>/
  article.md
  cover.svg
  cover.png
  illustrations/
    01-xxx.svg
    01-xxx.png
```

转换（本机 skill 自带 venv + 脚本）：

```bash
SKILL=/path/to/skills/wechat-article-writer   # 换成实际安装路径（如 <repo>/wechat-article-writer）
# 封面 900×383，导出 2× -> 1800×766
"$SKILL/.venv/bin/python" "$SKILL/scripts/svg2png.py" cover.svg cover.png --width 1800 --height 766
# 正文配图（按 SVG 原始比例 ×2）
"$SKILL/.venv/bin/python" "$SKILL/scripts/svg2png.py" illustrations/01-flow.svg --scale 2
```

若 cairosvg 中文缺字，改用 infocard 的 Playwright 截图路径：把 SVG 嵌进最小 HTML，再 `node .../infocard/assets/capture.js`。

## 交付清单（本步）

- [ ] `cover.svg` + `cover.png`
- [ ] 正文配图各 1 套 `.svg` + `.png`（若需要）
- [ ] 聊天附件发送 PNG；文案方案里写清每张图用途与插入位置
- [ ] 色板与标题用字和正文情绪一致

## 与 output-format 的衔接

在「七、低创作度风险评估」之后追加：

```markdown
## 八、视觉资产
- 封面：cover.png（900×383 @2x）
- 配图：
  1. 01-xxx.png — 插入位置：第一部分后
  2. ...
```
