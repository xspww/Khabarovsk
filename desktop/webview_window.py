from __future__ import annotations

import ctypes
import functools
import os
import signal
import sys
from collections.abc import Callable
from typing import Any, NamedTuple

from core import flog_kv
from desktop.console_icon import APP_ICON_FILE
from domain.theme import DEFAULT_THEME, color as theme_color, set_theme, theme_ids
from infra.app_paths import APP_DATA_DIR, APP_NAME, APP_ROOT_DIR, CACHE_DIR, resource_path

# Evergreen WebView2 bootstrapper (~2MB downloader, Microsoft official).
# Installed silently on first launch when missing so every machine gets the
# real embedded window instead of the browser fallback.
WEBVIEW2_BOOTSTRAPPER_URL = "https://go.microsoft.com/fwlink/p/?LinkId=2124703"
_WEBVIEW2_INSTALL_TIMEOUT_SECONDS = 300.0
_WEBVIEW2_MAX_DOWNLOAD_BYTES = 10 * 1024 * 1024
_WEBVIEW2_CLIENT_KEY = "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
_WEBVIEW2_PROMPT_FLAG = os.path.join(APP_DATA_DIR, "webview2_install_prompted")


def _read_webview2_version() -> str:
    """Return the installed WebView2 Runtime version, or '' when missing.

    Pure registry read (HKLM/HKCU, 64/32-bit views). Works frozen or not,
    never raises, cheap enough to run on every boot.
    """
    try:
        import winreg
    except Exception:
        return ""
    base = "SOFTWARE\\Microsoft\\EdgeUpdate\\Clients\\" + _WEBVIEW2_CLIENT_KEY
    base_x86 = "SOFTWARE\\WOW6432Node\\Microsoft\\EdgeUpdate\\Clients\\" + _WEBVIEW2_CLIENT_KEY
    roots_keys = (
        (winreg.HKEY_LOCAL_MACHINE, base),
        (winreg.HKEY_LOCAL_MACHINE, base_x86),
        (winreg.HKEY_CURRENT_USER, base),
    )
    for root, subkey in roots_keys:
        for view in (0, winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                flags = winreg.KEY_READ | view if view else winreg.KEY_READ
                with winreg.OpenKey(root, subkey, 0, flags) as key:
                    version, _ = winreg.QueryValueEx(key, "pv")
                if str(version or "").strip():
                    return str(version).strip()
            except Exception:
                continue
    return ""


def _webview2_prompted_before() -> bool:
    try:
        return os.path.exists(_WEBVIEW2_PROMPT_FLAG)
    except Exception:
        return True


def _mark_webview2_prompted() -> None:
    try:
        os.makedirs(os.path.dirname(_WEBVIEW2_PROMPT_FLAG), exist_ok=True)
        with open(_WEBVIEW2_PROMPT_FLAG, "w", encoding="utf-8") as handle:
            handle.write("1")
    except Exception:
        "intentional: ignore exception"


def _download_webview2_bootstrapper() -> str:
    """Download the Evergreen bootstrapper. Returns the exe path or ''."""
    try:
        import urllib.request
    except Exception as exc:
        flog_kv("MAIN", "desktop_webview_download_unavailable", "warning", error=str(exc))
        return ""
    try:
        target_dir = os.path.join(CACHE_DIR, "webview2_bootstrapper")
        os.makedirs(target_dir, exist_ok=True)
        target = os.path.join(target_dir, "MicrosoftEdgeWebview2Setup.exe")
    except Exception as exc:
        flog_kv("MAIN", "desktop_webview_download_dir_failed", "warning", error=str(exc))
        return ""
    try:
        req = urllib.request.Request(
            WEBVIEW2_BOOTSTRAPPER_URL,
            headers={"User-Agent": "CronusLauncher"},
        )
        with urllib.request.urlopen(req, timeout=60.0) as resp:
            chunks = []
            received = 0
            while True:
                piece = resp.read(256 * 1024)
                if not piece:
                    break
                received += len(piece)
                if received > _WEBVIEW2_MAX_DOWNLOAD_BYTES:
                    flog_kv("MAIN", "desktop_webview_download_too_large", "warning", received=received)
                    return ""
                chunks.append(piece)
        with open(target, "wb") as handle:
            for piece in chunks:
                handle.write(piece)
        return target
    except Exception as exc:
        flog_kv("MAIN", "desktop_webview_download_failed", "warning", error=str(exc))
        return ""


def _install_webview2_runtime(setup_path: str) -> bool:
    """Run the bootstrapper silently. Returns True on exit code 0."""
    try:
        import subprocess
    except Exception as exc:
        flog_kv("MAIN", "desktop_webview_install_unavailable", "warning", error=str(exc))
        return False
    try:
        flog_kv("MAIN", "desktop_webview_install_start")
        proc = subprocess.run(
            [setup_path, "/silent", "/install"],
            timeout=_WEBVIEW2_INSTALL_TIMEOUT_SECONDS,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        ok = int(getattr(proc, "returncode", 1) or 1) == 0
        flog_kv("MAIN", "desktop_webview_install_done", ok=ok)
        return ok
    except Exception as exc:
        flog_kv("MAIN", "desktop_webview_install_failed", "warning", error=str(exc))
        return False


def _ensure_webview2_runtime() -> str:
    """Return the runtime version, installing it first when missing.

    One-time Yes/No prompt, then download + silent install + recheck.
    Returns '' when the user declines, is offline, or the install fails,
    in which case the caller falls back to the system browser.
    """
    version = _read_webview2_version()
    if version:
        return version
    if _webview2_prompted_before():
        return ""
    _mark_webview2_prompted()
    try:
        choice = ctypes.windll.user32.MessageBoxW(
            None,
            "Microsoft Edge WebView2 Runtime was not found on this PC.\n\n"
            "Install it now (one-time download, needs internet)?\n"
            "Otherwise the dashboard opens in your browser instead.",
            f"{APP_NAME} - WebView2 Runtime missing",
            0x00000004 | 0x00000040,  # MB_YESNO | MB_ICONINFORMATION
        )
    except Exception:
        return ""
    if int(choice or 0) != 6:  # IDYES
        flog_kv("MAIN", "desktop_webview_install_declined")
        return ""
    setup_path = _download_webview2_bootstrapper()
    if not setup_path:
        return ""
    _install_webview2_runtime(setup_path)
    version = _read_webview2_version()
    if version:
        flog_kv("MAIN", "desktop_webview_runtime_ready", version=version)
    else:
        flog_kv("MAIN", "desktop_webview_runtime_still_missing", "warning")
    return version


def _resolve_stdlib_executors() -> None:
    """Force-resolve PEP 810 lazy stdlib executors before Qt gets involved.

    Python 3.15 declares ThreadPoolExecutor/ProcessPoolExecutor as
    `lazy from` names. Once shiboken6 (pulled in by any PySide6 import) is
    loaded, touching those names returns a dead `lazy_import` placeholder
    instead of resolving -- so `QtWebView2Widget(...)` dies in its
    constructor with `TypeError: 'lazy_import' object is not callable`
    and the app silently falls back to the system browser. Importing the
    real submodules and rebinding the names up-front avoids the trap.
    Never raises.
    """
    try:
        import concurrent.futures as _cf
        import concurrent.futures.process as _process_mod
        import concurrent.futures.thread as _thread_mod

        _cf.ThreadPoolExecutor = _thread_mod.ThreadPoolExecutor
        _cf.ProcessPoolExecutor = _process_mod.ProcessPoolExecutor
    except Exception as exc:
        flog_kv("MAIN", "desktop_executors_preresolve_failed", "warning", error=str(exc))


def _webview_data_dir() -> str:
    path = os.path.join(CACHE_DIR, "webview2")
    try:
        os.makedirs(path, exist_ok=True)
    except Exception:
        "intentional: ignore exception"
    return path


def _prepare_webview_env() -> None:
    # Keep Edge WebView2 profile under our cache dir instead of roaming AppData.
    # Must be set before the widget creates its CoreWebView2 environment.
    try:
        data_dir = _webview_data_dir()
        os.environ.setdefault("WEBVIEW2_USER_DATA_FOLDER", data_dir)
    except Exception:
        "intentional: ignore exception"
    # Silence benign Chromium shutdown spam on stderr (e.g.
    # "Failed to unregister class Chrome_WidgetWin_0. Error = 1411"),
    # which is not our error but scares users in the console/updater
    # window every time the app closes. Read by the WebView2 loader when
    # the environment is created, so it must be set here beforehand.
    try:
        prev = str(os.environ.get("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS") or "")
        if "--disable-logging" not in prev:
            os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = (prev + " --disable-logging").strip()
    except Exception:
        "intentional: ignore exception"


def _set_app_user_model_id() -> None:
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Cronus.Launcher.Desktop")
    except Exception:
        "intentional: ignore exception"


def _bundled_kanit_candidates() -> list:
    candidates: list = []
    for name in ("Inter-Regular.ttf", "Inter-Medium.ttf", "Inter-Bold.ttf", "Kanit-Regular.ttf", "Kanit-Medium.ttf"):
        for base in (
            resource_path("assets", "fonts", name),
            os.path.join(APP_ROOT_DIR, "assets", "fonts", name),
        ):
            if base and base not in candidates:
                candidates.append(base)
    return candidates


def _kanit_fonts_ready(qfontdb: Any) -> bool:
    try:
        families = qfontdb.families()
    except Exception:
        return False
    return "Inter" in families and "Kanit" in families


def _load_font_candidate(qfontdb: Any, path: str) -> bool:
    try:
        if not path or not os.path.exists(path):
            return False
        font_id = qfontdb.addApplicationFont(path)
        return int(font_id) >= 0
    except Exception as exc:
        flog_kv("MAIN", "desktop_font_load_failed", "warning", path=path, error=str(exc))
        return False


def _load_bundled_kanit_fonts() -> bool:
    try:
        from PySide6.QtGui import QFontDatabase
    except Exception as exc:
        flog_kv("MAIN", "desktop_font_qt_unavailable", "debug", error=str(exc))
        return False
    if _kanit_fonts_ready(QFontDatabase):
        return True
    loaded_any = False
    for path in _bundled_kanit_candidates():
        if _load_font_candidate(QFontDatabase, path):
            loaded_any = True
    try:
        if "Inter" not in QFontDatabase.families():
            return False
    except Exception:
        return False
    if loaded_any:
        from core import flog

        flog("[MAIN] Bundled Inter/Kanit fonts loaded for Qt widgets")
    return True


def _webview2_preflight() -> bool:
    """Synchronously force the .NET/WebView2 load before creating any widget.

    QtWebView2Widget initializes async (QTimer.singleShot -> _init_webview),
    so a broken frozen layout (missing lib/*.dll) only surfaces as a dead
    black window + thread tracebacks. Preflight turns that into a clean
    False here, and the caller falls back to the system browser instead.
    """
    try:
        from qtwebview2._dotnet_bridge import load_dotnet_env
    except Exception as exc:
        flog_kv("MAIN", "desktop_webview_preflight_unavailable", "warning", error=str(exc))
        return False
    try:
        load_dotnet_env()
        return True
    except Exception as exc:
        flog_kv("MAIN", "desktop_webview_preflight_failed", "warning", error=str(exc))
        return False


def _shell_qss(border: bool) -> str:
    bg = theme_color("shell_bg")
    edge = f" border: 1px solid {theme_color('shell_border')};" if border else " border: 0px;"
    return (
        "QWidget#CronusWindowShell {"
        f" background: {bg};{edge}"
        " border-radius: 0px;"
        "}"
        f"#CronusWebView {{ background: {bg}; border: 0; }}"
    )


_WM_NCLBUTTONDOWN = 0x00A1
_HTCAPTION = 2


class _QtBindings(NamedTuple):
    QCoreApplication: Any
    Qt: Any
    QTimer: Any
    QEvent: Any
    QFont: Any
    QIcon: Any
    QApplication: Any
    QMainWindow: Any
    QVBoxLayout: Any
    QWidget: Any
    QtWebView2Widget: Any


def _load_qt_bindings() -> _QtBindings | None:
    try:
        from PySide6.QtCore import QCoreApplication, QEvent, Qt, QTimer
        from PySide6.QtGui import QFont, QIcon
        from PySide6.QtWidgets import (
            QApplication,
            QMainWindow,
            QVBoxLayout,
            QWidget,
        )
        from qtwebview2 import QtWebView2Widget
    except Exception as exc:
        flog_kv("MAIN", "desktop_qt_unavailable", "warning", error=str(exc))
        return None
    return _QtBindings(
        QCoreApplication,
        Qt,
        QTimer,
        QEvent,
        QFont,
        QIcon,
        QApplication,
        QMainWindow,
        QVBoxLayout,
        QWidget,
        QtWebView2Widget,
    )


def _toggle_window_maximized(window: Any) -> None:
    if window.isMaximized():
        window.showNormal()
    else:
        window.showMaximized()


def _begin_window_drag(window: Any) -> None:
    if os.name != "nt":
        return
    try:
        hwnd = int(window.winId())
        user32 = ctypes.windll.user32
        user32.ReleaseCapture()
        user32.SendMessageW(
            ctypes.c_void_p(hwnd),
            ctypes.c_uint(_WM_NCLBUTTONDOWN),
            ctypes.c_size_t(_HTCAPTION),
            ctypes.c_ssize_t(0),
        )
    except Exception as exc:
        flog_kv("MAIN", "desktop_title_drag_failed", "debug", error=str(exc))


def _dispatch_window_action(window: Any, action: str) -> bool:
    if window is None:
        return False
    name = str(action or "").strip().lower()
    try:
        if name == "drag":
            _begin_window_drag(window)
        elif name == "minimize":
            window.showMinimized()
        elif name == "toggle-maximize":
            _toggle_window_maximized(window)
        elif name == "close":
            window.close()
        else:
            return False
    except Exception as exc:
        flog_kv(
            "MAIN",
            "desktop_window_action_failed",
            "warning",
            action=name,
            error=str(exc),
        )
        return False
    return True


def _make_rounded_window_class(qt: _QtBindings) -> type:
    QMainWindow = qt.QMainWindow

    class RoundedMainWindow(QMainWindow):
        # NOTE: no QBitmap mask here. WebView2 is a native HWND child and
        # cannot be clipped by a Qt mask (airspace). Window is square
        # (no rounding): DWM DONOTROUND + Qt radius 0. The visible 1px
        # border is drawn by the Qt shell only. The web `.app` stays flat
        # (border 0 / radius 0) so there is exactly one outer edge.
        # This also removes a full-mask repaint on every resize (CPU win).
        def changeEvent(self, event):
            try:
                QEvent = qt.QEvent
            except Exception:
                QEvent = None
            try:
                if QEvent is not None and event.type() == QEvent.Type.WindowStateChange:
                    sync = getattr(self, "_cronus_sync_chrome", None)
                    if callable(sync):
                        sync(bool(self.isMaximized()))
            except Exception:
                "intentional: ignore exception"
            super().changeEvent(event)

    return RoundedMainWindow


def _apply_windows_rounded_corners(qwindow: Any, maximized: bool = False) -> None:
    if os.name != "nt":
        return
    try:
        hwnd = int(qwindow.winId())
        # Square window: DONOTROUND (1) in both states. Maximized
        # frameless windows must not round either, otherwise DWM
        # leaves a gap / cut border at the screen edges.
        _ = maximized
        preference = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd),
            ctypes.c_uint(33),
            ctypes.byref(preference),
            ctypes.sizeof(preference),
        )
    except Exception as exc:
        flog_kv("MAIN", "desktop_rounded_corner_unavailable", "debug", error=str(exc))


