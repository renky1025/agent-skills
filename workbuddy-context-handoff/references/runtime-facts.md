# WorkBuddy 运行时事实（已实测，别再猜）

读取时机：需要确认 hook 事件名、matcher 语义、hook 入参、transcript 位置、内置压缩阈值，
或要向用户解释"为什么上下文到 X% 就自动压缩了"时读。只做配置落地时不必读全文。

---

1. **运行时**：桌面端 agent 跑的是 app.asar 里的 `cli/dist/codebuddy.js`（CodeBuddy Code）。
   查行为：解包 asar 后 grep 这个文件。

2. **hooks 位置**：settings 的 `hooks` 键。
   - 用户级 `~/.workbuddy/settings.json`（PRODUCT_LOWERCASE_NAME=workbuddy）
   - 项目级 `<proj>/.workbuddy/settings.json`
   - hooks 跨 scope 合并，同事件并行执行

3. **已实现的 hook 事件**：PreToolUse / PostToolUse / PostToolUseFailure / Notification /
   UserPromptSubmit / SessionStart / SessionEnd / Stop / SubagentStart / SubagentStop /
   PreCompact / PermissionRequest / WorktreeCreate / WorktreeRemove

4. **matcher 是正则**：`new RegExp(matcher).test(matchValue)`。matchValue 按事件：
   SessionStart→`source`(startup/resume/clear/compact)、PreCompact→`trigger`(manual/auto)、
   SessionEnd→`reason`、PreToolUse/PostToolUse→tool_name。

5. **hook 入参**没有 token 用量：`{session_id, transcript_path, cwd, permission_mode, hook_event_name, ...}`

6. **transcript**：`~/.workbuddy/projects/<cwd-slug>/<session-id>.jsonl`。
   逐行 JSON，取最后一次 `message.usage.input_tokens`（+`output_tokens`）即上下文体积。
   `cache_read_input_tokens` 是子集，**不要**再加一遍。

7. **内置压缩阈值**（product.json `tokenUsageThresholds.inputTokens`）：
   preMessage 0.5 / warning 0.6 / critical 0.7 / emergency 0.9。
   → **约 50% 就 pre-message 自动压缩**，原生到不了 80%。

8. **pre-message 压缩不受 `autoCompactEnabled` 控制**，也不读 settings；它读
   `session.meta.preMessageCompactPct`（ACP `session/set_config_option`）。
   桌面端 **Max Mode** 开关把它设成 `"0"` 关掉压缩，关掉开关设回 `""`（默认 0.5）。
   环境变量 `CODEBUDDY_PRE_MESSAGE_COMPACT_PCT` 也能覆盖（值 1-100）。

9. **PreCompact hook 不能做 handoff 触发器**：stdout 只进压缩指令
   (`hookContexts.preCompactInstructions`)；exit 2 只给用户看消息。

10. **能强制模型继续的只有 Stop hook**：`{"continue": false, "reason": "..."}`。
    **能注入新会话上下文的**：SessionStart hook 的 stdout 或
    `hookSpecificOutput.additionalContext`。
