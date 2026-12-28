/* One-click in-app updater (no build step).
 * Button flow: check farm state -> confirm modal if running -> POST
 * /api/update/apply -> poll /api/update/status for progress -> the app
 * exits and a hidden swap script relaunches the new exe.
 * Source runs cannot replace an executable, so explain that limitation in
 * the app instead of unexpectedly navigating the user to GitHub.
 * Failures are quiet except on the button itself - never annoy the user.
 */
"use strict";
{
  let POLL_MS = 15 * 60 * 1000;
  let STATUS_POLL_MS = 1000;
  let timer = 0;
  let statusTimer = 0;
  let working = false;
  let lastRefreshAt = 0;

  function token() {
    try {
      let m = document.querySelector('meta[name="cronus-api-token"]');
      return (m && m.content) || "";
    } catch (e) { return ""; }
  }

  function apiHeaders(json) {
    let h = {};
    if (json) h["Content-Type"] = "application/json";
    let t = token();
    if (t) h["X-Cronus-Token"] = t;
    return h;
  }

  function get(path) {
    return fetch(path, { headers: apiHeaders(false) }).then(function (r) {
      return r.json().catch(function () { return {}; });
    });
  }

  function post(path, body) {
    return fetch(path, {
      method: "POST",
      headers: apiHeaders(true),
      body: JSON.stringify(body || {})
    }).then(function (r) {
      return r.json().catch(function () { return {}; });
    });
  }

  // The button is a static element in the title bar (index.html); this script
  // only shows, hides and restyles it. The icon is drawn by update-notice.css.
  function button() { return document.getElementById("cronus-update-btn"); }

  function showButton() {
    let b = button();
    if (!b) return null;
    b.hidden = false;
    b.style.display = "";
    return b;
  }

  function hideButton() {
    let b = button();
    if (!b) return;
    b.hidden = true;
    b.style.display = "none";
    b.onclick = null;
    delete b.dataset.text;
  }

  // Icon-only by default; error states append a short visible caption while
  // the full message stays in the tooltip and accessible name.
  function setLabel(label, disabled, visibleText) {
    let b = showButton();
    if (!b) return;
    b.disabled = !!disabled;
    b.title = label || "";
    b.setAttribute("aria-label", b.title);
    if (visibleText) b.dataset.text = visibleText;
    else delete b.dataset.text;
  }

  function markFailed(message) {
    let b = showButton();
    if (b) {
      b.onclick = null;
      b.classList.remove("is-downloading", "is-available");
      b.classList.add("is-failed");
    }
    setLabel(message || "Update failed - retry", false, "Update failed - retry");
    working = false;
    schedule();
  }

  function closeModal() {
    try {
      let m = document.getElementById("modal-backdrop");
      if (m) m.hidden = true;
    } catch (e) {}
  }

  function confirmModal(version, onYes) {
    closeModal();
    try {
      document.getElementById("modal-title").textContent = "Update to v" + version + "?";
      document.getElementById("modal-body").innerHTML =
        "<div>The farm is running. Updating will <b>stop the farm</b> and restart the app into the new version.</div>";
      let foot = document.getElementById("modal-foot");
      foot.innerHTML = "";
      let no = document.createElement("button");
      no.className = "btn ghost";
      no.textContent = "Cancel";
      no.onclick = closeModal;
      let yes = document.createElement("button");
      yes.className = "btn good";
      yes.textContent = "Update";
      yes.onclick = function () { closeModal(); onYes(); };
      foot.appendChild(no);
      foot.appendChild(yes);
      document.getElementById("modal-backdrop").hidden = false;
    } catch (e) {
      onYes();
    }
  }

  let overlayVersion = "";
  function setProgress(pct) {
    // Title-bar ring + overlay bar share one value.
    if (pct == null) return;
    try {
      let b = button();
      if (b) {
        b.style.setProperty("--p", pct + "%");
        b.classList.remove("is-available");
        b.classList.add("is-downloading");
      }
      let fill = document.getElementById("cronus-updating-fill");
      if (fill) fill.style.width = pct + "%";
      let pctEl = document.getElementById("cronus-updating-pct");
      if (pctEl) pctEl.textContent = pct + "%";
    } catch (e) {}
  }
  function progressPct(job) {
    let m = /(\d{1,3})\s*%/.exec(job.progress || "");
    if (m) return Math.max(0, Math.min(100, parseInt(m[1], 10)));
    if (job.state === "verifying") return 100;
    return null;
  }
  function showUpdatingOverlay(version) {
    if (version) overlayVersion = version;
    if (document.getElementById("cronus-updating-overlay")) return;
    try {
      let st = document.createElement("style");
      st.textContent = "#cronus-updating-overlay{position:fixed;inset:0;z-index:99999;display:flex;align-items:center;justify-content:center;background:var(--scrim);animation:cronus-ov-in .25s ease}"
        + "@keyframes cronus-ov-in{from{opacity:0}to{opacity:1}}"
        + "#cronus-updating-overlay .cronus-updating-box{width:min(420px,calc(100vw - 48px));background:var(--surface);border:1px solid var(--border-strong);border-radius:14px;padding:28px 30px;animation:cronus-box-in .35s cubic-bezier(.16,1,.3,1)}"
        + "@keyframes cronus-box-in{from{opacity:0;transform:translateY(14px) scale(.99)}to{opacity:1;transform:none}}"
        + "#cronus-updating-overlay .cronus-updating-prompt{font-family:var(--mono,monospace);font-size:12px;color:var(--accent-strong);margin-bottom:10px}"
        + "#cronus-updating-overlay .cronus-updating-title{font-size:17px;font-weight:800;color:var(--text);letter-spacing:-.01em}"
        + "#cronus-updating-overlay .cronus-updating-track{position:relative;height:8px;border-radius:99px;background:var(--overlay-deep);margin-top:18px;overflow:hidden}"
        + "#cronus-updating-overlay .cronus-updating-fill{height:100%;width:0%;border-radius:99px;background:var(--accent);transition:width .4s ease;overflow:hidden;position:relative}"
        + "#cronus-updating-overlay .cronus-updating-fill:after{content:'';position:absolute;inset:0;background:linear-gradient(100deg,transparent 20%,var(--highlight-border) 50%,transparent 80%);animation:cronus-shimmer 1.4s linear infinite}"
        + "@keyframes cronus-shimmer{from{transform:translateX(-100%)}to{transform:translateX(100%)}}"
        + "#cronus-updating-overlay .cronus-updating-row{display:flex;align-items:center;justify-content:space-between;margin-top:10px;font-family:var(--mono,monospace);font-size:11.5px;color:var(--sub)}"
        + "#cronus-updating-overlay .cronus-updating-dots i{display:inline-block;width:5px;height:5px;border-radius:50%;background:var(--accent);margin-left:4px;animation:cronus-blink 1.2s infinite}"
        + "#cronus-updating-overlay .cronus-updating-dots i:nth-child(2){animation-delay:.2s}"
        + "#cronus-updating-overlay .cronus-updating-dots i:nth-child(3){animation-delay:.4s}"
        + "@keyframes cronus-blink{0%,100%{opacity:.25}50%{opacity:1}}"
        + "#cronus-updating-overlay .cronus-updating-sub{font-size:12px;color:var(--text-dim);margin-top:12px;line-height:1.6}";
      document.head.appendChild(st);
      let ov = document.createElement("div");
      ov.id = "cronus-updating-overlay";
      ov.innerHTML = '<div class="cronus-updating-box">'
        + '<div class="cronus-updating-prompt">&gt; cronus update</div>'
        + '<div class="cronus-updating-title">Updating to v' + esc(overlayVersion || "") + '…</div>'
        + '<div class="cronus-updating-track"><div class="cronus-updating-fill" id="cronus-updating-fill"></div></div>'
        + '<div class="cronus-updating-row"><span id="cronus-updating-pct">0%</span><span class="cronus-updating-dots"><i></i><i></i><i></i></span></div>'
        + '<div class="cronus-updating-sub">The app restarts itself when the download lands. A terminal window shows progress until it is back.</div></div>';
      document.body.appendChild(ov);
    } catch (e) {}
  }

  function pollDone() {
    let b = button();
    if (b) b.classList.remove("is-downloading", "is-available", "is-failed");
    setLabel("Updated", true);
    working = false;
  }

  function pollInactive(job) {
    if (job.state === "failed") { markFailed(job.error || job.msg); return; }
    if (job.state === "done") { pollDone(); return; }
    working = false;
    schedule();
  }

  function pollActive(job) {
    let label = job.progress || job.state || "updating";
    setLabel(label.charAt(0).toUpperCase() + label.slice(1) + "…", true);
    setProgress(progressPct(job));
    // Hidden tab: 5s cadence is enough for a progress bar nobody sees.
    statusTimer = setTimeout(pollStatus, document.hidden ? 5000 : STATUS_POLL_MS);
  }

  function handleStatus(snap) {
    let job = (snap && snap.job) || {};
    if (job.state === "restarting") showUpdatingOverlay(job.version);
    if (!job.active) { pollInactive(job); return; }
    pollActive(job);
  }

  function handleStatusError() {
    // Server gone mid-poll: either restarting into the new version (good)
    // or something died. Assume reboot, show the loader, stop polling.
    showUpdatingOverlay("");
    setLabel("The app is restarting into the new version", true);
    working = false;
  }

  function pollStatus() {
    if (statusTimer) clearTimeout(statusTimer);
    statusTimer = 0;
    get("/api/update/status").then(handleStatus).catch(handleStatusError);
  }

  function applyNeedConfirm(version, latestUrl) {
    working = false;
    confirmModal(version, function () { applyUpdate(version, latestUrl, true); });
    renderLatest();
  }

  function applySourceRun() {
    working = false;
    setLabel(
      "Self-update is available after installing the packaged app. This copy is running from source.",
      false,
      "Needs packaged app"
    );
    renderLatest();
  }

  function applyRejected(res) {
    if (/source run/i.test(res.msg || "")) { applySourceRun(); return; }
    markFailed(res.msg);
  }

  function applyAccepted(version) {
    let b = button();
    if (b) b.classList.remove("is-failed");
    showUpdatingOverlay(version);
    pollStatus();
  }

  function applyResponse(res, version, latestUrl) {
    res = res || {};
    if (res.need_confirm_stop) { applyNeedConfirm(version, latestUrl); return; }
    if (!res.ok || !res.accepted) { applyRejected(res); return; }
    applyAccepted(version);
  }

  function applyUpdate(version, latestUrl, confirmStop) {
    if (working) return;
    working = true;
    setLabel("Starting…", true);
    post("/api/update/apply", { confirm_stop_farm: !!confirmStop })
      .then(function (res) { applyResponse(res, version, latestUrl); })
      .catch(function () { markFailed(""); });
  }

  let latestSnap = null;
  function renderLatest() {
    if (latestSnap) render(latestSnap);
  }

  function onButton(version, latestUrl) {
    get("/api/status/lite").then(function (s) {
      if (s && s.running) {
        confirmModal(version, function () { applyUpdate(version, latestUrl, true); });
      } else {
        applyUpdate(version, latestUrl, false);
      }
    }).catch(function () {
      applyUpdate(version, latestUrl, false);
    });
  }

  function retryCheck(b) {
    b.classList.add("is-failed");
    setLabel("Checking for updates…", true);
    refresh();
  }

  function render(snap) {
    latestSnap = snap;
    if (working) return;
    let hasUpdate = !!(snap && snap.compiled !== false && snap.update_available && snap.latest_version);
    if (!hasUpdate) {
      hideButton();
      if (!snap || !snap.check_error) return;
      let retry = showButton();
      if (!retry) return;
      retry.disabled = false;
      retry.classList.remove("is-available", "is-downloading");
      retry.classList.add("is-failed");
      setLabel(snap.check_error, false, "Retry update check");
      retry.onclick = function () { retryCheck(retry); };
      return;
    }
    let b = showButton();
    if (!b) return;
    b.disabled = false;
    b.classList.remove("is-downloading", "is-failed");
    b.classList.add("is-available");
    b.style.setProperty("--p", "0%");
    setLabel("Update to v" + snap.latest_version + " (downloads and restarts the app)", false);
    b.onclick = function () { onButton(snap.latest_version, snap.latest_url); };
  }

  let failCount = 0;
  function schedule() {
    if (timer) clearTimeout(timer);
    // A failed check retries soon (1m, 2m, ... capped at 15m); successes
    // re-check every POLL_MS (15m) so a new release shows within minutes.
    let wait = failCount > 0 ? Math.min(15 * 60 * 1000, 60000 * failCount) : POLL_MS;
    timer = setTimeout(refresh, wait);
  }

  function refresh() {
    lastRefreshAt = Date.now();
    get("/api/update/check").then(function (snap) {
      failCount = 0;
      try { render(snap); } catch (e) {}
      schedule();
    }).catch(function () {
      failCount++;
      render({ check_error: "Could not contact the local update service. Retrying automatically." });
      schedule();
    });
  }

  // DOMContentLoaded may have already fired (script injected at end of body
  // after the module script). Handle both cases so the first check is never
  // missed on WebView2 where readyState can already be interactive/complete.
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", refresh);
  } else {
    setTimeout(refresh, 50);
  }
  // App left open across a release: re-check when the window is focused
  // or becomes visible again instead of waiting for the next poll.
  document.addEventListener("visibilitychange", function () {
    try {
      if (!document.hidden && !working) {
        let age = Date.now() - lastRefreshAt;
        if (!button() || age > 60000 || (latestSnap && latestSnap.check_error)) refresh();
      }
    } catch (e) {}
  });
  window.addEventListener("focus", function () {
    try {
      if (!working && Date.now() - lastRefreshAt > 60000) refresh();
    } catch (e) {}
  });
}
