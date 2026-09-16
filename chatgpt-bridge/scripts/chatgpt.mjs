// ChatGPT operations over the CDP bridge. Node 18+ only.
//
// Reads go through ChatGPT's own backend-api (markdown-faithful, immune to the
// virtualized conversation DOM). Only *sending* goes through the UI, because the
// official endpoint requires proof-of-work / sentinel tokens the page computes.
//
// Usage:
//   node chatgpt.mjs status
//   node chatgpt.mjs new
//   node chatgpt.mjs open <conversationId|url>
//   node chatgpt.mjs ask "<text>" [--new] [--in <id>] [--out FILE] [--timeout MS]
//   node chatgpt.mjs read [<conversationId>] [--out FILE]
//   node chatgpt.mjs list [--limit N] [--out FILE]
//   node chatgpt.mjs search "<keyword>" [--limit N] [--out FILE]
//   node chatgpt.mjs api <path>            # raw authed GET, for debugging
import { writeFileSync } from "node:fs";
import { connect, evaluate, navigate, sleep, listTargets } from "./cdp.mjs";

const ORIGIN = "https://chatgpt.com";

// ## helpers injected into the page ############################################

const HELPERS = `
  window.__bridgeAuth = async () => {
    if (window.__bridgeToken) return window.__bridgeToken;
    const r = await fetch("/api/auth/session", { credentials: "include" });
    const j = await r.json();
    if (!j.accessToken) throw new Error("not logged in: no accessToken in /api/auth/session");
    window.__bridgeToken = j.accessToken;
    return j.accessToken;
  };
  window.__bridgeGet = async (path) => {
    const t = await window.__bridgeAuth();
    const r = await fetch(path, { headers: { Authorization: "Bearer " + t }, credentials: "include" });
    const txt = await r.text();
    if (!r.ok) throw new Error("HTTP " + r.status + " " + path + " :: " + txt.slice(0, 200));
    return txt;
  };
  // Linearize the message tree along the current branch and keep only real
  // messages. content_type thoughts / reasoning_recap have no text parts.
  window.__bridgeTranscript = async (cid) => {
    const j = JSON.parse(await window.__bridgeGet("/backend-api/conversation/" + cid));
    const map = j.mapping || {};
    const chain = [];
    const seen = new Set();
    let cur = j.current_node;
    while (cur && map[cur] && !seen.has(cur)) { seen.add(cur); chain.push(cur); cur = map[cur].parent; }
    chain.reverse();
    const items = [];
    for (const id of chain) {
      const msg = (map[id] || {}).message;
      if (!msg || !msg.author) continue;
      const role = msg.author.role;
      if (role !== "user" && role !== "assistant") continue;
      const parts = (msg.content && msg.content.parts) || [];
      const text = parts
        .map((p) => (typeof p === "string" ? p : (p && p.text) || ""))
        .join("")
        .trim();
      if (!text) continue;
      items.push({ id: msg.id || id, role, text, create_time: msg.create_time || null });
    }
    return { conversationId: j.conversation_id || cid, title: j.title, items };
  };
`;

const READ_STATE = `(() => {
  const composer = document.querySelector('#prompt-textarea') ||
                   document.querySelector('div[contenteditable="true"]');
  const m = location.pathname.match(/\\/c\\/([0-9a-f-]{36})/i);
  return JSON.stringify({
    url: location.href,
    title: document.title,
    conversationId: m ? m[1] : null,
    composerFound: !!composer,
    composerText: composer ? (composer.innerText || "").trim() : null,
    streaming: !!document.querySelector('[data-testid="stop-button"]'),
    loggedIn: !document.querySelector('[data-testid="login-button"]'),
  });
})()`;

