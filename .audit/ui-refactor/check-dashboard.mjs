import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const file = "ui/app/dashboard.js";
const baselineFile = path.join(".audit", "ui-refactor", "dashboard-baseline.json");
const mode = process.argv[2] || "snapshot";
const src = fs.readFileSync(file, "utf8");

function extract(name) {
  const start = src.indexOf(`function ${name}(`);
  if (start < 0) throw new Error(`function not found: ${name}`);
  const open = src.indexOf("{", start);
  let depth = 0;
  for (let i = open; i < src.length; i += 1) {
    if (src[i] === "{") depth += 1;
    if (src[i] === "}") {
      depth -= 1;
      if (depth === 0) return src.slice(start, i + 1);
    }
  }
  throw new Error(`unbalanced function: ${name}`);
}

function capture() {
  const calls = [];
  const clockEl = { textContent: "", title: "" };
  const record = (name) => () => calls.push(name);
  const context = {
    STATUS: { running: true, uptime: "00:01:05", accounts: [{ username: "alice" }, { username: "bob" }] },
    ACCOUNTS: [],
    selectedUser: "",
    SETTINGS_DIRTY: { game: true },
    RUNNING_CLOCK_ACTIVE: false,
    RUNNING_CLOCK_BASE_SECONDS: 0,
    RUNNING_CLOCK_BASE_MS: 0,
    Date: { now: () => 1000 },
    Math,
    Object,
    $: () => clockEl,
    uptimeSeconds: () => 65,
    shortDuration: (value) => `${value}s`,
    renderTop: record("renderTop"),
    renderAccountsTable: record("renderAccountsTable"),
    renderSettings: record("renderSettings"),
    renderPerformance: record("renderPerformance"),
    renderRam: record("renderRam"),
    renderRamCleanup: record("renderRamCleanup"),
    renderVirtualMemory: record("renderVirtualMemory"),
    renderGraphics: record("renderGraphics"),
    renderWindowSize: record("renderWindowSize"),
    renderCpuLimiter: record("renderCpuLimiter"),
    renderTroubleshoot: record("renderTroubleshoot"),
    renderDeveloper: record("renderDeveloper"),
    syncToggleLabels: record("syncToggleLabels"),
    decorateNotices: record("decorateNotices"),
    updateSaveState: (section) => calls.push(`updateSaveState:${section}`),
  };
  vm.createContext(context);
  const source = [
    extract("syncRunningClock"),
    extract("renderRunningClock"),
    extract("render"),
  ].join("\n");
  vm.runInContext(source, context);
  context.syncRunningClock();
  context.render();
  return {
    clock: {
      active: context.RUNNING_CLOCK_ACTIVE,
      baseSeconds: context.RUNNING_CLOCK_BASE_SECONDS,
      baseMs: context.RUNNING_CLOCK_BASE_MS,
      text: clockEl.textContent,
      title: clockEl.title,
    },
    accounts: context.ACCOUNTS.map((a) => a.username),
    selectedUser: context.selectedUser,
    calls,
  };
}

const current = capture();
if (mode === "snapshot") {
  fs.writeFileSync(baselineFile, JSON.stringify(current, null, 2) + "\n");
  console.log(`dashboard baseline written: ${baselineFile}`);
} else if (mode === "verify") {
  const baseline = JSON.parse(fs.readFileSync(baselineFile, "utf8"));
  if (JSON.stringify(baseline) === JSON.stringify(current)) {
    console.log("VERIFIED: clock state, render order, and rendered text match the baseline");
  } else {
    console.error("NOT VERIFIED");
    console.error(JSON.stringify({ baseline, current }, null, 2));
    process.exitCode = 1;
  }
} else {
  console.error("usage: node check-dashboard.mjs snapshot|verify");
  process.exitCode = 1;
}
