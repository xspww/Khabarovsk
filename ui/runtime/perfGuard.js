/* Cronus perf guard (no build step).
 * - Dedupes /game/place fetches with LRU(100) + 10min TTL so table
 *   re-renders don't refetch + re-decode the same thumbnails.
 * - Forces lazy + fixed size on game/avatar imgs to cut layout thrash.
 * - Caps stray popovers to 1. No visual change.
 * - Shared modern helpers for legacy scripts (no imports needed).
 */
"use strict";
{
  // __cronusStore(k,v): quota/private-mode-safe localStorage write.
  window.__cronusStore = function (k, v) {
    try { localStorage.setItem(k, v); } catch (e) {}
  };
  window.__cronusRemove = function (k) {
    try { localStorage.removeItem(k); } catch (e) {}
  };
  // __cronusDebounce(fn,ms): trailing-edge debounce for input handlers.
  window.__cronusDebounce = function (fn, ms) {
    let t = 0;
    return function () {
      let self = this, args = arguments;
      clearTimeout(t);
      t = setTimeout(function () { fn.apply(self, args); }, ms || 150);
    };
  };
  function cronusToken() {
    try {
      let m = document.querySelector('meta[name="cronus-api-token"]');
      return (m && m.content) || "";
    } catch (e) { return ""; }
  }

  // ── /game/place fetch dedupe ──────────────────────────────────────

  const PLACE_TTL = 10 * 60 * 1000;
  const PLACE_MAX = 100;
  const placeCache = new Map();
  const inflight = new Map();

  function placeKey(url) {
    try {
      let u = new URL(url, location.origin);
      let m = u.pathname.match(/\/game\/place\/([^/?#]+)/);
      return m ? m[1] : "";
    } catch (e) { return ""; }
  }

  function prune() {
    let now = Date.now();
    for (let [k, v] of placeCache) {
      if (now - v.ts > PLACE_TTL) placeCache.delete(k);
    }
    while (placeCache.size > PLACE_MAX) {
      let first = placeCache.keys().next();
      if (first.done) break;
      placeCache.delete(first.value);
    }
  }

  function placeJsonResponse(data) {
    return new Response(JSON.stringify(data), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  }

  function placeCached(pid) {
    let hit = placeCache.get(pid);
    if (hit && Date.now() - hit.ts < PLACE_TTL)
      return Promise.resolve(placeJsonResponse(hit.data));
    return null;
  }

  function placeWaitFor(promise) {
    return promise.then(function (d) { return placeJsonResponse(d); });
  }

  function storePlace(pid, resp, data) {
    inflight.delete(pid);
    if (data) {
      placeCache.set(pid, { data: data, ts: Date.now() });
      prune();
    }
    return { resp: resp, data: data };
  }

  function loadPlace(origFetch, url, opt, pid) {
    // Single parse: one clone().json() feeds both cache and waiters.
    let dp = origFetch(url, opt).then(function (r) {
      return r.clone().json().catch(function () { return null; })
        .then(function (d) { return storePlace(pid, r, d); });
    }).catch(function (e) { inflight.delete(pid); throw e; });
    inflight.set(pid, dp.then(function (x) { return x.data; }));
    return dp.then(function (x) { return x.resp; });
  }

  function hasCronusToken(opt) {
    if (!(opt && opt.headers)) return false;
    if (typeof opt.headers.has === "function")
      return opt.headers.has("X-Cronus-Token");
    return !!opt.headers["X-Cronus-Token"];
  }

  function addCronusToken(opt, tok) {
    opt = opt || {};
    if (opt.headers && typeof opt.headers.set === "function") {
      opt.headers.set("X-Cronus-Token", tok);
      return opt;
    }
    opt.headers = Object.assign({}, opt.headers, { "X-Cronus-Token": tok });
    return opt;
  }

  function sameOriginApi(url, opt) {
    try {
      let u = new URL(url, location.origin);
      if (u.origin !== location.origin) return opt;
      if (hasCronusToken(opt)) return opt;
      let tok = cronusToken();
      return tok ? addCronusToken(opt, tok) : opt;
    } catch (e) { return opt; }
  }

  function fetchUrl(url) {
    return String((typeof url === "string" ? url : (url && url.url)) || "");
  }

  function fetchMethod(opt) {
    return String((opt && opt.method) || "GET").toUpperCase();
  }

  function guardFetch(origFetch, url, opt) {
    try {
      let s = fetchUrl(url);
      // Converge the 6 per-file api() copies: same-origin /api/... calls that
      // forgot X-Cronus-Token get it here. Never overrides an explicit one.
      if (s.indexOf("/api/") >= 0) opt = sameOriginApi(s, opt);
      let pid = s.indexOf("/game/place/") >= 0 ? placeKey(s) : "";
      if (!pid || fetchMethod(opt) !== "GET") return origFetch(url, opt);
      prune();
      let hit = placeCached(pid);
      if (hit) return hit;
      if (inflight.has(pid)) return placeWaitFor(inflight.get(pid));
      return loadPlace(origFetch, url, opt, pid);
    } catch (e) {
      return origFetch(url, opt);
    }
  }

  function installFetchGuard() {
    let origFetch = window.fetch.bind(window);
    window.fetch = function (url, opt) {
      return guardFetch(origFetch, url, opt);
    };
  }

  try { installFetchGuard(); } catch (e) {}

  function handleAdded(root) {
    try {
      let imgs = root.querySelectorAll
        ? root.querySelectorAll("img.game-thumb,img.avatar-img,img.map-thumb,img.ogame-thumb")
        : [];
      for (let im of imgs) {
        try {
          if (im.loading !== "lazy") im.loading = "lazy";
          if (im.decoding !== "async") im.decoding = "async";
          if (!im.width) im.width = 27;
          if (!im.height) im.height = 27;
        } catch (e) {}
      }
    } catch (e) {}
  }
  function capPopovers() {
    try {
      let existing = document.querySelectorAll(".online-popover");
      for (let i = 1; i < existing.length; i++) {
        try { existing[i].remove(); } catch (e) {}
      }
    } catch (e) {}
  }
  try {
    let _pgQueued = false;
    let mo = new MutationObserver(function () {
      if (_pgQueued || document.hidden) return;
      _pgQueued = true;
      (window.requestAnimationFrame || setTimeout)(function () {
        _pgQueued = false;
        try {
          if (document.hidden) return;
          handleAdded(document.documentElement);
          capPopovers();
        } catch (e) {}
      });
    });
    mo.observe(document.documentElement, { childList: true, subtree: true });
  } catch (e) {}

  // ── Resource monitor (sidebar) ───────────────────────────────────
  // Static mode: no animation anywhere. New data redraws instantly.

  function byId(id) { return document.getElementById(id); }

  function clampPct(v) {
    v = Number(v);
    if (!isFinite(v)) return 0;
    return Math.max(0, Math.min(100, v));
  }

  function setText(id, value) {
    let el = byId(id);
    if (el) el.textContent = value;
  }

  function setBar(id, pct) {
    let bar = byId(id);
    if (bar) bar.style.width = clampPct(pct) + "%";
  }

  function renderResources(host, data) {
    let cpu = clampPct(data.cpu_percent);
    let ram = clampPct(data.ram_percent);
    let virtual = clampPct(data.virt_percent);
    setText("res-cpu-pct", Math.round(cpu) + "%");
    setText("res-ram-pct", Math.round(ram) + "%");
    setText("res-virt-pct", Math.round(virtual) + "%");
    setBar("res-cpu-bar", cpu);
    setBar("res-ram-bar", ram);
    setBar("res-virt-bar", virtual);
    host.classList.remove("is-stale");
  }

  function pollResources(host, state) {
    if (state.inFlight || document.hidden) return;
    state.inFlight = true;
    fetch("/api/system/resources")
      .then(function (response) {
        if (!response.ok) throw new Error("HTTP " + response.status);
        return response.json();
      })
      .then(function (data) {
        if (data && data.ok !== false) renderResources(host, data);
        else host.classList.add("is-stale");
      })
      .catch(function () {
        host.classList.add("is-stale");
      })
      .finally(function () {
        state.inFlight = false;
      });
  }

  function initResourceMonitor() {
    let host = byId("side-resources");
    if (!host || host.dataset.resMonitorWired === "1") return;
    host.dataset.resMonitorWired = "1";
    let state = { inFlight: false };
    pollResources(host, state);
    setInterval(function () { pollResources(host, state); }, 2000);
    document.addEventListener("visibilitychange", function () {
      if (!document.hidden) pollResources(host, state);
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initResourceMonitor);
  else initResourceMonitor();
}