def _eval_page_js(view: Any, script: str) -> None:
    # WebView2 JS bridge: only evaluate_js exists (ExecuteScriptAsync
    # queued pre-init). Guard is_ready so a pre-init call is skipped
    # instead of raising inside the bridge.
    try:
        if bool(getattr(view, "is_ready", False)):
            view.evaluate_js(script)
    except Exception:
        "intentional: ignore exception"


def _apply_shell_theme(window: Any, container: Any, view: Any, theme_id: str) -> bool:
    """Apply a theme id to the Qt shell and the Python palette."""
    try:
        set_theme(str(theme_id))
    except ValueError:
        return False
    bg = theme_color("shell_bg")
    try:
        window.setStyleSheet(f"QMainWindow {{ background: {bg}; }}")
    except Exception:
        "intentional: ignore exception"
    try:
        container.setStyleSheet(_shell_qss(not bool(window.isMaximized())))
    except Exception:
        "intentional: ignore exception"
    try:
        view.setStyleSheet(f"#CronusWebView {{ background: {bg}; border: 0; }}")
    except Exception:
        "intentional: ignore exception"
    return True


def _saved_theme() -> str:
    try:
        from config.store import ConfigManager

        saved = str(ConfigManager().get("theme", DEFAULT_THEME) or DEFAULT_THEME)
        if saved in theme_ids():
            return saved
    except Exception as exc:
        flog_kv("MAIN", "desktop_theme_load_failed", "debug", error=str(exc))
    return DEFAULT_THEME


