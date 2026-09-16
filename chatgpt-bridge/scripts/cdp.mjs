// Low-level Chrome DevTools Protocol client. Node 18+ only (global fetch + WebSocket).
//
// Importable library:
//   import { connect, evaluate, navigate, listTargets } from "./cdp.mjs";
// CLI (for ad-hoc debugging):
//   node cdp.mjs targets
//   node cdp.mjs nav <url> [timeoutMs]
//   node cdp.mjs diag <url> [timeoutMs]
//   node cdp.mjs eval <js-expression>
//   node cdp.mjs eval-file <path>
import { readFileSync } from "node:fs";

export const PORT = Number(process.env.CDP_PORT || 9222);

export function unrefTimer(t) {
  // Every timeout must be unref()-ed. A ref'd timer keeps the Node event loop
  // alive for the full timeout, so the process hangs and the tool call is killed.
  if (t && typeof t.unref === "function") t.unref();
  return t;
}

export async function listTargets(port = PORT) {
  const r = await fetch(`http://127.0.0.1:${port}/json/list`);
  return await r.json();
}

export class Session {
  constructor(ws) {
    this.ws = ws;
    this.id = 0;
    this.pending = new Map();
    this.handlers = new Map();
    this.events = [];
    ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id !== undefined && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(JSON.stringify(msg.error)));
        else resolve(msg.result);
        return;
      }
      this.events.push(msg);
      for (const h of this.handlers.get(msg.method) || []) h(msg.params);
    });
  }
  on(method, fn) {
    if (!this.handlers.has(method)) this.handlers.set(method, []);
    this.handlers.get(method).push(fn);
  }
  send(method, params = {}, timeoutMs = 120000) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
      unrefTimer(setTimeout(() => {
        if (this.pending.has(id)) {
          this.pending.delete(id);
          reject(new Error(`timeout: ${method}`));
        }
      }, timeoutMs));
    });
  }
  close() {
    try { this.ws.close(); } catch {}
  }
}

export async function connect({ port = PORT, type = "page", match } = {}) {
  const targets = await listTargets(port);
  let pages = targets.filter((t) => t.type === type);
  if (match) pages = pages.filter((t) => t.url.includes(match));
  if (!pages.length) throw new Error(`no ${type} target on port ${port}`);
  const ws = new WebSocket(pages[0].webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    ws.addEventListener("open", resolve, { once: true });
    ws.addEventListener("error", (e) => reject(new Error("ws error: " + e.message)), { once: true });
  });
  const s = new Session(ws);
  await s.send("Page.enable");
  await s.send("Runtime.enable");
  return s;
}

export async function evaluate(s, expression) {
  const res = await s.send("Runtime.evaluate", {
    expression, awaitPromise: true, returnByValue: true, timeout: 110000,
  });
  if (res.exceptionDetails) {
    throw new Error("evaluate failed: " + JSON.stringify(res.exceptionDetails).slice(0, 500));
  }
  return res.result.value;
}

export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export async function navigate(s, url, timeoutMs = 60000) {
  // No load event fires for 204 responses or fragment-only navigation, so
  // "timeout" is not proof of failure - always re-read location.href.
  const done = new Promise((resolve) => s.on("Page.loadEventFired", () => resolve("load")));
  await s.send("Page.navigate", { url });
  return await Promise.race([
    done.then(() => "load"),
    new Promise((r) => unrefTimer(setTimeout(() => r("timeout"), timeoutMs))),
  ]);
}

// ---------------------------------------------------------------- CLI --------
if (import.meta.url === `file://${process.argv[1]}`) {
  const [cmd, ...rest] = process.argv.slice(2);
  const s = await connect();
  try {
    if (cmd === "nav") {
      console.log("nav:", await navigate(s, rest[0], rest[1] ? Number(rest[1]) : 60000));
      console.log("url:", await evaluate(s, "location.href"));
    } else if (cmd === "eval") {
      console.log(JSON.stringify(await evaluate(s, rest.join(" "))));
    } else if (cmd === "eval-file") {
      console.log(JSON.stringify(await evaluate(s, readFileSync(rest[0], "utf8"))));
    } else if (cmd === "diag") {
      const events = [];
      s.on("Network.requestWillBeSent", (p) => events.push(["REQ", p.request.url.slice(0, 100)]));
      s.on("Network.responseReceived", (p) => events.push(["RES", p.response.status, p.response.url.slice(0, 100)]));
      s.on("Network.loadingFailed", (p) => events.push(["FAIL", p.errorText, p.blockedReason || ""]));
      await s.send("Network.enable");
      console.log("nav:", await navigate(s, rest[0], rest[1] ? Number(rest[1]) : 30000));
      for (const e of events) console.log(e.join(" | "));
      console.log("url:", await evaluate(s, "location.href"));
    } else if (cmd === "targets") {
      for (const t of await listTargets()) console.log(t.type, t.url.slice(0, 110));
    } else {
      console.error("unknown command:", cmd);
    }
  } finally {
    s.close();
  }
}
