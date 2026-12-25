# ui/: Dashboard frontend (no build step, plain ESM + CSS)

The file `desktop/ui_dashboard.py` serves this folder at `/` and `/ui/`. The server sends `no-store` headers through middleware in `main.py`. The UI calls `api_routes/*` through `runtime/api.js`. This folder has no `__init__.py` and holds web assets, not a Python package.

| Path | Does what | Connects to |
| ---- | --------- | ----------- |
| `index.html` | Single-page shell (START btn, nav, token/version placeholders). | `app.js`, `desktop/webview_window.py` hosts it. |
| `titlebar.js` | Web-drawn title bar (desktop WebView2 only): drag + window controls via `qtwebview2` bridge. | `styles/titlebar.css`, `desktop/webview_window.py`. |
| `app.js` | ESM entry → `components/customSelect.js`, `app/dashboard.js`. |  |
| `dashboard.css` | Legacy bundle (real styles live in `styles/`). |  |
| `app/dashboard.js` | Main dashboard logic (search, filters, START). | `runtime/api.js`, `components/accountsTable.js`. |
| `components/accountsTable.js` | `#/STATUS/USERNAME/GAME/DESCRIPTION` table + empty state. | `api_routes/accounts_routes.py`. |
| `components/customSelect.js` | Custom select widget. |  |
| `components/feedback.js` | Toasts/modals. |  |
| `components/icons.js` | Icon set. |  |
| `events/bindings.js` | DOM event bindings. |  |
| `panels/settingsPanels.js` | Configuration panels. | `api_routes/config_routes.py`, `api_routes/settings_state.py`. |
| `panels/ramExtra.js` | Extra RAM panel. | `api_routes/performance_routes.py`. |
| `runtime/api.js` | Fetch client for all routes. | `api_routes/*`. |
| `runtime/status.js` | Status pills (Online/Queued/Finished/Captcha/Banned/… + Running timer). | `runtime/runtime_view_model.py` via `runtime_routes.py`. |
| `runtime/accountStatus.js` | Per-account status chips. |  |
| `runtime/gamesManager.js` | Game library UI (assignment toast reports live switching). | `api_routes/games_routes.py` + `domain/games.py`. |
| `runtime/executorCompatibility.js` | Executor compat badge + wait-for-patch hold banner. | `services/executor_compatibility.py` via `system_routes.py`. |
| `runtime/cronusManager.js` | Client version/install card. | `services/roblox_install_manager.py` via `system_routes.py`. |
| `runtime/robloxSettingsCard.js` | Graphics/FPS card. | `services/performance_settings.py` via `performance_routes.py`. |
| `runtime/perfGuard.js` | Live CPU/RAM/VIRTUAL graphs. | `services/resource_monitor.py` via `system_routes.py`. |
| `runtime/updateNotice.js` | Update toast. | `services/app_version_check.py`, `services/app_updater.py`. |
| `runtime/customUi.js` | Misc UI extracted from `ui_dashboard.py`. |  |
| `runtime/hoverScrollbar.js`, `runtime/zoomLock.js` | Scroll/zoom polish. |  |
| `runtime/sidebarFlyout.js` | Collapse the sidebar to an icon rail; hover shows a compact label tooltip. | `styles/sidebar-collapse.css`. |
| `styles/*.css` (12) | Split theme: `tokens`, `base-layout`, `controls-tables`, `accounts-dashboard`, `cards-modals-responsive`, etc. |  |
| `styles/tokens.css` | Single source of truth for all colors: `:root` dark palette + `[data-theme="..."]` blocks. | `runtime/theme.js`, `domain/theme.py` |
| `runtime/theme.js` | Central theme controller: applies `data-theme`, persists selection, syncs the Qt shell via `window.qtwebview2.api.setTheme`, emits `cronus:themechange`. | `styles/tokens.css`, `desktop/ui_dashboard.py`, `desktop/webview_window.py` |
| `styles/sidebar-collapse.css` | Collapsed icon rail, account-count pill, vertical Session card, compact hover label. | `runtime/sidebarFlyout.js`. |
| `styles/titlebar.css` | Custom web title bar layout/colors/buttons (hidden in browser fallback). | `titlebar.js`, `index.html`. |
| `fonts/` | `woff2` webfonts (sources: `assets/fonts/` + `OFL.txt`). |  |

### Color tokens / Theme

All colors live in one place: `styles/tokens.css` (`:root` = default dark theme, plus `[data-theme="id"]` blocks). Component CSS uses `var(--token)` exclusively; `styles/theme-overrides.css` only overrides components and never re-declares tokens. Python-side colors live in `domain/theme.py` and mirror the same theme ids.

To change a color: edit its token in `styles/tokens.css` and matching entry in `domain/theme.py`. To add a theme:
1. Add a `[data-theme="my-theme"]` block in `styles/tokens.css` overriding only the tokens that differ.
2. Register `"my-theme"` in `THEMES` in `runtime/theme.js` and `THEMES` in `domain/theme.py`.
3. Add an `<option value="my-theme">` to the Theme select in `index.html` (`cronus-theme-card`) and its label to `runtime/language.js`.
4. Select it in Cronus Manager → Appearance, or with `window.CronusTheme.set("my-theme")`.

After editing CSS/JS, bump the corresponding `?v=` cache buster (see `AGENTS.md`).

### Summary

This folder holds the dashboard frontend as plain ESM and CSS. There is no build step. The server serves the UI at `/` and `/ui/` with `no-store` headers. All data comes from `api_routes/*` through `runtime/api.js`.