def _sync_chrome(window: Any, container: Any, view: Any, maximized: bool) -> None:
    try:
        container.setStyleSheet(_shell_qss(not maximized))
    except Exception:
        "intentional: ignore exception"
    _apply_windows_rounded_corners(window, maximized=maximized)
    _eval_page_js(
        view,
        "try{document.documentElement.classList.toggle"
        "('cronus-maximized', %s)}catch(e){}"
        % ("true" if maximized else "false"),
    )


def _build_qt_app(qt: _QtBindings) -> tuple[Any, Any]:
    _set_app_user_model_id()
    try:
        qt.QCoreApplication.setApplicationName(APP_NAME)
        qt.QCoreApplication.setOrganizationName("Cronus")
    except Exception:
        "intentional: ignore exception"
    app_qt = qt.QApplication.instance() or qt.QApplication(sys.argv[:1])
    kanit_ok = _load_bundled_kanit_fonts()
    try:
        if kanit_ok:
            app_qt.setFont(qt.QFont("Inter", 9))
    except Exception as exc:
        flog_kv("MAIN", "desktop_font_apply_failed", "debug", error=str(exc))
    icon_path = resource_path("assets", APP_ICON_FILE)
    icon = qt.QIcon(icon_path) if os.path.exists(icon_path) else qt.QIcon()
    if not icon.isNull():
        app_qt.setWindowIcon(icon)
    return app_qt, icon


