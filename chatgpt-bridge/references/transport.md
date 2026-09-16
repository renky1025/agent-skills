# Transport: 复用本机 Chrome 登录态（通用层）

这一层与站点无关，任何"用户已登录、但无法用脚本直接驱动"的站点都可以复用。

## 一、先诊断，别急着搭

按顺序做这三步，能省掉一小时：

1. **有没有现成 CDP？**
   `curl -s -m 3 --noproxy '*' http://127.0.0.1:9222/json/version`
   没有监听 = 用户 Chrome 没开调试端口。注意 **Chrome 136+ 禁止对默认 profile 开
   `--remote-debugging-port`**，所以"让用户重启 Chrome 加个参数"这条路走不通。

2. **Apple Events 能不能用？**
   `osascript -e 'tell application "Finder" to get name of startup disk'`
   - 正常返回 → 直接用 AppleScript / UI 脚本驱动用户现成的窗口，最省事，不要用本 skill。
   - 报 `-10004 发生权限违例`（连 Finder 都报，沙箱内外一样）→ Apple Events 被 TCC / 宿主沙箱
     **全局**拒绝，别再重试，走 profile 副本方案。

3. **目标站点的登录态是不是 cookie 型？**
   复制 `Default/Cookies` 后用 sqlite 查
   `select host_key,name,length(encrypted_value) from cookies where host_key like '%<domain>%'`。
   有会话 cookie（如 `__Secure-next-auth.session-token*`）→ 副本方案可行。

## 二、为什么是"profile 副本 + 真实 Chrome 二进制"

- Cookie 用 OS 密钥库的密钥加密。macOS 上密钥在 Keychain 的 `Chrome Safe Storage` 项，
  其 ACL 只授权 Google Chrome 这个签名。
  用**真实 Chrome 二进制**读副本 → 静默解密，无弹窗。
  自己用 generic-password 去读密钥 → 触发 GUI 授权弹窗，且沙箱内多半直接失败。
- 副本只复制最小集合，不是整个 profile（整份几百 MB，而且运行中的 Chrome 会锁文件）：

  | 项 | 作用 |
  |---|---|
  | `Local State` | `os_crypt` 密钥材料，缺了 cookie 全解不开 |
  | `Default/Cookies` | 加密 cookie 本体（注意在当前 Chrome 里就在 `Default/` 下，不是 `Default/Network/`） |
  | `Default/Preferences` | 避免首启引导、保留基础设置 |
  | `Default/Local Storage` | 部分 SPA 把 token 放这里 |

  Linux: `~/.config/google-chrome`；Windows: `%LOCALAPPDATA%\Google\Chrome\User Data`。

## 三、启动参数为什么是这些

```
--user-data-dir=<副本>        必须，且绝不能指向用户真实 profile
--remote-debugging-port=9222
--remote-allow-origins=*      CDP WebSocket 握手需要
--no-sandbox                  必需：宿主沙箱拒绝 Chrome 自身沙箱初始化
--disable-gpu                 必需：否则 GPU 进程 exit_code=6 崩溃循环
--proxy-server=<url>          站点需要代理时；不需要就别加
--no-first-run --no-default-browser-check
```

三项最容易踩的：

1. **`--no-sandbox` 不是可选项。** 缺它日志会出现
   `sandbox initialization failed: Operation not permitted`，随后
   `Network service crashed` 反复刷屏，表现是"导航随机超时"——看起来像网络问题，其实是沙箱。
2. **必须剔除代理类环境变量。** Chrome 会读 `http_proxy`/`https_proxy`；沙箱注入的 broker 端口
   会把所有请求变成 `ERR_TUNNEL_CONNECTION_FAILED`。
3. **必须 `start_new_session=True`。** 否则实例和工具调用同进程组，调用被终止时一起被杀（`exit 137`）。

代理是否可用，**先用 curl 验证再交给 Chrome**：

```bash
curl -s -m 10 -x http://127.0.0.1:7890 -o /dev/null -w "%{http_code}\n" https://www.google.com/generate_204
```

Clash/mihomo 的 `mixed-port` 可能不出现在 `lsof` 输出里却实际可用 —— **以 curl 实测为准，不要以 lsof 判断**。
真实端口在 `<clash-verge 配置目录>/clash-verge.yaml` 的 `mixed-port`。`tun.enable: false`
意味着必须走系统代理/显式代理，直连被墙域名会超时。

## 四、CDP 客户端的三个硬约束

- 所有用作超时的 `setTimeout` 都要 `unref()`，否则事件循环被 hold 住，进程挂满超时才退出。
- `Page.loadEventFired` 对 **204 响应**和**纯 fragment 导航**不会触发。
  `nav: timeout` + `location.href` 正确 = 其实是成功的。`diag` 里 204 之后紧跟
  `net::ERR_ABORTED` 也是正常的。
- 导航不要放在被 await 的页面 `eval` 里（`location.href = ...`）：执行上下文被销毁，eval 永不返回。
  导航一律由 Node 侧 `Page.navigate` 发起。

## 五、排障速查

| 症状 | 看哪里 |
|---|---|
| `bridge.py up` 返回 `status: failed` | 输出里的 `detail` + `~/.workbuddy/tmp/chrome-bridge/chrome.log` |
| 找不到 Chrome / profile | 改 `bridge.py` 顶部 `CHROME_CANDIDATES` / `PROFILE_CANDIDATES` |
| CDP 连不上但 curl 能连 | 客户端代理环境变量没清干净 |
| 页面 403 / 验证码 | 是不是用了 headless；profile 里有没有有效的 `cf_clearance` |
| 站点显示未登录 | 用户当前 Chrome 里确实没登录，或 cookie 已过期；让用户手动登录后重跑 `up` |
| `missing_items` 非空 | 该平台 profile 布局不同，按缺的项补 `MINIMAL_ITEMS` |
