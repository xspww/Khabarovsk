/* Central theme controller.
   The palette lives in ui/styles/tokens.css and domain/theme.py.
   To add a theme: add a [data-theme="id"] block to tokens.css, add the id
   to THEMES below, and add the matching colors to domain/theme.py THEMES. */
(function () {
  "use strict";

  const THEMES = ["dark", "light", "thunder-night"];
  const DEFAULT_THEME = "dark";
  const STORAGE_KEY = "cronus_theme";

  function safeGet(key) {
    try { return window.localStorage.getItem(key); } catch (_) { return null; }
  }

  function safeSet(key, value) {
    try { window.localStorage.setItem(key, value); } catch (_) { /* ignore */ }
  }

  function current() {
    const attr = document.documentElement.getAttribute("data-theme");
    return THEMES.includes(attr) ? attr : DEFAULT_THEME;
  }

  function apply(themeId, persist) {
    const id = THEMES.includes(themeId) ? themeId : DEFAULT_THEME;
    document.documentElement.setAttribute("data-theme", id);
    const logo = document.getElementById("cronus-status-icon");
    if (logo)
      logo.src =
        id === "light" ? "/assets/cronus-black.png" : "/assets/cronus-white.png";
    if (persist) safeSet(STORAGE_KEY, id);
    // Keep the native Qt window shell in sync through the typed qtwebview2 bridge.
    const api = window.qtwebview2 && window.qtwebview2.api;
    if (api && typeof api.setTheme === "function") {
      try {
        Promise.resolve(api.setTheme(id)).catch(() => {});
      } catch (_) { /* ignore */ }
    }
    document.dispatchEvent(new CustomEvent("cronus:themechange", { detail: { theme: id } }));
    return id;
  }

  const initial = safeGet(STORAGE_KEY);
  apply(THEMES.includes(initial) ? initial : DEFAULT_THEME, false);

  window.CronusTheme = Object.freeze({
    themes: THEMES.slice(),
    defaultTheme: DEFAULT_THEME,
    current,
    set: (id) => apply(id, true),
    reset: () => apply(DEFAULT_THEME, true),
  });
})();
