# sub2api 架构考察报告：多 Provider 支持与 SDK 选型

> 本文件是一份真实产出的分析报告，保留自本 Skill 原 `output/` 目录，用作分析深度与证据引用方式的  
> 参照。默认交付模板见 `SKILL.md`。
>
> 考察目的：sub2api 如何做到 Claude / OpenAI / Gemini / Grok 统一接入？是否依赖官方 SDK？  
> 结论先行：**不使用任何 LLM 官方 SDK，纯手写协议转换层 + 通用 HTTP 客户端直连各家端点**。

## 这是什么

Sub2API（Wei-Shaw/sub2api，Go，36.1k stars）——一站式开源 AI API 中转服务：把 Claude、OpenAI、Gemini、Grok 等订阅/账号统一接入，对外以 OpenAI 兼容协议（`/v1/chat/completions`、`/v1/responses`）和 Anthropic 协议（`/v1/messages`）提供转发，支持拼车共享、渠道管理、计费监控。

## 它是怎么做到「各种 provider 都支持」的（核心）

### 1. 技术栈：零 LLM SDK，一个通用 HTTP 客户端

`backend/go.mod` 的全部依赖中，**没有任何官方 LLM SDK**：

- 没有 `github.com/openai/openai-go`
- 没有 `github.com/anthropics/anthropic-sdk-go`
- 没有 `github.com/google/generative-ai-go`
- 没有 Grok / 其他厂商 SDK

HTTP 层仅用一个通用 Go HTTP 客户端：**`github.com/imroc/req/v3`**（相当于本项目里 urllib.request / aiohttp 的角色）。其余依赖是支付（stripe/wechatpay/alipay）、云厂商（aws/tencent/alibabacloud）、存储与监控，与模型调用无关。

### 2. 核心：`apicompat` 协议兼容层（双向手写转换器）

`backend/internal/pkg/apicompat/` 是灵魂，全部是**手写 struct↔struct 转换函数**，每条都有配套测试：

| 文件                                                           | 职责                                                                                                                                   |
| ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------ |
| `responses_to_anthropic.go` + `_request.go` / `_response.go` | OpenAI Responses API → Anthropic Messages（请求/响应双向）                                                                                   |
| `anthropic_to_responses.go` + `_response.go`                 | Anthropic → OpenAI Responses                                                                                                         |
| `chatcompletions_anthropic_bridge.go`                        | **Anthropic Messages ↔ Chat Completions 直连桥**（跳过 Responses 中间态）                                                                      |
| 配套测试                                                         | `responses_to_anthropic_parallel_tool_test.go`、`_tools_test.go`、`_tool_pairing_test.go`、`chatcompletions_anthropic_bridge_test.go` 等 |

`chatcompletions_anthropic_bridge.go` 头部注释说明了设计动机：

> "This file implements a DIRECT bridge between Anthropic Messages and OpenAI  
> Chat Completions, skipping the Responses API intermediate representation."  
> 老路径 Anthropic→Responses→ChatCompletions 会让**每个流式 token 过两套状态机**；  
> 对只讲 `/v1/chat/completions` 的第三方上游（force-chat 渠道）这是纯开销，所以做直连桥，双向各只做一次转换。

转换内容（从代码可见的细节）：

- `AnthropicToChatCompletionsRequest(req *AnthropicRequest) (*ChatCompletionsRequest, error)`：请求结构体转换
- **reasoning model 特判**：gpt-5.x 拒绝 temperature/top_p → `isReasoningModel(req.Model)` 时剔除
- `MaxTokens` → `MaxCompletionTokens`（新版 OpenAI 字段）换算 + 下限钳制（`minMaxOutputTokens`）
- 复用 Responses 桥的辅助函数（图片转 dataURI、文本块提取、tool_use 输入清洗、系统内容解析等），保证两套转换语义一致

### 3. 其余各家

- `pkg/gemini/`、`pkg/geminicli/`：Gemini 原生协议与 CLI 会话（含 OAuth、drive client）
- `pkg/antigravity/`：Google Antigravity 服务适配，`request_transformer.go` / `response_transformer.go` / `stream_transformer.go`
- `pkg/anthropicfp/`：Anthropic 指纹（风控对抗）

## 对本项目（conductor / agent-starter）的启示

| 维度            | sub2api 做法                                               | 本项目现状                                                         | 差异                                           |
| ------------- | -------------------------------------------------------- | ------------------------------------------------------------- | -------------------------------------------- |
| LLM 调用方式      | 通用 HTTP 客户端（req/v3）直连，**零官方 SDK**                        | urllib.request + aiohttp 直连，**零官方 SDK**                       | **一致**                                       |
| 多 provider 支持 | 手写双向转换器，**以 OpenAI 格式为对外中枢**，Anthropic/Gemini 在边界转换      | `OpenAIAdapter`（标准）+ `AnthropicAdapter`（原生协议，未实现 tool_use 解析） | 本项目 Anthropic 侧**只做了单向简化**，缺 tool_use/流式事件转换 |
| 转换正确性保障       | 每个转换器配 `_test.go`（parallel tool / tool pairing / stream） | 测试集中在 `tests/test_runtime.py`（重放、XML 解析）                      | 本项目缺「协议转换」专项测试                               |
| 传输层细节         | 流式直连桥避免双状态机；reasoning model 参数特判                         | 已做直连优先回退代理、SSE 变体兼容、403/429 退避                                | 方向一致                                         |

## 结论

1. **sub2api 与当前项目的路线一致：直接 HTTP request、不用官方 SDK。** 中转站/多 provider 场景下，官方 SDK 绑定单一协议，反而无法做格式互转——这正是 sub2api 选择手写 `apicompat` 转换层的原因。
2. sub2api 的「统一」体现在**对外协议以 OpenAI 为中枢，各家协议在边界转换**；本项目目前是「OpenAI 系全兼容 + Anthropic 原生简化实现」，若未来要支持 Claude 工具调用（tool_use）或流式事件转换，可参照 `apicompat` 的双向转换器 + 专项测试模式补齐。
3. 若要「统一 httpx 依赖」，参考 sub2api 的做法是**收敛为单一通用 HTTP 客户端**（他们全项目只用 req/v3）；本项目现为 urllib.request（同步）+ aiohttp（异步）双栈，httpx 声明但未使用——取舍见主回答。

> 数据来源：GitHub API（stars/目录树）、`backend/go.mod`、`backend/internal/pkg/apicompat/chatcompletions_anthropic_bridge.go`、`README_CN.md`，经本地 HTTP 代理抓取（2026-08-07）。
