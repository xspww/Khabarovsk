# runtime/: Farm orchestration (control plane)

This is the biggest package with about 67 modules. This package owns START, STOP, queue, launch, recovery, and all watchdog loops. It depends on `domain/`, `services/`, and `core.py`. It exposes `FarmController` in `farm/farm.py` to `main.py` and `api_routes/`. Files are grouped into system sub-packages: `farm/` (control plane), `account/` (workers and supervision), `launch/`, `recovery/`, `maintenance/` (watchdogs and detectors), `lua/` (Lua bridge), `state/`, `observability/`, and `popup_detector/`. Table file paths are relative to `runtime/`.

## Entry / core loop

| File | Does what | Connects to |
| ---- | --------- | ----------- |
| `farm/farm.py` | `FarmController`: owns accounts, `running` flag, executor hold, `close_all_roblox()`, delegates to lifecycle/health/orchestrator. | `main.py` (`farm = FarmController(cfg_mgr)`), `api_routes/runtime_routes.py`, `infra/console_activity.py`. Root `farm.py` shim deleted (zero users). |
| `farm/farm_lifecycle.py` | `start()` / `stop()` transitions. | `farm.py`. |
| `farm/farm_initial_sync.py` | First sync of disk accounts → runtime store on boot. | `farm.py`, `main.py` boot. |
| `farm/farm_health.py` | Health snapshot (uses `infra/app_paths`). | `api_routes/system_routes.py`, `ui` status pills. |
| `farm/runtime_orchestrator.py` | Top reconciler: `request_reconcile_all()` fan-out. | Called by `main.py` hold-resume paths, `runtime_routes.py`. |
| `farm/runtime_scheduler.py` + `runtime_scheduler_dispatch.py` | Tick scheduler + dispatch table. | `farm.py` loop, `maintenance_*` modules. |
| `account/supervisor_runtime.py` + `machine_supervisor.py` | Machine-wide supervisor (multi-roblox guard status, same-server). | `services/roblox/multi_roblox_guard.py`, `services/guards/same_server_guard.py`. |
| `farm/dispatcher.py` + `command_tracker.py` + `command_rate_limit.py` | Internal command bus + dedup + rate limits. | `api_routes/runtime_routes.py` START path. |
| `state/event_bus.py` | `EventBus`/`EventName` (account data-model bus). | Re-exported by `core.py`. |
| `state/runtime_store.py` + `runtime_truth.py` + `runtime_state_manager.py` + `state_machine.py` + `launch_limiter.py` | Source-of-truth store, allowed transitions, `GlobalLaunchLimiter`. Re-exported by `core.py` (`StateManager`, `SmartQueue`, `EventBus`). | `dispatcher.py`, `account_worker.py`, `tests/test_status_priority.py`. |

## Per-account path

| File | Does what | Connects to |
| ---- | --------- | ----------- |
| `account/account_runtime_controller.py` | Per-account controller (owns worker lifecycle). | `farm.py`, `services/process/process_service.py`. |
| `account/account_worker.py` | Worker loop (uses `infra/net_tls`, `core.Account`). | `account_runtime_controller.py`, `account_worker_disconnects.py`. |
| `account/account_worker_disconnects.py` | Disconnect/kick → rejoin classification. | `account_worker.py`. |
| `farm/account_selection.py` + `smart_queue.py` | Queue order (SmartQueue re-exported by `core.py`). | `api_routes/runtime_routes.py` queue APIs. |
| `launch/launch_controller.py` + `launch_attempt.py` + `launch_limiter.py` | Launch orchestration, single attempt, global throttle. | `services/roblox/roblox_launch_service.py`. |
| `farm/start_readiness.py` | START readiness decision (single owner). Tested. | `api_routes/runtime_routes.py` START gate, `tests/test_start_readiness.py`. |
| `process_account_runtime.py` (in `services/`) | PID↔account binding helpers: runtime calls into services here, not vice-versa. |  |

## Recovery

