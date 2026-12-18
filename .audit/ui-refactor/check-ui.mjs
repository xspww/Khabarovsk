import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { pathToFileURL } from "node:url";

const ROOT = process.cwd();
const UI = path.join(ROOT, "ui");
const AUDIT = path.join(ROOT, ".audit", "ui-refactor");
const TMP = path.join(AUDIT, "tmp");
const BASELINE = path.join(AUDIT, "baseline.json");
const EXPECTED_CACHE = path.join(AUDIT, "expected-cache-busters.json");
const mode = process.argv[2] || "snapshot";

function walk(dir) {
  const out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walk(full));
    else out.push(full);
  }
  return out;
}

function stripCacheBust(value) {
  return value.replace(/\?v=[^"')\s;]+/g, "?v=*");
}

function normalizeCss(src) {
  return stripCacheBust(
    src
      .replace(/\/\*[\s\S]*?\*\//g, "")
      .replace(/\s+/g, " ")
      .replace(/\s*([{}:;,>~+()])\s*/g, "$1")
      .trim(),
  );
}

function cacheBusters() {
  const out = {};
  for (const file of walk(UI)) {
    if (!/\.(js|css|html)$/.test(file)) continue;
    const src = fs.readFileSync(file, "utf8");
    const values = [...src.matchAll(/\?v=([^"')\s;>]+)/g)]
      .map((match) => match[1])
      .sort();
    if (values.length) out[path.relative(ROOT, file)] = values;
  }
  return out;
}

function syntaxReport() {
  const files = walk(UI).filter((f) => f.endsWith(".js")).sort();
  const bad = [];
  for (const file of files) {
    try {
      execFileSync(process.execPath, ["--check", file], { stdio: "pipe" });
    } catch (error) {
      bad.push({ file: path.relative(ROOT, file), stderr: String(error.stderr || "") });
    }
  }
  return { count: files.length, bad };
}

function cssReport() {
  const files = walk(UI).filter((f) => f.endsWith(".css")).sort();
  return Object.fromEntries(
    files.map((file) => [path.relative(ROOT, file), normalizeCss(fs.readFileSync(file, "utf8"))]),
  );
}

function prepareModules() {
  fs.rmSync(TMP, { recursive: true, force: true });
  fs.mkdirSync(TMP, { recursive: true });
  const names = [
    "runtime/api.js",
    "runtime/accountStatus.js",
    "components/accountsTable.js",
    "components/icons.js",
    "components/feedback.js",
  ];
  for (const rel of names) {
    let src = fs.readFileSync(path.join(UI, rel), "utf8");
    src = src.replace(/(["'])(\.[^"']*?)\.js(?:\?[^"']*)?\1/g, (_m, q, p) => `${q}${p}.mjs${q}`);
    const dest = path.join(TMP, rel.replace(/\.js$/, ".mjs"));
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.writeFileSync(dest, src);
  }
}

function moduleUrl(rel) {
  return pathToFileURL(path.join(TMP, rel.replace(/\.js$/, ".mjs"))).href;
}

const stateCases = [
  { name: "online", public_state: "IN_GAME", runtime_state: "RUNNING", pid: 101, process_alive: true },
  { name: "waiting-lua", public_state: "IN_GAME", runtime_state: "RUNNING", pid: 102, lua_required: true, lua_online: false },
  { name: "queued", public_state: "QUEUED", runtime_state: "IDLE" },
  { name: "idle", public_state: "IDLE", runtime_state: "STOPPED" },
  { name: "captcha", captcha_required: true },
  { name: "captcha-word", blocked_reason: "solve captcha first" },
  { name: "locked", locked_required: true },
  { name: "locked-thai", blocked_reason: "ยืนยันตัวตนด้วยบัตรประจำตัว" },
  { name: "recovery", recovery_required: true },
  { name: "recovery-word", last_state_reason: "add a passkey" },
  { name: "banned", banned: true },
  { name: "suspended", suspended: true },
  { name: "invalid-cookie", blocked_reason: "cookie_invalid" },
  { name: "network-lost", public_state: "NETWORK_LOST", liveness_state: "reconnecting" },
  { name: "patch-hold-active", state: "IN_GAME", pid: 103, process_alive: true, state_label: "wait_exploit_patch" },
  { name: "patch-hold-idle", state_label: "wait_exploit_patch" },
  { name: "finished", manual_status: "finished", finished_at: 123 },
  { name: "failed", public_state: "FAILED", runtime_state: "BACKOFF" },
];

function stateSnapshot(st) {
  const acc = { ...st, username: `user-${st.name}`, display: `User ${st.name}` };
  const b = st.bucket(acc);
  return {
    bucket: b,
    label: st.label(b),
    rowLabel: st.rowStatusLabel(acc, b),
    counts: st.counts([acc]),
    predicates: {
      isLocked: st.isLocked(acc),
      isAccountRecovery: st.isAccountRecovery(acc),
      isRecovery: st.isRecovery(acc),
      isCaptcha: st.isCaptcha(acc),
      isFinished: st.isFinished(acc),
      isSuspended: st.isSuspended(acc),
      isBanned: st.isBanned(acc),
      isBlocked: st.isBlocked(acc),
    },
    filtered: st.filterAccounts([acc], "user", () => ({})).map((a) => a.username),
  };
}

async function behaviorSnapshot() {
  prepareModules();
  globalThis.document = {
    querySelector(selector) {
      return String(selector).includes("cronus-api-token") ? { content: "TEST_TOKEN" } : null;
    },
    createElement() {
      let text = "";
      return {
        get textContent() { return text; },
        set textContent(value) { text = String(value); },
        get innerHTML() { return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); },
        set innerHTML(value) { text = String(value); },
      };
    },
  };

  const apiMod = await import(moduleUrl("runtime/api.js"));
  const calls = [];
  globalThis.fetch = async (url, opt) => {
    calls.push({ url, method: opt?.method || "GET", headers: opt?.headers || {}, body: opt?.body || null });
    return { ok: true, status: 200, json: async () => ({ ok: true, value: 7 }) };
  };
  const ok = await apiMod.api("/config", "POST", { a: 1 });
  let error = "";
  globalThis.fetch = async () => ({ ok: false, status: 418, statusText: "teapot", json: async () => ({ detail: "nope" }) });
  try {
    await apiMod.api("/bad");
  } catch (e) {
    error = e.message;
  }
  const api = { ok, calls, error };

  const st = await import(moduleUrl("runtime/accountStatus.js"));
  const states = Object.fromEntries(stateCases.map((c) => [c.name, stateSnapshot(st)]));

  const table = await import(moduleUrl("components/accountsTable.js"));
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const rows = [{ username: "alice", description: "<color:red>flag</color> <b>bold</b>" }, { username: "bob", description: "" }];
  const rendered = table.renderAccountRows({
    rows,
    selectedUser: new Set(["alice"]),
    editingDescUser: "",
    cfgFor: () => ({}),
    bucket: st.bucket,
    isCaptcha: st.isCaptcha,
    rowStatusLabel: st.rowStatusLabel,
    avatarHtml: () => "",
    esc,
    gameHtmlFor: (a) => `<span>${esc(a.username)}</span>`,
  });
  const tableOut = {
    rendered,
    empty: table.renderAccountRows({ rows: [], esc }),
    description: table.formatDescriptionHtml("<color:red>x</> <code>y</code>", esc),
  };

  const icons = await import(moduleUrl("components/icons.js"));
  const iconsOut = {
    play: icons.solarIcon("play"),
    userAdd: icons.solarIcon("userAdd", "btn-icon"),
    unknown: icons.solarIcon("not-an-icon"),
  };

  const feedbackMod = await import(moduleUrl("components/feedback.js"));
  const feedback = feedbackMod.createFeedback({ $: () => ({}), esc });
  const feedbackOut = { cardIcon: feedback.cardIcon("cookie"), delete: feedback.cardIcon("delete") };

  return { api, states, table: tableOut, icons: iconsOut, feedback: feedbackOut };
}

const current = {
  syntax: syntaxReport(),
  css: cssReport(),
  behavior: await behaviorSnapshot(),
};

if (mode === "snapshot") {
  fs.mkdirSync(AUDIT, { recursive: true });
  fs.writeFileSync(BASELINE, JSON.stringify(current, null, 2) + "\n");
  console.log(`baseline written: ${path.relative(ROOT, BASELINE)}`);
  console.log(`js files checked: ${current.syntax.count}`);
  console.log(`css files captured: ${Object.keys(current.css).length}`);
} else if (mode === "verify") {
  const baseline = JSON.parse(fs.readFileSync(BASELINE, "utf8"));
  const failures = [];
  if (baseline.syntax.bad.length) failures.push("baseline itself had syntax errors");
  if (current.syntax.bad.length) failures.push(...current.syntax.bad.map((x) => `syntax: ${x.file}`));
  for (const [name, css] of Object.entries(baseline.css)) {
    if (stripCacheBust(current.css[name]) !== stripCacheBust(css)) failures.push(`css changed: ${name}`);
  }
  for (const [name, css] of Object.entries(current.css)) {
    if (!(name in baseline.css)) failures.push(`new css file: ${name}`);
  }
  if (fs.existsSync(EXPECTED_CACHE)) {
    const expected = JSON.parse(fs.readFileSync(EXPECTED_CACHE, "utf8"));
    if (JSON.stringify(expected) !== JSON.stringify(cacheBusters())) {
      failures.push("cache busters do not match expected values");
    }
  }
  const oldB = JSON.stringify(baseline.behavior);
  const newB = JSON.stringify(current.behavior);
  if (oldB !== newB) {
    for (const key of Object.keys(baseline.behavior)) {
      if (JSON.stringify(baseline.behavior[key]) !== JSON.stringify(current.behavior[key])) failures.push(`behavior changed: ${key}`);
    }
  }
  if (failures.length) {
    console.error("NOT VERIFIED");
    for (const f of failures) console.error(`- ${f}`);
    process.exitCode = 1;
  } else {
    console.log("VERIFIED: syntax, CSS tokens, and captured behavior match the baseline");
  }
} else if (mode === "cache") {
  fs.writeFileSync(EXPECTED_CACHE, JSON.stringify(cacheBusters(), null, 2) + "\n");
  console.log(`expected cache busters written: ${path.relative(ROOT, EXPECTED_CACHE)}`);
} else {
  console.error("usage: node check-ui.mjs snapshot|verify|cache");
  process.exitCode = 1;
}
