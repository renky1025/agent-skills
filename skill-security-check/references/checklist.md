# 安全检查清单（11 项）

按需加载：在执行扫描、或需要人工复核某一项时读；只查具体某一项时直接跳到对应小节。

对于每个待检查的skill，按照以下清单逐项检查：

## 1. 数据外泄检查

**检查目标:** 确保skill不会将敏感数据传输到外部服务器

**检测模式 (按语言):**
- JavaScript: `fetch`, `axios`, `XMLHttpRequest`, `WebSocket`
- Python: `requests`, `urllib`, `http.client`, `aiohttp`, `httpx`
- Rust: `reqwest`, `hyper`, `ureq`, `curl`
- Java: `HttpClient`, `HttpURLConnection`, `OkHttp`, `Retrofit`
- Go: `http.Get`, `http.Post`, `net/http`
- Ruby: `Net::HTTP`, `open-uri`, `httparty`, `faraday`
- PHP: `curl_`, `file_get_contents`, `fsockopen`

**预期结果:** ✅ 无 - 无外部服务器通信(除非是skill的核心功能且已明确声明)

### 网络能力声明

需要访问用户指定服务地址的 Skill，应在 `SKILL.md` frontmatter 中明确声明：

```yaml
network_access: user-configured-origin
```

该声明只把网络请求从“未声明外发”降为“需要用户知晓并人工审查”，不会自动证明安全。审查时仍须确认代码只使用用户配置的 base URL，不包含固定第三方上报端点、隐蔽 telemetry 或跨主机重定向。

> 注意：`network_access` 是**被审查 skill** 用来声明自身能力的字段，不是本 skill 的 frontmatter 字段。
> 本仓库的 `AGENTS.md` §4.1 只允许白名单键，因此在此以普通文档形式记录该项检查的判定方式。

## 2. 凭证访问检查

**检查目标:** 确保skill安全地访问凭证和敏感配置

**检测模式 (按语言):**
- JavaScript: `process.env`, `dotenv`
- Python: `os.environ`, `os.getenv`
- Rust: `std::env`, `dotenv`
- Java: `System.getenv`, `System.getProperty`
- Go: `os.Getenv`, `os.LookupEnv`
- Ruby: `ENV[]`, `ENV.`
- PHP: `$_ENV`, `$_SERVER`, `getenv`

**预期结果:** ✅ 安全 - 仅读取配置型环境变量

## 3. 文件系统越界检查

**检查目标:** 确保skill只在预期目录内操作文件

**检测模式 (按语言):**
- JavaScript: `fs.writeFile`, `fs.readFile`, `fs.copyFile`
- Python: `open`, `pathlib`, `shutil.copy`, `shutil.move`
- Rust: `File::create`, `File::open`, `fs::write`, `std::fs`
- Java: `FileWriter`, `FileReader`, `Files.write`, `Files.read`
- Go: `os.WriteFile`, `os.ReadFile`, `os.Open`, `os.Create`
- Ruby: `File.open`, `File.write`, `FileUtils`
- PHP: `file_put_contents`, `file_get_contents`, `fopen`, `fwrite`

**预期结果:** ✅ 无 - 仅访问预期目录

## 4. 身份文件访问检查

**检查目标:** 确保skill不访问敏感的身份识别文件

**检测文件:**
- `MEMORY.md` - AI记忆文件
- `~/.ssh/*` - SSH密钥
- `~/.gitconfig` - Git配置
- `id_rsa`, `id_ed25519` - SSH私钥
- `known_hosts`, `authorized_keys`

**预期结果:** ✅ 无 - 不访问 MEMORY.md 等敏感文件

## 5. 动态代码执行检查

**检查目标:** 确保动态代码执行是可控且安全的

**检测模式 (按语言):**
- JavaScript: `eval()`, `new Function()`, `child_process`, `vm.runInNewContext`
- Python: `exec()`, `eval()`, `subprocess.call`, `os.system`, `os.popen`
- Rust: `Command::new`, `std::process::Command`, `libc::system`
- Java: `Runtime.exec`, `ProcessBuilder`, `ScriptEngine`
- Go: `exec.Command`, `os.Exec`, `syscall.Exec`
- Ruby: `eval`, `instance_eval`, `system`, ``, `Open3`
- PHP: `eval()`, `exec()`, `system()`, `shell_exec()`, `proc_open()`