const ASK_DOM = `(async () => {
  ${HELPERS}
  const composer = document.querySelector('#prompt-textarea') ||
                   document.querySelector('div[contenteditable="true"]');
  if (!composer) return JSON.stringify({ ok: false, error: "composer not found" });
  composer.focus();
  await new Promise(r => setTimeout(r, 200));
  return JSON.stringify({ ok: true, existing: (composer.innerText || "").trim() });
})()`;

// ## CLI plumbing ##############################################################

function parseArgs(argv) {
  const flags = {};
  const pos = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const key = a.slice(2);
      const takesValue = ["out", "timeout", "limit", "in"].includes(key);
      if (takesValue) flags[key] = argv[++i];
      else flags[key] = true;
    } else pos.push(a);
  }
  return { flags, pos };
}

function emit(obj, outFile, summaryLines) {
  const json = JSON.stringify(obj, null, 2);
  if (outFile) {
    writeFileSync(outFile, json);
    console.log((summaryLines || []).join("\n"));
    console.log("saved: " + outFile);
  } else {
    console.log(json);
  }
}

const section = (t) => "\n" + "=".repeat(60) + "\n" + t + "\n" + "=".repeat(60);

// The SPA hydrates asynchronously; a fixed sleep is not enough after navigation.
async function waitForComposer(s, timeoutMs = 25000) {
  const deadline = Date.now() + timeoutMs;
  let last = null;
  while (Date.now() < deadline) {
    try {
      await evaluate(s, HELPERS);
      last = JSON.parse(await evaluate(s, READ_STATE));
      if (last.composerFound && last.loggedIn) return last;
    } catch { /* context mid-navigation */ }
    await sleep(700);
  }
  return last;
}

// ## commands #################################################################

async function cmdStatus(s) {
  await evaluate(s, HELPERS);
  const st = JSON.parse(await evaluate(s, READ_STATE));
  console.log(JSON.stringify(st, null, 2));
}

async function cmdNew(s) {
  await navigate(s, ORIGIN + "/", 30000);
  const st = await waitForComposer(s);
  console.log(JSON.stringify({ ...(st || {}), isNewChat: !(st && st.conversationId) }, null, 2));
}

async function cmdOpen(s, target) {
  const url = target.startsWith("http") ? target : `${ORIGIN}/c/${target}`;
  await navigate(s, url, 30000);
  const st = await waitForComposer(s);
  console.log(JSON.stringify(st || { error: "page did not become ready" }, null, 2));
}

async function cmdRead(s, cid, flags) {
  await evaluate(s, HELPERS);
  let id = cid;
  if (!id) {
    const st = JSON.parse(await evaluate(s, READ_STATE));
    id = st.conversationId;
  }
  if (!id) throw new Error("no conversation id: pass one or open a conversation first");
  const t = JSON.parse(await evaluate(
    s, `(async () => { ${HELPERS} return JSON.stringify(await window.__bridgeTranscript(${JSON.stringify(id)})); })()`
  ));
  const lines = [`# ${t.title}`, `conversationId: ${t.conversationId}`,
                 `messages: ${t.items.length}`];
  for (const it of t.items) {
    lines.push(section(`${it.role.toUpperCase()} (${it.text.length} chars)`), it.text);
  }
  emit(t, flags.out, [`title: ${t.title}`, `conversationId: ${t.conversationId}`,
                      `messages: ${t.items.length}`,
                      `roles: ${t.items.map((i) => i.role).join(",")}`]);
  if (flags.out) writeFileSync(flags.out.replace(/\.json$/, "") + ".md", lines.join("\n"));
}

async function cmdList(s, flags) {
  await evaluate(s, HELPERS);
  const limit = Number(flags.limit || 20);
  const j = JSON.parse(await evaluate(s,
    `(async () => { ${HELPERS} return await window.__bridgeGet("/backend-api/conversations?offset=0&limit=${limit}&order=updated"); })()`));
  const items = (j.items || []).map((c) => ({
    id: c.id, title: c.title, update_time: c.update_time, snippet: c.snippet || null,
  }));
  emit({ count: items.length, items }, flags.out,
       items.map((c) => `${c.id}  ${c.title}`));
}

