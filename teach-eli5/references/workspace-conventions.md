# 教学工作区约定

本文件说明教学状态存在哪里、每个文件的作用，以及本技能与 mattpocock `teach` 方法论的
关系。第一次为某个主题开课时读。

## 工作区 = 当前目录

把**当前目录**当作教学工作区。用户的学习状态用若干文件持久化，跨会话累积：

| 路径 | 作用 |
|------|------|
| `MISSION.md` | 用户**为什么**想懂这个主题（所有教学决策的锚点），格式见 `mission-format.md` |
| `lessons/*.html` | 每**一课**是一个自包含 HTML 教学页，这是教学的主单元，命名 `0001-<slug>.html` 递增 |
| `assets/` | **可复用组件**（共享样式表、类比卡片模板、图示 helper、quiz widget）；第一个该有的组件是 `base.css` |
| `GLOSSARY.md` | 术语表，本工作区的"官方语言"；一旦建立，每课都遵守，格式见 `glossary-format.md` |
| `learning-records/*.md` | 学习记录（类似软件开发的 ADR），记录用户已搞懂的非显然结论，命名 `0001-<slug>.md` 递增 |
| `NOTES.md` | 你的草稿本，记用户偏好与工作备忘 |

## 为什么状态化

跨会话累积是"讲一次"和"教会"的分界。有了 MISSION 和 learning-records，下一次开课不必
重新问一遍用户已经知道什么，可以直接从最近发展区继续。

## 与 mattpocock teach 的关系

本技能取其**骨架**（MISSION 锚定、ZPD 选材、课时自包含 HTML、assets 复用、
glossary/learning-records 沉淀），并叠加 eli5 的**小白约束**（图多字少、类比先行、
禁行话、一图流复习）。

原 `teach` 面向"在 workspace 里长期学一门技能"（如瑜伽、Rust），本技能面向"把一件事
给外行讲明白"，因此略去了社区/智慧（community）分支，强化可视化与单页可懂性。
