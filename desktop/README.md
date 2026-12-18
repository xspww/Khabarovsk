# desktop/: Windows shell (WebView2 + single-instance + console)

This package owns everything that the user sees as a native window. The window includes boot, tray, console, WebView2 hosting, and the backend serve loop. This package serves `ui/` and `assets/` over localhost FastAPI through `run_desktop(app, farm)` in `main.py`.

| File | Does what | Connects to |
| ---- | --------- | ----------- |
| `host.py` | Desktop orchestrator (ex-`desktop_host.py` at root): console window, mutex, backend thread, shutdown. `INSTANCE_TOKEN`, `SHUTDOWN_REQUESTED`, `run_desktop()`. | `main.py:179` (`from desktop.host import …`), `backend_host.py`, `webview_window.py`, `instance_guard.py`, `infra/console_activity.py`. |
| `backend_host.py` | Runs uvicorn on `127.0.0.1` + picks a free port (`desktop/constants.py`). | `host.py`, `main.py` via `host.py`. |
| `webview_window.py` | WebView2 bootstrap + embedded window (uses `infra/app_paths`, `core.flog_kv`, `version.py`). Hosts the HTML title bar and its `windowAction` JS bridge. | `host.py`, `ui/index.html`, `ui/titlebar.js`, `ui/styles/titlebar.css`. |
| `ui_dashboard.py` | Lazy dashboard shell: `get_html_ui()` serves `ui/`. | `main.py:178`, `api_routes/*` HTML route. Root `ui_dashboard.py` shim deleted. |
| `instance_guard.py` | Single-instance socket + mutex (`path_targets_current_exe`). | `host.py`, `webview_window.py`. |
| `console_output.py` | Console capture (`write_line`, `paint`, VT enable). | `main.py` startup banner, `infra/console_activity.py`, `host.py`. |
| `console_icon.py` | Console/tray icon from `assets/cronus_icon.png`. | `host.py`. |
| `constants.py` | Loopback constants (`DEFAULT_PORT`, host). | `backend_host.py`, `webview_window.py`. |

### Summary

This package is the native Windows shell. It guards single instances and runs the backend serve loop. It hosts the WebView2 window with a browser fallback. It also provides console and tray presence.
