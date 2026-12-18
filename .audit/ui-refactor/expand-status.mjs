import fs from "node:fs";

const file = process.argv[2] || "ui/runtime/accountStatus.js";
let src = fs.readFileSync(file, "utf8");

const replacements = [
  [
    `const lower = e => String(e || "").toLowerCase(), num = e => Number(e || 0) || 0;`,
    `const lower = (value) => String(value || "").toLowerCase();\nconst num = (value) => Number(value || 0) || 0;`,
  ],
  [
    `const matchesAny = (text, needles) => needles.some(needle => text.includes(needle));`,
    `function matchesAny(text, needles) {\n  return needles.some((needle) => text.includes(needle));\n}`,
  ],
  [
    `function truthState(e) { return lower(e?.runtime_truth?.truth_state) }`,
    `function truthState(e) {\n  return lower(e?.runtime_truth?.truth_state);\n}`,
  ],
  [
    `function truthReasons(e) { return Array.isArray(e?.runtime_truth?.reasons) ? e.runtime_truth.reasons.join(" ") : "" }`,
    `function truthReasons(e) {\n  return Array.isArray(e?.runtime_truth?.reasons)\n    ? e.runtime_truth.reasons.join(" ")\n    : "";\n}`,
  ],
  [
    `function statusText(e) { return lower([e?.recovery_status, e?.last_recovery_reason, e?.last_state_reason, e?.last_crash_reason, e?.watchdog_classification, e?.health_flags, e?.recovery_step, e?.blocked_reason, e?.manual_status, e?.import_status, e?.last_error, truthState(e), truthReasons(e)].filter(Boolean).join(" ")) }`,
    `function statusText(e) {\n  return lower(\n    [\n      e?.recovery_status,\n      e?.last_recovery_reason,\n      e?.last_state_reason,\n      e?.last_crash_reason,\n      e?.watchdog_classification,\n      e?.health_flags,\n      e?.recovery_step,\n      e?.blocked_reason,\n      e?.manual_status,\n      e?.import_status,\n      e?.last_error,\n      truthState(e),\n      truthReasons(e),\n    ]\n      .filter(Boolean)\n      .join(" "),\n  );\n}`,
  ],
  [
    `function isRuntimeSuspect(e) { return "suspect" === truthState(e) }`,
    `function isRuntimeSuspect(e) {\n  return "suspect" === truthState(e);\n}`,
  ],
  [
    `export function isFinished(e) { return lower(e?.manual_status) === "finished" || num(e?.finished_at) > 0 }`,
    `export function isFinished(e) {\n  return lower(e?.manual_status) === "finished" || num(e?.finished_at) > 0;\n}`,
  ],
  [
    `export function isBlocked(e) { return !(isCaptcha(e) || isSuspended(e) || isBanned(e) || isLocked(e) || isAccountRecovery(e) || isInvalid(e) || !1 !== e.launchable && !e.blocked_reason && !e.cookie_mismatch) }`,
    `export function isBlocked(e) {\n  return !(\n    isCaptcha(e) ||\n    isSuspended(e) ||\n    isBanned(e) ||\n    isLocked(e) ||\n    isAccountRecovery(e) ||\n    isInvalid(e) ||\n    (false !== e.launchable && !e.blocked_reason && !e.cookie_mismatch)\n  );\n}`,
  ],
  [
    `function patchHoldSuppressedByActiveGame(e) { const s = stateOf(e); return "IN_GAME" === s.publicState && !!e?.pid && !1 !== e?.process_alive; }`,
    `function patchHoldSuppressedByActiveGame(e) {\n  const s = stateOf(e);\n  return "IN_GAME" === s.publicState && !!e?.pid && false !== e?.process_alive;\n}`,
  ],
  [
    `function isWaitExploitPatch(e) { if (patchHoldSuppressedByActiveGame(e)) return !1; const n = statusText(e); return n.includes("wait_exploit_patch") || n.includes("wait for exploit patch") || lower(e?.state_label).includes("wait for exploit"); }`,
    `function isWaitExploitPatch(e) {\n  if (patchHoldSuppressedByActiveGame(e)) return false;\n  const n = statusText(e);\n  return (\n    n.includes("wait_exploit_patch") ||\n    n.includes("wait for exploit patch") ||\n    lower(e?.state_label).includes("wait for exploit")\n  );\n}`,
  ],
  [
    `function queuedLabel(e) { return "Queued" }`,
    `function queuedLabel(e) {\n  return "Queued";\n}`,
  ],
  [
    `export function label(e) { return { all: "All", online: "Online", queued: "Queued", invalid: "Invalid", captcha: "Captcha", finished: "Finished", idled: "Idled", blocked: "Blocked", banned: "Banned", suspended: "Suspended", locked: "Locked", recovery: "Recovery", cooldown: "Cooldown", network: "Disconnected" }[e] || "Queued" }`,
    `const BUCKET_LABELS = {\n  all: "All",\n  online: "Online",\n  queued: "Queued",\n  invalid: "Invalid",\n  captcha: "Captcha",\n  finished: "Finished",\n  idled: "Idled",\n  blocked: "Blocked",\n  banned: "Banned",\n  suspended: "Suspended",\n  locked: "Locked",\n  recovery: "Recovery",\n  cooldown: "Cooldown",\n  network: "Disconnected",\n};\n\nexport function label(e) {\n  return BUCKET_LABELS[e] || "Queued";\n}`,
  ],
  [
    `export function counts(e) { const n = { all: e.length, online: 0, queued: 0, invalid: 0, captcha: 0, finished: 0, idled: 0, blocked: 0, banned: 0, suspended: 0, locked: 0, recovery: 0, cooldown: 0, network: 0 }; return e.forEach(e => n[bucket(e)]++), n }`,
    `export function counts(e) {\n  const n = {\n    all: e.length,\n    online: 0,\n    queued: 0,\n    invalid: 0,\n    captcha: 0,\n    finished: 0,\n    idled: 0,\n    blocked: 0,\n    banned: 0,\n    suspended: 0,\n    locked: 0,\n    recovery: 0,\n    cooldown: 0,\n    network: 0,\n  };\n  e.forEach((account) => {\n    n[bucket(account)]++;\n  });\n  return n;\n}`,
  ],
  [
    `export function filterAccounts(e, n, t) { const i = lower(n || ""); return e.filter(e => { if (!i) return !0; const n = t(e.username); return lower([e.username, e.display, n.alias, e.description, n.description, e.state, e.pid].join(" ")).includes(i) }) }`,
    `export function filterAccounts(e, n, t) {\n  const i = lower(n || "");\n  return e.filter((account) => {\n    if (!i) return true;\n    const details = t(account.username);\n    return lower(\n      [\n        account.username,\n        account.display,\n        details.alias,\n        account.description,\n        details.description,\n        account.state,\n        account.pid,\n      ].join(" "),\n    ).includes(i);\n  });\n}`,
  ],
];

for (const [oldText, newText] of replacements) {
  const count = src.split(oldText).length - 1;
  if (count !== 1) throw new Error(`expected one match, got ${count}: ${oldText.slice(0, 60)}`);
  src = src.replace(oldText, newText);
}

src = src.replace(/!1/g, "false").replace(/!0/g, "true");
src = src.replace(/\\u([0-9a-fA-F]{4})/g, (_m, hex) =>
  String.fromCharCode(parseInt(hex, 16)),
);

fs.writeFileSync(file, src);
console.log(`expanded ${file}`);
