# services/: External integrations (one boundary per file)

Each module owns one external boundary. The boundaries are the Roblox API, OS process, browser, updater, and Discord. Modules can import `infra/`, `config/`, `domain/`, and `core.py`. Modules must not import `runtime/`. The direction is `runtime/` to `services/` and this avoids cycles. The file `main.py` wires the singletons `EXECUTOR_TRACKER`, `EXECUTOR_RELAUNCHER`, `APP_UPDATER`, and `ROBLOX_INSTALLER`. Files are grouped into system sub-packages: `account/`, `guards/`, `roblox/`, `executor/`, `process/`, `performance/`, `app/`, and `logging/`; the shared helper `_util.py` stays at the package root. Table file paths are relative to `services/`.

## Account / cookie

| File | Does what | Connects to |
| ---- | --------- | ----------- |
| `account/account_hybrid.py` | Hybrid cookie/credential resolution, `ACCOUNT_STORE` singleton. | `main.py` boot (`ACCOUNT_STORE.to_cronus_accounts()`), `services/account/account_reload.py`. |
| `account/account_reload.py` | Reload/refresh account store from disk. | `api_routes/accounts_routes.py` (`Reload Cookies`). |
| `account/cookie_service.py` | Cookie CRUD + VIP rotation tracker. | `api_routes/*`, `runtime/account/account_worker.py`. |
| `account/cookie_artifact_ledger.py` | Append-only ledger of cookie artifacts (audit). | `services/account/cookie_service.py`, `infra/core_logging.py` audit file. |
| `account/credential_check.py` | Checks credentials through the Roblox Auth v2 login API and `infra/net_tls`. | `api_routes/accounts_routes.py`, `tests/test_status_priority.py` fixtures. |
| `account/auth_gate.py` | Token/auth gate for local API (`Account` block reasons). | `api_routes/auth.py` middleware. |
| `account/manual_login_service.py` | Manual Login Single/Multi popup sessions (Playwright, no network in tests). | `api_routes/manual_login_routes.py`, tested by `tests/test_manual_login.py`. |
| `guards/ban_guard.py` | Ban detection guard (confirmed-ban vs preview). | `runtime/maintenance/maintenance_moderation.py`, `api_routes/account_records.py`. |
| `guards/captcha_guard.py` | Strong captcha-only markers (excludes auto-pass Security Verification). | `runtime/maintenance/captcha_detector.py`, `runtime/maintenance/maintenance_captcha.py`. |
| `guards/verify_guard.py` | Face/ID lock + passkey/2FA recovery holds. | `runtime/maintenance/verify_detector.py`, `runtime/maintenance/maintenance_verify.py`. |
| `guards/same_server_guard.py` | Same-server clustering guard. | `runtime/account/machine_supervisor.py`, `services/roblox/vip_tracker.py`. |

## Roblox client

| File | Does what | Connects to |
| ---- | --------- | ----------- |
| `roblox/roblox_http.py` | Holds `RobloxHTTP` with cookie and CSRF through `infra/net_tls`. Sets browser-like headers, the endpoint base, `open_roblox_uri`, and the version pin. | `roblox_moderation.py`, `roblox_identity.py`, `roblox_validation.py`, `roblox_launcher.py`, `services/roblox/private_server_preflight.py` |
| `roblox/roblox_moderation.py` | Checks live moderation and bans through `fetch_moderation_status`, `fetch_user_ban_status`, and `fetch_ban_status_by_username`. | `roblox_identity.py`, `roblox_validation.py`, `services/account/credential_check.py` |
| `roblox/roblox_identity.py` | Resolves offline identity in `cookie_embedded_identity` and `username_for_cookie_in_store`. Handles dead cookies in `resolve_ban`, `moderated_dead_cookie`, and `reprobe`. | `roblox_validation.py`, `services/account/account_hybrid.py`, `api_routes/accounts_routes.py`, `api_routes/account_records.py` |
| `roblox/roblox_validation.py` | `validate_cookie_details`, `validate_record_cookie_identity`, `validate_cookie` | `runtime/account/account_worker.py`, `runtime/maintenance/captcha_detector.py`, `runtime/maintenance/verify_detector.py`, `runtime/maintenance/maintenance_moderation.py`, `services/account/manual_login_service.py`, `services/roblox/roblox_launcher.py` |
| `roblox/roblox_multibox.py` | Runs the guard subprocess with `ensure/release/status`, spawns `services/roblox/multi_roblox_guard.py`, and registers `atexit` cleanup. | `runtime/farm/farm_lifecycle.py`, `runtime/recovery/recovery_engine.py`, `runtime/account/machine_supervisor.py`, `services/roblox/roblox_launcher.py` |
| `roblox/roblox_launch_service.py` | Launch service: builds deeplink/private-server join args. | `runtime/launch/launch_attempt.py`, `runtime/account/account_worker.py`. |
| `roblox/game_switch.py` | Live game switching: diff effective launch targets, force-rejoin running accounts whose target moved, stop accounts that lost their target ("No game"). | `api_routes/games_routes.py`, `api_routes/config_routes.py`, `runtime/farm/farm.py`. |
| `roblox/roblox_launcher.py` | `HybridLauncher` checks the data and applies the guard. It resolves VIP, gets a ticket, then launches the client. | `services/roblox/roblox_launch_service.py`, `services/roblox/roblox_http.py`, `services/roblox/roblox_multibox.py`. |
| `roblox/roblox_install_manager.py` | Official-endpoints-only installer/updater + old-version cleanup. | `main.py` (`ROBLOX_INSTALLER`), `api_routes/system_routes.py` (Cronus Manager). |
| `roblox/roblox_processes.py` | Process enumeration/binding (PID ↔ account). | `services/process/process_service.py`, tested by `tests/test_process_binding.py`. |
| `roblox/roblox_liveness.py` | Client liveness probes (window + heartbeat). | `runtime/maintenance/maintenance_liveness.py`. |
| `roblox/roblox_windows.py` | Shared window-enumeration rules (pure, no Win32 in tests). | `services/roblox/window_control.py`, tested by `tests/test_roblox_windows.py`. |
| `roblox/roblox_log_evidence.py` | Log-evidence collection for recovery holds. | `runtime/recovery/recovery_engine.py`, `runtime/observability/diagnostic_bundle.py`. |
| `roblox/multi_roblox_guard.py` | Win32 mutex/event guard (`ROBLOX_singletonMutex`) and allows multiple clients. The function `main()` supports `--multi-roblox-guard` mode. The code moved from the root folder. | `main.py`. Smoked by `release.yml` (`--multi-roblox-guard mutex`). |
| `roblox/private_server_preflight.py` | START-time Auto-Create Private Server preflight. | `runtime/farm/start_readiness.py`, `api_routes/runtime_routes.py`. |
| `roblox/vip_tracker.py` | VIP/server tracking + process manager bridge. | `runtime/account/machine_supervisor.py`. |
| `roblox/window_control.py` | Focus/min/max/layout for many clients. | `api_routes/performance_routes.py` (Windows section), `services/roblox/roblox_windows.py`. |

