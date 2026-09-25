# 主题配色（CSS 变量表）

读取时机：`--theme` 确定后、写 HTML 之前读，取该主题的 CSS 变量原值直接注入 `<style>`。
只读被选中的那一节即可；不需要通读所有主题。

主题与情绪的对应关系见 SKILL.md 的 `## Decision Rules`。

---

## slate · 沉思/技术

```
--bg: #F8FAFC
--text-primary: #0F172A
--text-secondary: #475569
--accent: #0F172A
--border: #E2E8F0
```

## coral · 锐利/创意

```
--bg: #FFF1F2
--text-primary: #4C0519
--accent: #E11D48
--border: #FFE4E6
```

## indigo · 沉思/教育

```
--bg: #EEF2FF
--text-primary: #1E1B4B
--accent: #4F46E5
--border: #E0E7FF
```

## forest · 温暖/科研

```
--bg: #F0FDF4
--text-primary: #052E16
--accent: #16A34A
--border: #DCFCE7
```

## sunset · 锐利/创意

```
--bg: #FFFAF4
--text-primary: #451A03
--accent: #EA580C
--border: #FFEDD5
```

## purple · CLI/暗色科技

```
--bg: #0F111A
--text-primary: #F0F0F5
--text-secondary: #8B8DA3
--accent: #A78BFA
--accent-light: #2A2C3D
--border: #1E2030
--highlight-bg: #181924
--dark-card: #1A1B26
```

## guofeng · 国风/人文

```
--bg: #F5EDE0
--card-bg: #FAF3E7
--text-primary: #2D1F14
--text-secondary: #7A6A5A
--accent: #C5615C
--accent-light: rgba(197,97,92,0.15)
--border: #E2D4C2
--highlight-bg: #F0E6D6
--dark-card: #2D1F14
```

## editorial · 编辑/杂志风（长文/专访/报告/知识图谱）

默认主题。本主题有专属布局规则，见 `editorial-layout.md`。

```
--bg: #F6F1E7
--card-bg: #FFFFFF
--text-primary: #1A1A1A
--text-secondary: #5A544A
--accent: #15233F
--accent-light: #DDE7F0
--border: #D8CFC0
--highlight-bg: #F1ECDE
--dark-card: #15233F
--gold: #F5C518
--navy: #15233F
```

## dashboard · 发布/数据

本主题有专属布局规则，见 `dashboard-layout.md`。

```
--bg: #0A0A0A
--card-bg: #141414
--text-primary: #FFFFFF
--text-secondary: #A0A0A0
--accent: #4ADE80
--accent-light: rgba(74,222,128,0.1)
--border: #2A2A2A
--highlight-bg: #1A1A1A
--dark-card: #0F0F0F
--green: #4ADE80
--orange: #F59E0B
--blue: #3B82F6
```

## knowledge · 科普/知识卡片

本主题有专属布局与组件库，见 `knowledge-layout.md`。

```
--bg: #F4F7FA
--card-bg: #FFFFFF
--text-primary: #1E293B
--text-secondary: #475569
--text-muted: #94A3B8
--accent: #0E4377
--accent-light: #E0F2FE
--border: #E2E8F0
--highlight-bg: #F0F7FF
--success: #10B981
--success-bg: #ECFDF5
--warning: #D97706
--warning-bg: #FFFBEB
--dark-card: #0E4377
```
