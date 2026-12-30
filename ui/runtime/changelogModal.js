/* First-boot "What's New" dialog for a new launcher version.
 * Reads GET /api/changelog (bundled CHANGELOG.md section for APP_VERSION) and
 * marks it seen with POST /api/changelog/seen when the user dismisses it.
 * Never blocks START, Farm, or any control-plane action.
 */
"use strict";
{
  function token() {
    try {
      let m = document.querySelector('meta[name="cronus-api-token"]');
      return (m && m.content) || "";
    } catch (e) { return ""; }
  }

  function headers(json) {
    let h = {};
    if (json) h["Content-Type"] = "application/json";
    let t = token();
    if (t) h["X-Cronus-Token"] = t;
    return h;
  }

  function get(path) {
    return fetch(path, { headers: headers(false) }).then(function (r) {
      return r.json().catch(function () { return {}; });
    });
  }

  function post(path, body) {
    return fetch(path, {
      method: "POST",
      headers: headers(true),
      body: JSON.stringify(body || {})
    }).then(function (r) {
      return r.json().catch(function () { return {}; });
    });
  }

  function t(key, fallback) {
    try {
      if (window.CronusLanguage && window.CronusLanguage.text) {
        return window.CronusLanguage.text(key, fallback);
      }
    } catch (e) {}
    return fallback;
  }

  function el(tag, className, text) {
    let node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  var ICON_KINDS = { NEW: "new", CHANGED: "changed", FIX: "fix", REMOVED: "removed" };

  function open(data) {
    let backdrop = el("div", "cl-backdrop");
    backdrop.id = "cronus-changelog-backdrop";
    backdrop.setAttribute("role", "dialog");
    backdrop.setAttribute("aria-modal", "true");

    let card = el("div", "cl-card");
    let head = el("div", "cl-head");
    head.appendChild(el("div", "cl-eyebrow", t("changelog.whatsNew", "WHAT'S NEW")));
    let title = el("div", "cl-title", "Cronus Launcher " + (data.version || ""));
    title.id = "cronus-changelog-title";
    head.appendChild(title);
    card.appendChild(head);

    let body = el("div", "cl-body");
    (data.notes || []).forEach(function (note) {
      let row = el("div", "cl-row");
      let kind = String(note.kind || "").toUpperCase();
      let lower = ICON_KINDS[kind] || "changed";
      let badge = el("span", "cl-badge cl-badge-" + lower);
      badge.appendChild(el("span", "cl-badge-icon"));
      badge.appendChild(el("span", "", t("changelog." + lower, lower.toUpperCase())));
      row.appendChild(badge);
      row.appendChild(el("span", "cl-text", String(note.text || "")));
      body.appendChild(row);
    });
    card.appendChild(body);

    let foot = el("div", "cl-foot");
    if (data.url) {
      let link = el("a", "cl-link", t("changelog.releaseNotes", "Full release notes"));
      link.href = data.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      foot.appendChild(link);
    }
    let ok = el("button", "btn good cl-ok", t("changelog.gotIt", "Got it"));
    ok.type = "button";
    ok.onclick = function () {
      post("/api/changelog/seen", { version: data.version }).catch(function () {});
      backdrop.remove();
    };
    foot.appendChild(ok);
    card.appendChild(foot);
    backdrop.appendChild(card);
    document.body.appendChild(backdrop);
  }

  function boot() {
    get("/api/changelog").then(function (data) {
      if (!data || data.already_seen || !data.version || !Array.isArray(data.notes) || !data.notes.length) return;
      try { open(data); } catch (e) {}
    }).catch(function () {});
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () { setTimeout(boot, 80); });
  } else {
    setTimeout(boot, 80);
  }
}