## Executor

| File | Does what | Connects to |
| ---- | --------- | ----------- |
| `executor/executor_compatibility.py` | Executor status (WEAO for status only, official Roblox for version) + `on_transition` callbacks. | `main.py` (`EXECUTOR_TRACKER`), `ui/runtime/executorCompatibility.js`. |
| `executor/executor_relauncher.py` | Closes Roblox and the executor, then reopens them. Checks that the loader runs, then rejoins. | `main.py` (`EXECUTOR_RELAUNCHER`), `runtime/farm/farm.py` start guard. |
| `executor/lua_session_tokens.py` | 24h farm session/nonce tokens for Lua clients. | `api_routes/lua_routes.py`, `runtime/lua/lua_identity.py`. |

## Machine / performance

| File | Does what | Connects to |
| ---- | --------- | ----------- |
| `performance/performance_settings.py` | Roblox graphics `.json` (FPS limit, low-gfx) + process priority. Moved from root. | `main.py`, `api_routes/performance_routes.py`, `api_routes/config_routes.py`, `runtime/maintenance/maintenance_performance.py`. |
| `performance/cpu_limiter.py` | CPU throttling for Roblox PIDs. | `runtime/maintenance/maintenance_performance.py`. |
| `process/process_service.py` | Ownership boundary: which PID belongs to which account. | `runtime/account/account_runtime_controller.py`, `services/process/process_backend.py`. |
| `process/process_backend.py` | Internal process backend (psutil snapshot cache). | `services/process/process_service.py`, `services/performance/resource_monitor.py`. |
| `process/process_account_runtime.py` | Account-runtime helpers for ownership decisions. | `services/process/process_service.py`. |
| `process/process_proof_policy.py` | Single-owner resource-signal scorer. | Tested by `tests/test_process_proof_policy.py`, used by `runtime/maintenance/invariant_monitor.py`. |
| `performance/process_trim.py` | Per-PID `EmptyWorkingSet` trim. | `runtime/maintenance/maintenance_performance.py`. |
| `performance/ram_cleanup.py` | RAM cleanup (MemReduct port). | `api_routes/performance_routes.py` (RAM section). |
| `performance/virtual_memory.py` | Pagefile control (C: only). | `api_routes/performance_routes.py` (VIRTUAL card). |
| `performance/resource_monitor.py` | CPU/RAM singleton sampler. | `api_routes/system_routes.py`, `ui` live graphs. |
| `performance/network_monitor.py` | Network up/down sampler (uses `infra/net_tls`). | `api_routes/system_routes.py`. |
| `account/browser_tracker.py` | Tracks login/popup browser PIDs (Playwright/Chrome/Edge). | `services/account/manual_login_service.py`. |
| `app/startup_manager.py` | Windows Startup shortcut manager. | `api_routes/system_routes.py`. |

## App updates / presence

| File | Does what | Connects to |
| ---- | --------- | ----------- |
| `app/app_updater.py` | One-click updater for the compiled exe. It embeds `_UPDATER_PS1` and checks the signature and SHA256 digest. | `main.py` (`APP_UPDATER`), `api_routes/system_routes.py`. Rendered + syntax-checked by `release.yml`. |
| `app/app_version_check.py` | Update notice that only informs the user (opencode style, uses `infra/net_tls`). | `api_routes/system_routes.py` version badge. |
| `app/release_signing.py` | Project-owned Ed25519 asset signatures for exe/zip. | `release.yml` (`python -m services.app.release_signing`), the signature check in `services/app/app_updater.py`. |
| `app/discord_presence.py` | Discord Rich Presence (built-in App ID, `assets/cronus_icon.png`). | `main.py` (`DISCORD_PRESENCE`), `api_routes/discord_routes.py`. |

## Logging plumbing

| File | Does what | Connects to |
| ---- | --------- | ----------- |
| `logging/safe_rotating_log.py` | Crash-safe rotating file handler. | `infra/core_logging.py`. |
| `logging/log_rate_limiter.py` | Per-scope spam throttle. | `infra/core_logging.py`, `runtime/*` hot loops. |
