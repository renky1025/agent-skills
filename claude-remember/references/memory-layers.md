# Memory Layers: What Goes Where

Read this when a memory entry's destination is genuinely ambiguous, or when the user asks why
something belongs in one layer rather than another. Not needed for the mechanical scan itself.

---

## 一、四个层级与典型宿主

1. **项目级记忆**：项目根目录下的记忆文件（如 `MEMORY.md` / `CLAUDE.md` / `.cursorrules` 等），
   所有协作者共享。
2. **用户级记忆**：用户主目录下的全局记忆文件，跨项目共享个人偏好。
3. **运行日报**：每日追加的工作日志（如 `YYYY-MM-DD.md`）。
4. **自动记忆 / 云记忆**：系统自动维护的长期记忆（通常不可手动修改）。

> 不要假设固定的文件命名。执行前先用 Glob / Grep 确认实际存在的记忆文件路径。

## 二、判定时的三个陷阱

- **记忆文件存的是 AI 助手的指令**，不包括用户对外部工具的偏好（编辑器主题、IDE 快捷键等）。
  这类条目不要提升，留在原处或建议用户放进工具自身的配置。
- **Workflow practices（PR conventions、merge strategies、branch naming）本质歧义**：
  既可能是个人习惯，也可能是团队约定 —— 问用户，不要猜。
- **拿不准就问**，不要替用户决定归属。

## 三、为什么"保持不动"也是一个有效结论

自动记忆里大量条目是会话特定观察与不确定的模式。把它们全搬进项目或用户记忆会稀释
真正稳定的约定，反而降低记忆质量。因此"No action needed"必须作为正式的一类结论输出，
而不是省略。

## 四、与目标层冲突时的裁决

- 同一条结论在新旧两层都出现 -> 以**较新的**为准，提议更新较旧的一层。
- 两层互相矛盾且无法判断先后 -> 不自动裁决，列入 Ambiguous 交用户决定。
