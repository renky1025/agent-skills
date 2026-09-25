# 光线逻辑

本文件是提示词词库：光线的三角公式与写法。**仅在填充提示词的第三维度、或画面"像套滤镜/没有层次"时加载。**

**三角公式：光线 = 方向 × 光比 × 色温**

## 1. 方向：光从哪来、打在哪、造成什么结果

三要素：**方向**（from right）、**照射对象**（subject's face）、**阴影结果**（long shadows）

正确写法示例：

> `soft sunlight entering from the right window, lighting the subject's face, casting long shadows on the table`

### 主光与辅光

```text
(subject), lit by warm key light from the right, soft fill light from the left, creating balanced shadows
```

## 2. 光比：控制画面的深度与视觉节奏

AI 模型倾向于"亮度平均"，必须明确告诉 AI：哪里是亮面、哪里是暗面、亮暗之间是突变还是渐变。

示例：

> `a man standing under a streetlight, face illuminated brightly, background fading into shadow, strong contrast ratio, smooth light falloff`

## 3. 色温：光的情绪与时间逻辑

错误：`warm lighting`（整张图偏橙，像套滤镜）

正确：`warm sunlight hitting the character's face, cool blue ambient light in the background`（建立冷暖对比，分出层次）

### 色温与时间段

| 时间 | 色温趋势 | 情绪表现 | 提示词参考 |
|------|---------|---------|-----------|
| 清晨 | 偏冷 | 宁静、朦胧 | `misty morning light, cool tone` |
| 正午 | 中性 | 清晰、真实 | `neutral daylight` |
| 傍晚 | 偏暖 | 柔和、浪漫 | `golden hour sunlight` |
| 夜晚 | 冷暖混合 | 孤独、都市感 | `warm lamp light, cool ambient shadow` |

## 光线综合示例

```text
a woman standing near a window,
lit by warm sunlight entering from the right,
soft highlight on her face, background in cool shadow,
medium contrast lighting ratio, smooth gradient light transition
```

> 描述光的**逻辑**，而不是光的**形容词**。
