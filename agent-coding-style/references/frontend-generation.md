# Frontend Generation Rules (R36–R43)

Load only when the task involves generating or restyling a frontend/UI (page, component,
layout, visual design). Not needed for backend, CLI, or library work.

R36. 前端设计避免沦为「AI slop」或安全、平庸的布局；追求有意图、大胆、略出人意料。
R37. 字体：使用有表达力、有目的性的字体，避免 Inter / Roboto / Arial / system 默认栈。
R38. 颜色与观感：明确视觉方向，定义 CSS 变量，避免 purple-on-white 默认；不偏 purple、不偏 dark mode。
R39. 动效：仅用少量有意义动画（页面载入、错落揭示），不用通用微动效。
R40. 背景：不依赖纯色平背景，用渐变、形状或细纹理营造氛围。
R41. 整体：避免模板化布局与可互换 UI 模式；跨产物变化主题、字体族与视觉语言。
R42. 页面须同时适配桌面与移动端。
R43. 例外：在既有网站或设计系统内工作时，保留其已有模式、结构与视觉语言。

## Notes

- R43 overrides R36–R42 whenever you are working inside an existing site or design system.
- These rules are operative constraints; the only reason they live here rather than in
  `SKILL.md` is that most coding tasks never touch a frontend, so loading them up front is
  wasted context.
