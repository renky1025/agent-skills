# Handoff hook 实现细节

读取时机：要写或修改 `handoff-trigger.mjs` / `handoff-resume.mjs` / `run-hook.sh` 时读。
只注册已有脚本不需要读本文件。

---

三个文件放 `~/.workbuddy/hooks/`。

## handoff-trigger.mjs（Stop 事件）

算 `input_tokens / window`，>= threshold 就输出 `continue:false` + 写 handoff 的指令。

必须做两件防死循环：

- `stop_hook_active===true` 直接 return；
- 每 session 只触发一次（`state/<sid>.fired`）。

## handoff-resume.mjs（SessionStart 事件）

注入本项目最新未被消费的 handoff，注入后写 `<file>.consumed` 保证只注入一次。
`source==="compact"` 时跳过。

## run-hook.sh

解析 node 绝对路径（managed -> homebrew -> PATH），找不到也 `exit 0`。
**所有 hook 脚本异常都要 `exit 0`**，否则会卡住对话。

## handoff 目录命名

按 `sha1(cwd).slice(0,12)` 分项目，别依赖 app 的 cwd-slug（不同版本大小写规则不一致）。

## 阈值配置

阈值可通过 `handoff.config.json` 调；`contextWindow` 留 null 时按以下顺序兜底：

1. `settings.autoCompactWindow`
2. `CODEBUDDY_AUTO_COMPACT_WINDOW`
3. `200000`
