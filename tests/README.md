# tests/: Unit tests (no Windows, no network, no browser)

Run `python -m unittest discover -s tests`. CI runs `compileall` and then this command. This folder has no `__init__.py`. Each file uses pure dicts and fixtures, with no Windows APIs, network, or browser. The tests cover pure helpers in `domain/` and `runtime/` plus pure parts in `services/` and `desktop/`.

| File | Covers | Connects to |
| ---- | ------ | ----------- |
| `test_status_priority.py` | Status priority + embedded identity + hold isolation + record previews. | `domain/account_model.py`, `api_routes/account_records.py` (`from core import account_launch_block_reason`). |
| `test_start_readiness.py` | START readiness decision table. | `runtime/farm/start_readiness.py`. |
| `test_challenge_detectors.py` | Captcha/verify window detectors: one window read per tick, shared 15s confirmation state, verify guard status/clear parity, no cookie network probe. | `runtime/maintenance/challenge_detector.py`, `maintenance_captcha.py`, `maintenance_verify.py`, `maintenance_liveness.py`, `services/guards/verify_guard.py`. |
| `test_moderation_monitor.py` | Background moderation monitor: 403 "User is moderated" resolves to Locked before Banned, unresolved stays unmarked, and Locked/Captcha/Recovery accounts are skipped while Suspended is still re-checked. | `runtime/maintenance/maintenance_moderation.py`, `services/guards/verify_guard.py`, `services/guards/ban_guard.py`, `services/guards/captcha_guard.py`. |
| `test_moderation_fallback.py` | Unresolved 403 "User is moderated" (resolver fails or returns unknown): import does not write Banned, worker retries like a transient error; confirmed lock/ban still mark correctly. | `services/account/account_hybrid.py`, `runtime/account/account_worker.py`, `services/roblox/roblox_identity.py`. |
| `test_settings_state.py` | Configuration data adapter. | `api_routes/settings_state.py`. |
| `test_recovery_policy.py` | Single-owner recovery helpers. | `runtime/recovery/recovery_policy.py`. |
| `test_process_binding.py` | PID↔account binding predicates (pure dicts). | `services/roblox/roblox_processes.py`. |
| `test_process_proof_policy.py` | Single-owner resource scorer. | `services/process/process_proof_policy.py`. |
| `test_roblox_windows.py` | Window-enumeration rules (no Win32). | `services/roblox/roblox_windows.py`. |
| `test_manual_login.py` | Manual Login sessions (no browser/network). | `services/account/manual_login_service.py`. |
| `test_lua_hardening.py` | Lua helper path fragility. | `lua/run_in_executor.lua`, `api_routes/lua_routes.py`. |
| `test_cookie_verdict.py` | Cookie-verdict mapping (pure, no store). | `services/roblox/roblox_validation.py`. |
| `test_desktop_executors.py` | Stdlib executor lazy-import regression (Qt/shiboken). | `desktop/webview_window.py`. |
| `test_install_cleanup.py` | Old-version cleanup and partial-install detection (filesystem, no Roblox). | `services/roblox/roblox_install_manager.py`. |
| `test_roblox_version_pin.py` | START version-pin handling and pinned URI launch behavior. | `api_routes/runtime_routes.py`, `services/roblox/roblox_http.py`. |
| `test_auto_update_resume.py` | Roblox auto-update failure resume, timeout resume, and repeat-loop guard (fake ops, no threads). | `services/executor/roblox_auto_update.py` (wired from `main.py`). |
| `test_launch_target.py` | Launch-target builder branches. | `services/roblox/roblox_launch_service.py`. |
| `test_process_backend_wiring.py` | Binder seam: every bound name resolves (AST + import). | `services/process/process_backend.py`. |
| `test_recovery_seam.py` | Recovery seam narrowness (router works through 7 actions). | `runtime/recovery/recovery_seam.py`, `runtime/recovery/recovery_signal_router.py`. |
| `test_vip_links.py` | VIP link helpers (per-place filter, shared-direct). | `domain/roblox_private_servers.py`. |
| `test_vip_link_check.py` | VIP link check verdicts (empty, no place, no code, valid link/access code, place fallback). | `domain/roblox_private_servers.py`. |
| `test_shared_vip_launch.py` | Shared VIP plan prefers the pasted room, falls back to owned-server creation when its code cannot be resolved, and launches Roblox share links through the client deep link. | `services/roblox/roblox_launcher.py`. |
| `test_ui_i18n.py` | Every static English string in the dashboard markup is translated in Thai or explicitly allowlisted. | `ui/index.html`, `ui/runtime/language.js`. |
| `test_private_server_preflight.py` | Auto-created links never enter the configuration file. The created server is stored on its owner so launch can reuse the join data. | `services/roblox/private_server_preflight.py`. |
| `test_game_switch.py` | Live game switching. It compares targets and rejoins or stops accounts on assignment edits, configuration edits, or game edits. | `services/roblox/game_switch.py`, `api_routes/games_routes.py`, `api_routes/config_routes.py`. |
| `test_farm_runtime_reset.py` | Farm stop/Finished runtime reset ordering (kill → reset → bump revision). | `runtime/farm/farm.py`. |
| `test_console_activity.py` | Console identity keys, counters, visible start failures, log redaction. | `infra/console_activity.py`, `infra/core_logging.py`. |
| `test_cookie_decrypt_recovery.py` | Foreign/corrupt `dpapi:v1` blob: whole-file read survives, blob is kept, `cookie_state` reports `unreadable`. | `services/account/account_hybrid.py`. |
| `test_force_rejoin_result.py` | Manual rejoin result reaches the caller; a manual retry breaks only a transient FAILED hold. | `runtime/farm/farm.py`, `runtime/recovery/recovery_reports.py`, `runtime/recovery/recovery_signal_router.py`, `runtime/recovery/recovery_txn.py`, `services/account/auth_gate.py`, `services/guards/captcha_guard.py` |
| `test_runtime_view_model_status.py` | Dashboard status labels after network loss (stale "Game Close" must stay hidden). | `runtime/observability/runtime_view_model.py` |
