# 示例：小白写法 vs 大师写法

本文件是完整对照范例。**仅在用户想看"好坏提示词差别"，或需要示范五维如何落地时加载。**

## 小白写法（避免）

```text
A beautiful girl standing in street.
```

结果：平平无奇，像个塑料手办。

## 大师写法（推荐）

```text
Ultra-realistic iPhone-style candid shot of a young Korean woman in her 20s
(idol-like facial ratio, natural beauty), captured from a distance as if
secretly photographed. She is walking through a quiet autumn city street
at morning, expression neutral with no smile, eyes slightly down or
looking forward naturally (not toward the camera). Her outfit is casual
office-casual: light knit top + simple slacks + thin jacket or cardigan,
soft neutral colors. Hair long, slightly wavy, neatly styled with natural
movement. The photo is slightly shaky and softly blurred due to motion for
true candid feel. Background: soft autumn morning light, muted golden tones,
blurred buildings and commuters passing far behind. Realistic depth, no
cinematic contrast. Shot from a distance with slight zoom, 45-degree angle
from the side. Film tone: soft Kodak Portra 400 grain, warm but subtle
color fade, realistic skin texture. No illustration style, no dramatic
lighting, pure realism, everyday emotion, quiet atmosphere.
--ar 9:16
```

## 拆解

| 维度 | 对应片段 |
|------|---------|
| 主体描述 | `a young Korean woman in her 20s ... light knit top + simple slacks` |
| 构图位置 | `captured from a distance ... 45-degree angle from the side` |
| 光线逻辑 | `soft autumn morning light, muted golden tones` |
| 相机视角 | `Shot from a distance with slight zoom` + 胶片质感 |
| 风格质感 | `iPhone-style candid shot`、`soft Kodak Portra 400 grain`、`No illustration style` |
| 不完美词 | `slightly shaky and softly blurred due to motion` |
