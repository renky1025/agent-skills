# 已知坑与失败模式（都已修好，改脚本时别改回去）

读取时机：`bridge.py up` 或 `chatgpt.mjs` 表现为超时、连不上、崩溃循环、答案取不回来时读。
正常运行不需要读本文件。

---

| 现象 | 根因 | 处理 |
|---|---|---|
| `ERR_TUNNEL_CONNECTION_FAILED` / 全部请求超时 | 沙箱注入的 `HTTP_PROXY/HTTPS_PROXY` 被 Chrome 采纳 | 启动子进程时剔除代理类环境变量 |
| 导航随机超时 + 日志 `Network service crashed` | 未加 `--no-sandbox`，Chrome 自身沙箱初始化失败导致网络服务崩溃循环 | 必须 `--no-sandbox --disable-gpu` |
| CDP `/json/version` 返回空 -> 客户端报 `expected value at line 1 column 1` | 本地请求也被代理兜走了 | 客户端加 `NO_PROXY=127.0.0.1,localhost` |
| 工具调用结束时浏览器一起消失（`exit 137`） | 实例与调用同进程组 | Python 侧 `start_new_session=True` |
| Cloudflare 403 + Turnstile | `--headless=new` 的 UA 与 profile 里 `cf_clearance` 绑定不符 | 用有头模式（本 skill 默认） |
| Node 脚本卡满超时才退出 | 用作超时的 `setTimeout` 未 `unref()` | 所有定时器 `unref()` |
| 按"轮次数增加"判断回答结束永远超时 | ChatGPT 对话 DOM 虚拟化，只挂载最近约 5 轮 | 用「输入框被清空 + stop 按钮出现后消失」，再以 API 校验 |
| `open`/`new` 后立刻读状态拿不到输入框 | SPA 异步 hydrate，固定 sleep 不够 | `waitForComposer()` 轮询等待 |
| 在 `eval` 里用 `location.href` 跳转导致该 eval 永不返回 | 导航销毁执行上下文 | 导航一律由 Node 侧 `Page.navigate` 发起 |

## 环境相关项的排障入口

代理、端口、Chrome 路径都是环境相关项。换机器先跑 `bridge.py up` 看返回的 JSON；失败时读
`~/.workbuddy/tmp/chrome-bridge/chrome.log`。通用层（CDP / profile 副本 / 代理 / AppleScript
诊断）的完整排障见 `transport.md`。