def _build_main_window(
    qt: _QtBindings,
    url: str,
    icon: Any,
) -> tuple[Any, Any, Any]:
    window = _make_rounded_window_class(qt)()
    window.setWindowTitle(APP_NAME)
    window.setWindowFlags(qt.Qt.WindowType.Window | qt.Qt.WindowType.FramelessWindowHint)
    # Opaque shell: WebView2 is a native HWND child and cannot be
    # clipped by a translucent Qt mask (airspace). Translucency caused
    # the buggy fringe/black corners. Outer rounding comes from DWM only.
    window.setAttribute(qt.Qt.WidgetAttribute.WA_TranslucentBackground, False)
    window.setStyleSheet(f"QMainWindow {{ background: {theme_color('shell_bg')}; }}")
    if not icon.isNull():
        window.setWindowIcon(icon)

    def _window_action(action: str) -> bool:
        return _dispatch_window_action(window, action)

    def _set_theme(theme_id: str) -> bool:
        # `container` is created below before any JS bridge call can arrive.
        return _apply_shell_theme(window, container, view, str(theme_id))

    # Opaque WebView2 view: no translucency, no alpha compositing.
    # This is the main RAM/CPU win vs the old transparent QWebEngineView.
    # The HTML title bar drives frameless window ops through js_apis.
    view = qt.QtWebView2Widget(
        parent=window,
        url=str(url or ""),
        js_apis={"windowAction": _window_action, "setTheme": _set_theme},
    )
    view.setObjectName("CronusWebView")
    view.setStyleSheet(f"#CronusWebView {{ background: {theme_color('shell_bg')}; border: 0; }}")
    container = qt.QWidget(window)
    container.setObjectName("CronusWindowShell")
    container.setAttribute(qt.Qt.WidgetAttribute.WA_StyledBackground, True)
    # Single outer edge: Qt draws the 1px border, square corners.
    # The web `.app` is flat (no border / radius / inset ring).
    container.setStyleSheet(_shell_qss(border=True))
    return window, view, container