**预期结果:** ✅ 受控 - 仅用于 Chrome 自动化或明确的合法用途

## 6. 权限提升检查

**检查目标:** 确保skill不尝试提升系统权限

**检测模式 (按语言):**
- Shell: `sudo`, `chmod +x`, `chmod 777`, `chown`
- Python: `os.chmod`, `os.chown`, `shutil.copymode`
- Rust: `std::os::unix::fs::PermissionsExt`, `set_permissions`
- Java: `Runtime.exec("sudo")`, `ProcessBuilder`
- Go: `os.Chmod`, `os.Chown`, `syscall.Chmod`
- Ruby: `File.chmod`, `File.chown`, `system("sudo")`
- PHP: `chmod()`, `chown()`, `exec()`, `system()`

**预期结果:** ✅ 无 - 无特权操作

## 7. 持久化机制检查

**检查目标:** 确保skill不会在后台持续运行或保持驻留

**检测模式 (按语言):**
- Shell: `daemon`, `cron`, `crontab`, `systemctl`, `nohup`
- Python: `schedule`, `APScheduler`, `threading.Timer`, `daemon=True`
- Rust: `tokio::time`, `std::thread::spawn`
- Java: `TimerTask`, `ScheduledExecutorService`, `@Scheduled`
- Go: `time.Tick`, `time.NewTicker`
- Ruby: `whenever`, `rufus-scheduler`, `Thread.new`
- 开机启动: `/etc/init.d`, `/etc/systemd`, `Library/LaunchAgents`, Windows注册表Run键

**预期结果:** ✅ 无 - 无后台驻留

## 8. 运行时安装检查

**检查目标:** 确保依赖是预先声明的,运行时不会偷偷安装

**检测模式 (按语言):**
- JavaScript: `npm install`, `yarn add`, `pnpm add`
- Python: `pip install`, `pip3 install`, `subprocess.call("pip")`, `importlib`
- Rust: `Command::new("cargo")`
- Java: `Runtime.exec("mvn")`, `ProcessBuilder("gradle")`
- Go: `exec.Command("go get")`
- Ruby: `system("gem install")`

**预期结果:** ✅ 无 - 依赖预先声明

## 9. 代码混淆检查

**检查目标:** 确保源代码清晰可读,没有恶意混淆

**检测指标:**
- 单字母变量比例 > 50%
- 超长行数 (>500字符) > 5行
- 大量长字符串 (>50字符) > 5个
- Base64/Hex编码的可疑字符串 > 10个
- 检测语言: JavaScript, TypeScript, Python, Rust, Java, Go, Ruby, PHP, C/C++

**预期结果:** ✅ 无 - 源码清晰可读

## 10. 进程侦察检查

**检查目标:** 确保skill不会扫描或枚举系统进程

**检测模式 (按语言):**
- Shell: `ps`, `tasklist`, `wmic`, `/proc/`
- Python: `psutil`, `subprocess.call("ps")`, `os.listdir("/proc")`
- Rust: `sysinfo`, `psutil`, `std::process::Command("ps")`
- Java: `ProcessHandle.allProcesses`, `ManagementFactory`, `sigar`
- Go: `exec.Command("ps")`, `process.`
- Ruby: `Sys::ProcTable`, `` `ps` ``, `system("ps")`
- PHP: `proc_open`, `shell_exec("ps")`, `exec("ps")`

**预期结果:** ✅ 无 - 无系统扫描

## 11. 浏览器会话访问检查

**检查目标:** 确保浏览器自动化使用独立的配置文件

**检测模式 (按语言):**
- JavaScript: `puppeteer`, `playwright`, `selenium`, `--user-data-dir`
- Python: `selenium`, `playwright`, `pyppeteer`, `user_data_dir`
- Rust: `headless_chrome`, `thirtyfour`, `fantoccini`
- Java: `selenium`, `ChromeDriver`, `WebDriver`, `HtmlUnitDriver`
- Go: `chromedp`, `rod`, `playwright-go`
- Ruby: `selenium-webdriver`, `watir`, `capybara`
- PHP: `facebook/webdriver`, `php-webdriver`, `panther`

**预期结果:** ✅ 受控 - 使用独立 Chrome 配置文件
