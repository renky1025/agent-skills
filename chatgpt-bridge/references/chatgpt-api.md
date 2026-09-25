# ChatGPT 侧：接口、选择器与校验

所有请求都在**页面上下文**里以同源 `fetch` 发出，带上页面自己的 cookie 和
`Authorization: Bearer <accessToken>`。token 从 `/api/auth/session` 取，脚本里缓存复用。

## 一、已验证的接口（实测确认，不是猜测）

| 用途 | 方法与路径 | 备注 |
|---|---|---|
| 取 token | `GET /api/auth/session` | 返回 `accessToken` / `user.email` / `account.planType` |
| 当前用户 | `GET /backend-api/me` | |
| 会话列表 | `GET /backend-api/conversations?offset=0&limit=N&order=updated` | item 字段：`id` `title` `create_time` `update_time` `snippet` |
| **关键字检索** | `GET /backend-api/conversations/search?query=<kw>` | **参数名是 `query`，不是 `q`**；传 `q` 会 422 |
| 会话详情 | `GET /backend-api/conversation/<id>` | 返回 `mapping` 消息树 + `current_node` + `title` |

要求 authed：**不带 Bearer token 的 search 返回 401**（cookie 不够），务必带上。

### search 响应形状

```json
{ "items": [ { "conversation_id": "...", "title": "...", "update_time": 1789530235.02,
               "is_archived": false, "current_node_id": "...",
               "payload": { "kind": "message", "message_id": "...",
                            "snippet": "<命中消息的完整 markdown>" } } ] }
```

- 检索是**语义**的：搜"读取节点坐标"可能返回标题完全不相干的对话。
  **用 `snippet` 判断是否命中目标话题，不要只看 `title`。**
- 一次通常返回 30 条（服务端上限），脚本用 `--limit` 截断展示。

### 会话详情的消息树

```
mapping[nodeId] = { id, message, parent, children }
message = { id, author: { role }, content: { content_type, parts }, create_time, ... }
```

- 从 `current_node` 沿 `parent` 上溯到根，反转即当前分支的线性顺序。
- `content.content_type` 需过滤：只保留 `text`；
  `thoughts` / `reasoning_recap` 的 `parts` 为 null（那是思维链，不是答案）。
- `author.role` 需过滤：只留 `user` / `assistant`；`tool`、`system` 不要混进对话正文。
- `parts` 里可能是字符串，也可能是 `{ text }` 对象，两种都要取。
- **parts 里就是原始 markdown**（含表格、代码块），比抓 DOM 的 `innerText` 保真得多。

## 二、发送必须走 UI

官方发送接口要 proof-of-work / sentinel token，由页面 JS 计算。脚本不去复刻它，
而是驱动输入框。chatgpt.com 上稳定的锚点：

| 元素 | 选择器 |
|---|---|
| 输入框 | `#prompt-textarea`（`div.ProseMirror[contenteditable=true]`） |
| 发送 | `button[data-testid="send-button"]`（禁用时为 `disabled`） |
| 生成中 | `button[data-testid="stop-button"]`（存在 = 正在流式输出） |
| 轮次 | `[data-testid^="conversation-turn"]` |
| 角色 | `[data-message-author-role="user|assistant"]` |

发送序列：`focus()` → `Input.insertText`（整串插入，中文正常；不要逐键模拟）→
校验 `innerText` → 点发送按钮；按钮不存在时才退回 `Input.dispatchKeyEvent` Enter。

发送前若输入框里有残留文本，先清空，避免把两段问题拼在一起发出去。

## 三、完成判定：不要数轮次

**ChatGPT 对话 DOM 是虚拟化的，只挂载最近约 5 轮。**
按"轮次数从 N 涨到 N+1"判断完成，会永远等不到 —— 前面已经踩过这个坑，
整轮流程白跑 5 分钟超时，而答案其实早就生成了。

正确做法（脚本已实现）：

1. 记录 `stop-button` 是否**出现过**（`sawStop`）——它存在过才说明确实开始生成；
2. 等它消失，且输入框被清空（说明消息已提交）；
3. 连续 2 次采样状态一致；
4. **最后用 API 复查**：拉会话详情线性化，取「最后一条 user 消息」。它必须等于本次发送的问题，
   之后的第一条 assistant 消息才是答案。

第 4 步是关键：它是唯一能证明"读到的是本次问答"的硬校验，脚本把它暴露为
`matchedLastUserMessage`，并要求 `ok = answer && matched` 同时成立。

## 四、读取保真度

`content.parts` 里保留原始 markdown。对比：

- DOM `innerText`：表格被压成一列散行，需自己写 `tableToMarkdown` 补救，且受虚拟化影响；
- API `parts`：表格、代码块、引用块原样保留。

所以**优先 API 读**。仅在 API 读不到（`ok: false`）时才用 DOM 兜底，此时结果里会带
`domFallback: { role, chars }` 作为提示。

## 五、已知边界

- 免费账号（`planType: "free"`）配额有限，别把本 skill 当批量爬虫用。
- 答案里可能出现 `cite` 标记（如 `turn0search0`）——那是联网检索的来源锚点，
  保留即可，不要当成正文噪音删掉。
- 检索返回的 `snippet` 是 markdown 原文，含 `>` `#` `**` 等符号，展示时可压缩空白，
  但**不要**改写内容后再声称是原文。

## 六、`ask` 的返回形状

`ask` 同时把结果写入 `--out` 指定的 JSON：

```json
{ "ok": true, "matchedLastUserMessage": true, "conversationId": "...",
  "title": "...", "url": "https://chatgpt.com/c/...", "answerChars": 2353,
  "answer": "<完整 markdown>", "transcriptTurns": ["user","assistant"] }
```

- `ok = answer && matched`；`matchedLastUserMessage` 的含义见第三节。
- 仅当 `ok: false` 才降级到 DOM 兜底，此时结果里会带 `domFallback: { role, chars }`。