def _install_shell_layout(
    qt: _QtBindings,
    window: Any,
    container: Any,
    view: Any,
) -> None:
    # NOTE: the webview is inset by 1px so it never paints over the outer
    # ring. QSS border-radius does not clip child widgets, so without
    # this the web canvas would cover the border.
    layout = qt.QVBoxLayout(container)
    layout.setContentsMargins(1, 1, 1, 1)
    layout.setSpacing(0)
    layout.addWidget(view, 1)
    window.setCentralWidget(container)


def _show_window(
    qt: _QtBindings,
    window: Any,
    app_qt: Any,
    on_first_show: Callable[[], None] | None,
) -> None:
    # Initial size matched to the Storm Launcher reference screenshot
    # (compact ~4:3 login window, not wide 1280x820).
    window.resize(1124, 843)
    window.setMinimumSize(966, 659)
    try:
        screen = app_qt.primaryScreen()
        if screen is not None:
            geo = screen.availableGeometry()
            window.move(geo.center() - window.rect().center())
    except Exception:
        "intentional: ignore exception"
    _apply_windows_rounded_corners(window)
    window.show()
    window.raise_()
    window.activateWindow()
    try:
        if callable(on_first_show):
            on_first_show()
    except Exception:
        "intentional: ignore exception"
    _apply_windows_rounded_corners(window)


