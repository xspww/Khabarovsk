from __future__ import annotations

import os
import re
import secrets
import subprocess
import threading
import time
from typing import Any

from fastapi import HTTPException, Request
from fastapi.responses import HTMLResponse

from core import flog_kv
from services.app import startup_manager
from services.account.account_hybrid import audit_event
from services.app.app_version_check import check_app_update
from services.roblox.roblox_multibox import release_multi_roblox_guard
from services.performance.system_metrics import cpu_percent

from .auth import require_api_token
from .context import ApiContext
from .idempotency import begin_idempotent_request_sync, finish_idempotent_request

_COOKIE_RE = re.compile(r'(_\|WARNING:[^\s\'"<>]+|\.ROBLOSECURITY[^\s\'"<>]*)', re.IGNORECASE)
_KV_SECRET_RE = re.compile(r"(?i)\b(cookie|roblosecurity|password)=([^\s]+)")


def _redact_log_line(line: str) -> str:
    text = _COOKIE_RE.sub("[ROBLOX_COOKIE_REDACTED]", str(line or ""))
    return _KV_SECRET_RE.sub(lambda m: f"{m.group(1)}=[REDACTED]", text)


def _tail_log_lines(ctx: ApiContext, limit: int = 300) -> list[str]:
    limit = max(1, min(int(limit or 300), 1000))
    log_file = ctx.get_log_file()
    if not os.path.exists(log_file):
        return []
    try:
        with open(log_file, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()[-limit:]
    except Exception as e:
        flog_kv("API", "log_tail_failed", "warning", error=e)
        return []
    return [_redact_log_line(line.rstrip("\r\n")) for line in lines]


def _api_logs(ctx: ApiContext, request: Request, limit: int = 300) -> dict[str, Any]:
    require_api_token(request, ctx)
    return {
        "ok": True,
        "path": ctx.get_log_file(),
        "lines": _tail_log_lines(ctx, limit),
    }


def _api_clear_logs(ctx: ApiContext, request: Request) -> dict[str, Any]:
    idem = begin_idempotent_request_sync(request, "logs_clear")
    if idem.replay:
        return idem.response
    try:
        log_file = ctx.get_log_file()
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        with open(log_file, "w", encoding="utf-8"):
            pass
    except Exception as e:
        raise HTTPException(500, f"clear log failed: {e}")
    result = {"ok": True, "path": ctx.get_log_file(), "lines": []}
    finish_idempotent_request(idem, result)
    return result


def _api_startup_status(ctx: ApiContext) -> dict[str, Any]:
    from infra import app_paths

    exe = str(app_paths.EXECUTABLE_PATH or "")
    status = startup_manager.shortcut_status(exe)
    status["enabled"] = bool(ctx.cfg_mgr.get("start_on_boot", False))
    status["compiled"] = bool(app_paths.IS_COMPILED)
    return {"ok": True, **status}


async def _api_startup_apply(ctx: ApiContext, request: Request) -> dict[str, Any]:
    from infra import app_paths

    try:
        body = await request.json()
    except Exception:
        body = {}
    enabled = bool((body or {}).get("enabled", False))
    if not app_paths.IS_COMPILED:
        return {"ok": False, "msg": "Source run: startup shortcut needs the compiled exe"}
    exe = str(app_paths.EXECUTABLE_PATH or "")
    result = startup_manager.ensure_shortcut(exe) if enabled else startup_manager.remove_shortcut()
    try:
        audit_event("startup_shortcut", "ok" if result.get("ok") else "failed", f"enabled={enabled}")
    except Exception:
        "intentional: ignore exception"
    return result


def _api_update_check() -> dict[str, Any]:
    # Notify-only (opencode-style): just report, never download/install.
    # The UI must not offer an in-app update for a source checkout;
    # only a packaged executable can replace itself safely.
    from infra import app_paths

    return {**check_app_update(), "compiled": bool(app_paths.IS_COMPILED)}


def _api_app_ready() -> dict[str, Any]:
    # The updater probes this endpoint and matches both PID and version.
    # A generic /api/status response from another local service is not
    # sufficient evidence that the just-launched build is healthy.
    from version import app_display_version

    return {"ok": True, "pid": os.getpid(), "version": app_display_version()}


def _api_update_open() -> dict[str, Any]:
    # The embedded WebView2 window drops window.open() silently,
    # so opening the Releases page must happen here via the OS browser.
    snap = check_app_update()
    url = str(snap.get("latest_url") or "").strip()
    if not snap.get("update_available") or not url:
        return {"ok": False, "msg": "No update available", **snap}
    try:
        import webbrowser

        threading.Thread(
            target=webbrowser.open,
            args=(url,),
            daemon=True,
            name="CronusOpenReleases",
        ).start()
    except Exception as exc:
        return {"ok": False, "msg": f"Could not open browser: {exc}", **snap}
    return {"ok": True, "opened": True, "url": url, **snap}


def _api_update_status(ctx: ApiContext) -> dict[str, Any]:
    return ctx.app_updater.status()


async def _api_update_apply(ctx: ApiContext, request: Request) -> dict[str, Any]:
    body: dict[str, Any] = {}
    try:
        raw = await request.json()
        if isinstance(raw, dict):
            body = raw
    except Exception:
        body = {}
    confirm = bool(body.get("confirm_stop_farm"))
    return ctx.app_updater.start_update(confirm_stop_farm=confirm)


def _api_roblox_install_status(ctx: ApiContext) -> dict[str, Any]:
    return ctx.roblox_installer.status()


def _lua_enabled_for_executor(ctx: ApiContext) -> bool:
    try:
        cfg = ctx.cfg_mgr.snapshot() if hasattr(ctx.cfg_mgr, "snapshot") else {}
        if isinstance(cfg, dict) and "lua_enabled" in cfg:
            return bool(cfg.get("lua_enabled", True))
        return bool(ctx.cfg_mgr.get("lua_enabled", True))
    except Exception:
        return True


def _api_executor_status(ctx: ApiContext) -> dict[str, Any]:
    return ctx.executor_tracker.status()


def _api_executor_check(ctx: ApiContext) -> dict[str, Any]:
    if not _lua_enabled_for_executor(ctx):
        raise HTTPException(409, "Enable Use Lua before using Roblox Executor")
    return ctx.executor_tracker.refresh()


def _api_executor_relaunch_status(ctx: ApiContext) -> dict[str, Any]:
    return ctx.executor_relauncher.status()


def _api_executor_relaunch(ctx: ApiContext) -> dict[str, Any]:
    if not _lua_enabled_for_executor(ctx):
        raise HTTPException(409, "Enable Use Lua before using Roblox Executor")
    return {"ok": ctx.executor_relauncher.retry(), **ctx.executor_relauncher.status()}


def _pick_executor_path() -> str:
    import ctypes
    from ctypes import wintypes

    class OpenFileName(ctypes.Structure):
        _fields_ = [
            ("lStructSize", wintypes.DWORD),
            ("hwndOwner", wintypes.HWND),
            ("hInstance", wintypes.HINSTANCE),
            ("lpstrFilter", wintypes.LPCWSTR),
            ("lpstrCustomFilter", wintypes.LPWSTR),
            ("nMaxCustFilter", wintypes.DWORD),
            ("nFilterIndex", wintypes.DWORD),
            ("lpstrFile", wintypes.LPWSTR),
            ("nMaxFile", wintypes.DWORD),
            ("lpstrFileTitle", wintypes.LPWSTR),
            ("nMaxFileTitle", wintypes.DWORD),
            ("lpstrInitialDir", wintypes.LPCWSTR),
            ("lpstrTitle", wintypes.LPCWSTR),
            ("Flags", wintypes.DWORD),
            ("nFileOffset", wintypes.WORD),
            ("nFileExtension", wintypes.WORD),
            ("lpstrDefExt", wintypes.LPCWSTR),
            ("lCustData", wintypes.LPARAM),
            ("lpfnHook", wintypes.LPVOID),
            ("lpTemplateName", wintypes.LPCWSTR),
            ("pvReserved", wintypes.LPVOID),
            ("dwReserved", wintypes.DWORD),
            ("FlagsEx", wintypes.DWORD),
        ]

    buffer = ctypes.create_unicode_buffer(32768)
    dialog = OpenFileName()
    dialog.lStructSize = ctypes.sizeof(OpenFileName)
    dialog.lpstrFilter = "Executable (*.exe)\0*.exe\0All files\0*.*\0\0"
    dialog.nFilterIndex = 1
    # OPENFILENAMEW expects an LPWSTR pointer.  Assigning the ctypes
    # array directly raises TypeError on Python 3.14 before the dialog
    # can be shown.
    dialog.lpstrFile = ctypes.cast(buffer, wintypes.LPWSTR)
    dialog.nMaxFile = len(buffer)
    dialog.lpstrTitle = "Select Roblox Executor"
    dialog.Flags = 0x00001000 | 0x00000800 | 0x00000004  # FILEMUSTEXIST | PATHMUSTEXIST | EXPLORER
    if ctypes.windll.comdlg32.GetOpenFileNameW(ctypes.byref(dialog)):
        return buffer.value
    return ""


def _api_executor_browse(ctx: ApiContext) -> dict[str, Any]:
    if not _lua_enabled_for_executor(ctx):
        raise HTTPException(409, "Enable Use Lua before using Roblox Executor")
    if getattr(ctx.farm, "running", False):
        raise HTTPException(409, "Stop Auto Rejoin before changing Executor path")
    # FastAPI executes sync endpoints in a worker thread. tkinter requires
    # its Tcl interpreter to run on the main thread, so use the native
    # Windows common dialog instead.
    if os.name != "nt":
        raise HTTPException(500, "Native Executor file picker is only supported on Windows")
    selected = _pick_executor_path()
    if not selected:
        return {"ok": False, "cancelled": True}
    return {"ok": True, "path": selected}


def _dedupe_installed_versions(versions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    # Defensive dedup: same version hash can appear under multiple install
    # roots. The picker only shows version, so identical rows would
    # look like duplicated entries and flicker when the
    # frontend tries to clean them up after paint.
    seen_keys: set[tuple[str, str]] = set()
    deduped: list[dict[str, Any]] = []
    for item in versions:
        key = ("roblox", str(item.get("version") or "").strip().lower())
        if not key[1] or key in seen_keys:
            continue
        seen_keys.add(key)
        deduped.append(item)
    return deduped


def _is_latest_version(latest_version: str, version: str, index: int) -> bool:
    if latest_version:
        return version.lower() == latest_version
    return index == 0


def _version_row(item: dict[str, Any], is_latest: bool) -> dict[str, Any]:
    return {
        "version": str(item.get("version") or "").strip(),
        "path": str(item.get("path") or ""),
        "root": str(item.get("root") or ""),
        "modified": float(item.get("modified") or 0),
        "is_latest": is_latest,
        "source": "roblox",
        "launcher": "Roblox",
        "launcher_path": "",
        "launcher_version": "",
    }


def _version_items(
    versions: list[dict[str, Any]], latest_version: str
) -> list[dict[str, Any]]:
    items = []
    for index, item in enumerate(versions):
        version = str(item.get("version") or "").strip()
        is_latest = _is_latest_version(latest_version, version, index)
        items.append(_version_row(item, is_latest))
    return items


def _api_roblox_install_versions(ctx: ApiContext) -> dict[str, Any]:
    installer = ctx.roblox_installer
    versions = _dedupe_installed_versions(installer.list_installed())
    latest_status = installer._latest_version_status()
    latest_version = str(latest_status.get("version") or "").strip().lower()
    return {
        "ok": True,
        "latest_version": str(latest_status.get("version") or ""),
        "latest_version_error": str(latest_status.get("error") or ""),
        "versions": _version_items(versions, latest_version),
    }


def _requested_version(body: dict[str, Any]) -> tuple[str, str]:
    requested_version = str(body.get("version") or "").strip().lower()
    requested_source = str(body.get("source") or "roblox").strip().lower()
    if not requested_version or requested_source != "roblox":
        raise HTTPException(400, "Invalid version selection")
    return requested_version, requested_source


def _match_installed_version(ctx: ApiContext, requested_version: str) -> dict[str, Any]:
    candidates = ctx.roblox_installer.list_installed()
    match = next(
        (
            item
            for item in candidates
            if str(item.get("version") or "").strip().lower() == requested_version
        ),
        None,
    )
    if not match:
        raise HTTPException(404, "Version not found")
    return match


def _version_location(match: dict[str, Any]) -> str:
    location = str(match.get("root") or "").strip()
    if not location or not os.path.isdir(location):
        raise HTTPException(404, "Version folder not found")
    return location


async def _api_roblox_install_open_location(
    ctx: ApiContext, request: Request
) -> dict[str, Any]:
    body = await request.json()
    if not isinstance(body, dict):
        raise HTTPException(400, "Expected object")
    requested_version, requested_source = _requested_version(body)
    match = _match_installed_version(ctx, requested_version)
    location = _version_location(match)
    try:
        # Passing the folder as a plain Explorer argument is reliable on Windows.
        # The /select form can fall back to This PC when the path is not quoted
        # exactly as Explorer expects.
        subprocess.Popen(["explorer.exe", location], close_fds=True)
    except OSError as exc:
        raise HTTPException(500, f"Could not open location: {exc}")
    return {
        "ok": True,
        "location": location,
        "version": match.get("version"),
        "source": requested_source,
    }


def _api_roblox_install_uninstall(
    ctx: ApiContext, request: Request
) -> dict[str, Any]:
    idem = begin_idempotent_request_sync(request, "roblox_install_uninstall")
    if idem.replay:
        return idem.response
    result = ctx.roblox_installer.start_uninstall()
    finish_idempotent_request(idem, result)
    return result


def _api_roblox_install_latest(ctx: ApiContext, request: Request) -> dict[str, Any]:
    idem = begin_idempotent_request_sync(request, "roblox_install_latest")
    if idem.replay:
        return idem.response
    result = ctx.roblox_installer.start_latest()
    finish_idempotent_request(idem, result)
    return result


def _api_ram_status() -> dict[str, Any]:
    return {
        "ok": False,
        "msg": "Roblox Account Manager is disabled in RT 1.4",
        "enabled": False,
    }


def _api_ram_import() -> dict[str, Any]:
    return {"ok": False, "msg": "Roblox Account Manager is disabled in RT 1.4"}


def _api_system_resources() -> dict[str, Any]:
    try:
        import psutil
    except Exception as exc:
        raise HTTPException(500, f"psutil unavailable: {exc}")
    try:
        vm = psutil.virtual_memory()
        sw = psutil.swap_memory()
        gb = float(1024**3)
        return {
            "ok": True,
            "cpu_percent": round(cpu_percent(), 1),
            "cpu_threads": int(os.cpu_count() or 0),
            "ram_percent": round(float(vm.percent), 1),
            "ram_used_gb": round(float(vm.used) / gb, 1),
            "ram_total_gb": round(float(vm.total) / gb, 1),
            "virt_percent": round(float(sw.percent), 1),
            "virt_used_gb": round(float(sw.used) / gb, 1),
            "virt_total_gb": round(float(sw.total) / gb, 1),
        }
    except HTTPException:
        raise
    except Exception as exc:
        flog_kv("API", "system_resources_failed", "warning", error=exc)
        raise HTTPException(500, f"resource read failed: {exc}")


def _api_serve_ui(ctx: ApiContext) -> HTMLResponse:
    html_ui = str(ctx.html_ui() or "").replace(
        "__CRONUS_API_TOKEN__", str(ctx.instance_token or "")
    )
    try:
        from version import app_display_version as _display_version
    except Exception:
        _display_version = lambda: ""
    try:
        _version_text = str(_display_version() or "")
    except Exception:
        _version_text = ""
    html_ui = html_ui.replace("__CRONUS_APP_VERSION__", _version_text)
    return HTMLResponse(
        html_ui,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )


def _perform_shutdown(ctx: ApiContext) -> None:
    ctx.shutdown_requested.set()
    try:
        if ctx.farm.running:
            ctx.farm.stop()
    except Exception as exc:
        flog_kv("MAIN", "shutdown_stop_farm_failed", "warning", error=str(exc))
    try:
        release_multi_roblox_guard()
    except Exception:
        "intentional: ignore exception"
    ctx.clear_instance_state()
    time.sleep(0.3)
    os._exit(0)


async def _api_app_shutdown(ctx: ApiContext, request: Request) -> dict[str, Any]:
    body: Any = {}
    try:
        body = await request.json()
    except Exception:
        body = {}
    token = ""
    if isinstance(body, dict):
        token = str(body.get("token") or "")
    token = token or str(request.headers.get("X-Cronus-Token") or "")
    if not token or not secrets.compare_digest(token, ctx.instance_token):
        raise HTTPException(403, "Invalid shutdown token")
    threading.Thread(
        target=_perform_shutdown,
        args=(ctx,),
        daemon=True,
        name="CronusShutdown",
    ).start()
    return {"ok": True, "msg": "shutdown requested"}


def _register_logs(app, ctx: ApiContext) -> None:
    @app.get("/api/logs")
    def api_logs(request: Request, limit: int = 300):
        return _api_logs(ctx, request, limit)

    @app.post("/api/logs/clear")
    def api_clear_logs(request: Request):
        return _api_clear_logs(ctx, request)


def _register_updates(app, ctx: ApiContext) -> None:
    @app.get("/api/startup/status")
    def api_startup_status():
        return _api_startup_status(ctx)

    @app.post("/api/startup/apply")
    async def api_startup_apply(request: Request):
        return await _api_startup_apply(ctx, request)

    @app.get("/api/update/check")
    def api_update_check():
        return _api_update_check()

    @app.get("/api/app/ready")
    def api_app_ready():
        return _api_app_ready()

    @app.post("/api/update/open")
    def api_update_open():
        return _api_update_open()

    @app.get("/api/update/status")
    def api_update_status():
        return _api_update_status(ctx)

    @app.post("/api/update/apply")
    async def api_update_apply(request: Request):
        return await _api_update_apply(ctx, request)


def _register_executor(app, ctx: ApiContext) -> None:
    @app.get("/api/troubleshoot/roblox-install")
    def api_roblox_install_status():
        return _api_roblox_install_status(ctx)

    @app.get("/api/troubleshoot/executor")
    def api_executor_status():
        return _api_executor_status(ctx)

    @app.post("/api/troubleshoot/executor/check")
    def api_executor_check():
        return _api_executor_check(ctx)

    @app.get("/api/troubleshoot/executor/relaunch")
    def api_executor_relaunch_status():
        return _api_executor_relaunch_status(ctx)

    @app.post("/api/troubleshoot/executor/relaunch")
    def api_executor_relaunch():
        return _api_executor_relaunch(ctx)

    @app.post("/api/troubleshoot/executor/browse")
    def api_executor_browse(request: Request):
        return _api_executor_browse(ctx)


def _register_install(app, ctx: ApiContext) -> None:
    @app.get("/api/troubleshoot/roblox-install/versions")
    def api_roblox_install_versions():
        return _api_roblox_install_versions(ctx)

    @app.post("/api/troubleshoot/roblox-install/open-location")
    async def api_roblox_install_open_location(request: Request):
        return await _api_roblox_install_open_location(ctx, request)

    @app.post("/api/troubleshoot/roblox-install/uninstall")
    def api_roblox_install_uninstall(request: Request):
        return _api_roblox_install_uninstall(ctx, request)

    @app.post("/api/troubleshoot/roblox-install/latest")
    def api_roblox_install_latest(request: Request):
        return _api_roblox_install_latest(ctx, request)


def _register_misc(app, ctx: ApiContext) -> None:
    @app.get("/api/ram/status")
    def api_ram_status():
        return _api_ram_status()

    @app.post("/api/ram/import")
    def api_ram_import():
        return _api_ram_import()

    @app.get("/api/system/resources")
    def api_system_resources():
        return _api_system_resources()

    @app.get("/", response_class=HTMLResponse)
    def serve_ui():
        return _api_serve_ui(ctx)

    @app.post("/api/app/shutdown")
    async def api_app_shutdown(request: Request):
        return await _api_app_shutdown(ctx, request)


def register(app, ctx: ApiContext) -> None:
    _register_logs(app, ctx)
    _register_updates(app, ctx)
    _register_executor(app, ctx)
    _register_install(app, ctx)
    _register_misc(app, ctx)