| File | Does what | Connects to |
| ---- | --------- | ----------- |
| `recovery/recovery_engine.py` | Thin facade: `RecoveryCoordinator` = 4 mixins below + `RecoveryEngine` alias. No logic. | `farm_lifecycle.py` constructs it. `farm.py`, `dispatcher.py`, `account_worker.py`, `system_maintenance.py` type-hint it. |
| `recovery/recovery_core.py` | Wiring/`__init__`, lifecycle, slot/cfg helpers, public entries (`handle_runtime_signal`, `evaluate`, `reconcile_all`). | `farm.py` boot, `dispatcher.py` signals. |
| `recovery/recovery_txn.py` | Budget/begin/clear, cooldown, `_queue_account`, scheduler glue. | Called by every reporter via `self`. |
| `recovery/recovery_reports.py` | `report_crash/launch_failure/lua_waiting/launch_success`, `fail_account`, `maybe_revive_transient_failed`, `force_rejoin`. | `account_worker.py` events. |
| `recovery/recovery_guard_net.py` | Multi-roblox self-heal loop, `mark_network_lost/on_network_restored`. | `services/roblox/multi_roblox_guard.py`, `services/performance/network_monitor.py`. |
| `recovery/recovery_policy.py` | Single-owner policy predicates. Tested. | `tests/test_recovery_policy.py`. |
| `recovery/recovery_evaluator.py` + `recovery_context.py` + `recovery_support.py` | Score signals → verdict + context. | `recovery_engine.py`. |
| `recovery/recovery_seam.py` | Narrow seam: `RouterRecoveryActions` (7 actions) + `EvaluatorRecovery` protocols. | `recovery_signal_router.py`, `recovery_evaluator.py`, tested by `tests/test_recovery_seam.py`. |
| `recovery/recovery_slots.py` | Slot policy: active-slot count, `max_concurrent_accounts`, queue delay. | `recovery_evaluator.py`, `recovery_core.py`. |
| `recovery/recovery_signal_router.py` + `recovery_storm.py` + `recovery_owner.py` | Route signals, suppress storms, single owner. | `event_bus.py`. |
| `recovery/recovery_view.py` | UI projection of recovery state. | `runtime_view_model.py`. |
| `account/orphan_sweeper.py` | Reaps ownerless Roblox PIDs. | `machine_supervisor.py`. |

## Watchdog maintenance (one file per concern, aggregated by `system_maintenance.py`)

| File | Watches | Connects to |
| ---- | ------- | ----------- |
| `maintenance/maintenance_queue.py` | Stuck/empty queue. | `smart_queue.py`. |
| `maintenance/maintenance_liveness.py` | Dead clients (`services/roblox/roblox_liveness`). |  |
| `maintenance/maintenance_captcha.py` | Captcha holds (persisted-evidence). | `captcha_detector.py`, `services/guards/captcha_guard.py`. |
| `maintenance/maintenance_verify.py` | Face/ID + passkey holds. | `verify_detector.py`, `services/guards/verify_guard.py`. |
| `maintenance/maintenance_moderation.py` | Ban/suspend/lock transitions. | `services/guards/ban_guard.py`. |
| `maintenance/maintenance_performance.py` | FPS/CPU/RAM/trim (lazy `services/performance/performance_settings`). | `services/performance/cpu_limiter.py`, `services/performance/process_trim.py`. |
| `maintenance/maintenance_lua_timeout.py` | Lua heartbeat timeouts. | `lua_liveness_policy.py`, `lua_event_guard.py`. |
| `maintenance/maintenance_watchdog_actions.py` | Shared kill/relaunch actions. | `services/roblox/roblox_processes.py`. |
| `maintenance/system_maintenance.py` | Aggregator that ticks every maintenance above. | `runtime_scheduler.py`. |
| `maintenance/invariant_monitor.py` + `runtime_invariants.py` + `runtime_health.py` | Cross-cutting invariants + health. | `services/process/process_proof_policy.py`. |

## Lua bridge (in-game `lua/run_in_executor.lua` side)

| File | Does what | Connects to |
| ---- | --------- | ----------- |
| `lua/lua_identity.py` | Binds Lua session to account nonce (`domain/session_identity.py`). | `services/executor/lua_session_tokens.py`. |
| `lua/lua_liveness_policy.py` | Heartbeat timeout policy. | `maintenance_lua_timeout.py`. |
| `lua/lua_event_guard.py` | Dedups Lua rejoin/teleport events. | `lua_rejoin_events.py`. |
| `lua/lua_rejoin_events.py` | Rejoin handling for `FarmController`. | `farm.py`. |
| `lua/lua_server_detection.py` | Server/VIP detection from Lua payloads. | `domain/roblox_private_servers.py`. |
| `launch/runtime_transactions.py` | Rejoin transaction lifecycle. | `launch_controller.py`. |

## Detectors

| File | Does what | Connects to |
| ---- | --------- | ----------- |
| `maintenance/captcha_detector.py` | Standalone captcha detector. | `maintenance_captcha.py`. |
| `maintenance/verify_detector.py` | Standalone verify detector (face/ID + passkey). | `maintenance_verify.py`. |
| `popup_detector/` | Popup CV/OCR sub-package: see `popup_detector/README.md`. | `account_worker.py` screenshot path. |

## Observability (read-only projections for UI/API)

| File | Does what | Connects to |
| ---- | --------- | ----------- |
| `observability/runtime_view_model.py` | UI view model (status pills, Running timer). | `api_routes/runtime_routes.py`, `ui/runtime/status.js`. |
| `observability/telemetry_view.py` + `runtime_timeline.py` + `runtime_state_observability.py` | Graphs, timeline, state-change log. | `api_routes/system_routes.py`, `ui` live graphs. |
| `observability/diagnostic_bundle.py` | One-click diagnostics zip (logs + configuration snapshot). | `api_routes/system_routes.py`. |