class _DesktopRuntime:
    def __init__(
        self,
        farm: Any,
        shutdown_event: Any,
        title_timer: Any,
        app_qt: Any,
    ) -> None:
        self.farm = farm
        self.shutdown_event = shutdown_event
        self.title_timer = title_timer
        self.app_qt = app_qt
        self.shutting_down = False
        self.title_running = False
        self.page_resync = False

    def stop(self, reason: str = "desktop_shutdown") -> None:
        if self.shutting_down:
            return
        self.shutting_down = True
        try:
            self.shutdown_event.set()
        except Exception:
            "intentional: ignore exception"
        try:
            self.title_timer.stop()
        except Exception:
            "intentional: ignore exception"
        # Fast close: window is already gone, never block on the full
        # graceful stop() (sequential 2s joins = 10s+ hang). stop_fast()
        # signals workers, kills Roblox, persists runtime, releases the
        # guard — daemon threads die with the process exit in run_desktop.
        try:
            if self.farm is not None and bool(getattr(self.farm, "running", False)):
                fast_stop = getattr(self.farm, "stop_fast", None)
                if callable(fast_stop):
                    fast_stop()
                else:
                    self.farm.stop()
        except Exception as exc:
            flog_kv("MAIN", "desktop_shutdown_stop_farm_failed", "warning", reason=reason, error=str(exc))
        try:
            from desktop.instance_guard import _clear_instance_state

            _clear_instance_state()
        except Exception:
            "intentional: ignore exception"


def _mark_page_resync(runtime: _DesktopRuntime) -> None:
    # DOMContentLoaded comes from the .NET WebView2 event thread; flag only,
    # the Qt main-thread timer applies the state on its next tick.
    runtime.page_resync = True