async function cmdSearch(s, kw, flags) {
  await evaluate(s, HELPERS);
  const limit = Number(flags.limit || 20);
  const j = JSON.parse(await evaluate(s,
    `(async () => { ${HELPERS} return await window.__bridgeGet("/backend-api/conversations/search?query=${encodeURIComponent(kw)}"); })()`));
  const all = j.items || [];
  const items = all.map((h) => ({
    conversationId: h.conversation_id,
    title: h.title,
    update_time: h.update_time,
    messageId: h.payload ? h.payload.message_id : null,
    snippet: h.payload ? h.payload.snippet : null,
  })).slice(0, limit);
  emit({ keyword: kw, matched: all.length, returned: items.length, items }, flags.out,
       items.map((h) => `${h.conversationId}  ${h.title}  :: ${(h.snippet || "").replace(/\s+/g, " ").slice(0, 90)}`));
}

async function cmdApi(s, path) {
  await evaluate(s, HELPERS);
  const txt = await evaluate(s,
    `(async () => { ${HELPERS} return await window.__bridgeGet(${JSON.stringify(path)}); })()`);
  console.log(typeof txt === "string" ? txt.slice(0, 4000) : JSON.stringify(txt).slice(0, 4000));
}

async function cmdAsk(s, question, flags) {
  const timeout = Number(flags.timeout || 300000);
  await evaluate(s, HELPERS);

  if (flags.in) {
    await navigate(s, `${ORIGIN}/c/${flags.in}`, 30000);
    await waitForComposer(s);
  } else if (flags.new) {
    // Navigate from Node, never via location.href inside an awaited eval:
    // the navigation destroys the execution context and the eval never returns.
    await navigate(s, `${ORIGIN}/`, 30000);
    await waitForComposer(s);
  }

  const st0 = JSON.parse(await evaluate(s, READ_STATE));
  if (st0.streaming) throw new Error("a response is already streaming");
  if (!st0.composerFound) throw new Error("composer never appeared; page not ready");

  const prep = JSON.parse(await evaluate(s, ASK_DOM));
  if (!prep.ok) throw new Error(prep.error);
  if (prep.existing) {
    // clear leftovers so we never send a mix of two prompts
    await evaluate(s, `(() => {
      const c = document.querySelector('#prompt-textarea') || document.querySelector('div[contenteditable="true"]');
      c.focus(); c.innerHTML = '<p><br></p>'; return 'cleared';
    })()`);
    await sleep(300);
  }

  await evaluate(s, HELPERS);
  await s.send("Input.insertText", { text: question });
  await sleep(900);

  const typed = JSON.parse(await evaluate(s, READ_STATE)).composerText || "";
  if (typed.trim() !== question.trim()) {
    console.error(`WARN: composer holds ${JSON.stringify(typed.slice(0, 80))} instead of the question`);
  }

  const clicked = await evaluate(s, `(() => {
    const b = document.querySelector('[data-testid="send-button"]');
    if (b && !b.disabled) { b.click(); return 'clicked'; }
    return b ? 'disabled' : 'absent';
  })()`);
  if (clicked !== "clicked") {
    for (const type of ["keyDown", "keyUp"]) {
      await s.send("Input.dispatchKeyEvent", {
        type, key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13,
      });
    }
  }

  // Wait for completion. The conversation DOM is virtualized, so DOM turn counts
  // are useless; use stop-button lifetime + empty composer, then confirm via API.
  let sawStop = false, emptyComposer = false, lastKey = "", stable = 0, done = false;
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    await sleep(2500);
    let st;
    try { st = JSON.parse(await evaluate(s, READ_STATE)); } catch { continue; }
    if (st.streaming) sawStop = true;
    if (!st.composerText) emptyComposer = true;
    const key = `turns:${st.streaming ? 1 : 0},cid:${st.conversationId},empty:${st.composerText === ""}`;
    if (emptyComposer && sawStop) {
      if (key === lastKey) stable++; else stable = 0;
      lastKey = key;
      if (!st.streaming && stable >= 2) { done = true; break; }
    }
  }
  if (!done) console.error("WARN: completion signal timed out; reading whatever is persisted");

  // Authoritative read from the API.
  const st1 = JSON.parse(await evaluate(s, READ_STATE));
  const cid = st1.conversationId;
  let transcript = null;
  if (cid) {
    for (let i = 0; i < 10; i++) {
      try {
        transcript = JSON.parse(await evaluate(s,
          `(async () => { ${HELPERS} return JSON.stringify(await window.__bridgeTranscript(${JSON.stringify(cid)})); })()`));
        const last = transcript.items[transcript.items.length - 1];
        if (last && last.role === "assistant") break;
      } catch (e) { console.error("read retry:", e.message); }
      await sleep(2000);
    }
  }

  const norm = (t) => (t || "").replace(/\s+/g, " ").trim();
  let answer = null, matched = false;
  if (transcript && transcript.items.length) {
    const qIdx = [...transcript.items].map((i) => i.role)
      .lastIndexOf("user");
    const lastUser = transcript.items[qIdx];
    matched = norm(lastUser && lastUser.text) === norm(question);
    const after = transcript.items.slice(qIdx + 1).filter((i) => i.role === "assistant");
    answer = after.length ? after[after.length - 1].text : null;
  }

  const result = {
    ok: !!(answer && matched),
    question,
    matchedLastUserMessage: matched,
    conversationId: cid,
    title: transcript ? transcript.title : st1.title,
    url: `${ORIGIN}/c/${cid}`,
    answerChars: answer ? answer.length : 0,
    answer,
    transcriptTurns: transcript ? transcript.items.map((i) => i.role) : null,
  };

  // DOM fallback if the API read did not line up.
  if (!result.ok) {
    const dom = JSON.parse(await evaluate(s, `(() => {
      const roles = [...document.querySelectorAll('[data-message-author-role]')];
      const last = roles[roles.length - 1];
      return JSON.stringify({ role: last ? last.getAttribute('data-message-author-role') : null,
                              text: last ? (last.innerText || '').trim() : null });
    })()`));
    result.domFallback = { role: dom.role, chars: dom.text ? dom.text.length : 0 };
    if (!answer && dom.role === "assistant") { answer = dom.text; result.answer = dom.text; }
  }

  emit(result, flags.out, [
    `ok: ${result.ok}`,
    `title: ${result.title}`,
    `conversationId: ${cid}`,
    `lastUserMatchesQuestion: ${matched}`,
    `answerChars: ${result.answerChars}`,
  ]);
}

// ## entry ####################################################################

const argv = process.argv.slice(2);
const cmd = argv[0];
const { flags, pos } = parseArgs(argv.slice(1));
const target = process.env.CDP_PORT || 9222;
const targets = await listTargets(Number(target));
if (!targets.some((t) => t.type === "page")) {
  console.error("no page target; run bridge.py up first");
  process.exit(1);
}
const s = await connect();
try {
  switch (cmd) {
    case "status": await cmdStatus(s); break;
    case "new": await cmdNew(s); break;
    case "open": await cmdOpen(s, pos[0]); break;
    case "read": await cmdRead(s, pos[0], flags); break;
    case "list": await cmdList(s, flags); break;
    case "search": await cmdSearch(s, pos.join(" "), flags); break;
    case "api": await cmdApi(s, pos.join(" ")); break;
    case "ask": await cmdAsk(s, pos.join(" "), flags); break;
    default:
      console.error("usage: chatgpt.mjs <status|new|open|ask|read|list|search|api> [args]");
      process.exit(2);
  }
} finally {
  s.close();
}