def _refresh_title_status(view: Any, window: Any, runtime: _DesktopRuntime) -> None:
    if runtime.shutting_down:
        return
    if runtime.page_resync:
        runtime.page_resync = False
        _resync_page_state(view, window, runtime)
    try:
        running = bool(getattr(runtime.farm, "running", False))
    except KeyboardInterrupt:
        runtime.stop("ctrl_c")
        try:
            runtime.app_qt.quit()
        except Exception:
            "intentional: ignore exception"
        return
    except Exception:
        running = False
    if running == runtime.title_running:
        return
    runtime.title_running = running
    _eval_page_js(
        view,
        "try{window.CronusTitleBar&&window.CronusTitleBar.setRunning(%s)}"
        "catch(e){}" % ("true" if running else "false"),
    )


def _resync_page_state(view: Any, window: Any, runtime: _DesktopRuntime) -> None:
    _eval_page_js(
        view,
        "try{"
        "document.documentElement.classList.toggle('cronus-maximized', %s);"
        "window.CronusTitleBar&&window.CronusTitleBar.setRunning(%s);"
        "}catch(e){}"
        % (
            "true" if bool(window.isMaximized()) else "false",
            "true" if bool(runtime.title_running) else "false",
        ),
    )


def _log_ctrl_c() -> None:
    from core import flog as _flog

    _flog("[MAIN] Ctrl+C received - closing desktop window")


def _handle_sigint(_signum: Any, _frame: Any, runtime: _DesktopRuntime) -> None:
    _log_ctrl_c()
    runtime.stop("ctrl_c")
    runtime.app_qt.quit()


class DesktopWindow:
    """Deep module: owns the desktop window behind a small interface.

    Interface:
      run(url, farm, shutdown_event, on_first_show) -> bool

    Hides: QApplication, WebView2 widget, HTML title-bar bridge, DWM
    rounding, fonts, icons, timers, SIGINT. No QWebEngine anywhere.
    """

    def run(
        self,
        url: str,
        farm: Any,
        shutdown_event: Any,
        on_first_show: Callable[[], None] | None = None,
    ) -> bool:
        # Must run before any widget construction: see _resolve_stdlib_executors.
        _resolve_stdlib_executors()
        set_theme(_saved_theme())
        runtime_version = _ensure_webview2_runtime()
        if not runtime_version:
            # Clean machine where the user declined / is offline / install
            # failed: bail out early so the caller falls back to the system
            # browser instead of showing a dead black window.
            flog_kv("MAIN", "desktop_webview_runtime_missing", "warning")
            return False
        _prepare_webview_env()
        if not _webview2_preflight():
            return False
        qt = _load_qt_bindings()
        if qt is None:
            return False

        app_qt, icon = _build_qt_app(qt)
        window, view, container = _build_main_window(qt, url, icon)
        _install_shell_layout(qt, window, container, view)
        sync_chrome = functools.partial(_sync_chrome, window, container, view)
        window._cronus_sync_chrome = sync_chrome
        sync_chrome(bool(window.isMaximized()))
        _show_window(qt, window, app_qt, on_first_show)

        title_timer = qt.QTimer(window)
        desktop_runtime = _DesktopRuntime(farm, shutdown_event, title_timer, app_qt)
        title_timer.timeout.connect(
            functools.partial(_refresh_title_status, view, window, desktop_runtime)
        )
        title_timer.start(500)
        window._cronus_title_timer = title_timer
        _refresh_title_status(view, window, desktop_runtime)
        try:
            view.bridge.domContentLoaded.connect(
                functools.partial(_mark_page_resync, desktop_runtime)
            )
        except Exception:
            "intentional: ignore exception"
        from core import flog

        flog("[MAIN] Desktop window running (WebView2)")
        previous_sigint = signal.getsignal(signal.SIGINT)
        try:
            signal.signal(
                signal.SIGINT,
                functools.partial(_handle_sigint, runtime=desktop_runtime),
            )
        except Exception:
            previous_sigint = None
        try:
            app_qt.exec()
        except KeyboardInterrupt:
            _log_ctrl_c()
            desktop_runtime.stop("ctrl_c")
        finally:
            if previous_sigint is not None:
                try:
                    signal.signal(signal.SIGINT, previous_sigint)
                except Exception:
                    "intentional: ignore exception"
            desktop_runtime.stop("desktop_window_closed")
        return True
