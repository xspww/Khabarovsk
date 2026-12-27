# services/: เชื่อมโลกภายนอก (ไฟล์ละหนึ่งขอบเขต)

แต่ละโมดูลเป็นเจ้าของขอบเขตภายนอกหนึ่งอย่าง (Roblox API, โปรเซส OS, เบราว์เซอร์, updater, Discord) import ได้จาก `infra/`, `config/`, `domain/`, `core.py` ห้าม import `runtime/` (ทิศคือ `runtime/` เป็น `services/`) เพื่อกันวงจร `main.py` เป็นคน wire singleton (`EXECUTOR_TRACKER`, `EXECUTOR_RELAUNCHER`, `APP_UPDATER`, `ROBLOX_INSTALLER`) ไฟล์ถูกแบ่งเป็นซับแพ็กเกจตามระบบ: `account/`, `guards/`, `roblox/`, `executor/`, `process/`, `performance/`, `app/` และ `logging/` ส่วนตัวช่วยร่วม `_util.py` อยู่ที่รากแพ็กเกจ เส้นทางไฟล์ในตารางอ้างจาก `services/`

## บัญชี / cookie

| ไฟล์ | ทำอะไร | เชื่อมกับ |
| ---- | --------- | ----------- |
| `account/account_hybrid.py` | แก้บัญชีแบบ hybrid cookie/credential, singleton `ACCOUNT_STORE` | `main.py` ตอนบูต (`ACCOUNT_STORE.to_cronus_accounts()`), `services/account/account_reload.py` |
| `account/account_reload.py` | โหลด/รีเฟรช store บัญชีจากดิสก์ | `api_routes/accounts_routes.py` (ปุ่ม Reload Cookies) |
| `account/cookie_service.py` | CRUD cookie + ตัวตาม VIP rotation | `api_routes/*`, `runtime/account/account_worker.py` |
| `account/cookie_artifact_ledger.py` | บัญชีแยกประเภท artifact ของ cookie แบบ append-only (audit) | `services/account/cookie_service.py`, ไฟล์ audit ของ `infra/core_logging.py` |
| `account/credential_check.py` | ตรวจ credential จริงผ่าน Roblox Auth v2 login API (ใช้ `infra/net_tls`) | `api_routes/accounts_routes.py`, fixture ใน `tests/test_status_priority.py` |
| `account/auth_gate.py` | ประตู token/auth ของ Local API (block reason ของ `Account`) | middleware ใน `api_routes/auth.py` |
| `account/manual_login_service.py` | เซสชัน Manual Login แบบ Single/Multi (Playwright, ในเทสไม่มีเน็ตเวิร์ก) | `api_routes/manual_login_routes.py`, เทสโดย `tests/test_manual_login.py` |
| `guards/ban_guard.py` | การ์ดจับแบน (แยก confirmed-ban กับ preview) | `runtime/maintenance/maintenance_moderation.py`, `api_routes/account_records.py` |
| `guards/captcha_guard.py` | marker เฉพาะ captcha จริง (ไม่นับ Security Verification ที่ผ่านเอง) | `runtime/maintenance/captcha_detector.py`, `runtime/maintenance/maintenance_captcha.py` |
| `guards/verify_guard.py` | hold ล็อกหน้า/บัตร + กู้ passkey/2FA | `runtime/maintenance/verify_detector.py`, `runtime/maintenance/maintenance_verify.py` |
| `guards/same_server_guard.py` | การ์ดจับกลุ่มเซิร์ฟเวอร์เดียวกัน | `runtime/account/machine_supervisor.py`, `services/roblox/vip_tracker.py` |

## ไคลเอนต์ Roblox

| ไฟล์ | ทำอะไร | เชื่อมกับ |
| ---- | --------- | ----------- |
| `roblox/roblox_http.py` | `RobloxHTTP` (cookie+CSRF ผ่าน `infra/net_tls`), header browser-like, endpoint base, `open_roblox_uri` + version pin | `roblox_moderation.py`, `roblox_identity.py`, `roblox_validation.py`, `roblox_launcher.py`, `services/roblox/private_server_preflight.py` |
| `roblox/roblox_moderation.py` | live moderation/ban (`fetch_moderation_status`, `fetch_user_ban_status`, `fetch_ban_status_by_username`) | `roblox_identity.py`, `roblox_validation.py`, `services/account/credential_check.py` |
| `roblox/roblox_identity.py` | identity ออฟไลน์ (`cookie_embedded_identity`, `username_for_cookie_in_store`) + แยก dead-cookie (`resolve_ban/moderated_dead_cookie`, `reprobe`) | `roblox_validation.py`, `services/account/account_hybrid.py`, `api_routes/accounts_routes.py`, `api_routes/account_records.py` |
| `roblox/roblox_validation.py` | `validate_cookie_details`, `validate_record_cookie_identity`, `validate_cookie` | `runtime/account/account_worker.py`, `runtime/maintenance/captcha_detector.py`, `runtime/maintenance/verify_detector.py`, `runtime/maintenance/maintenance_moderation.py`, `services/account/manual_login_service.py`, `services/roblox/roblox_launcher.py` |
| `roblox/roblox_multibox.py` | guard subprocess (`ensure/release/status`, spawn `services/roblox/multi_roblox_guard.py`, `atexit`) | `runtime/farm/farm_lifecycle.py`, `runtime/recovery/recovery_engine.py`, `runtime/account/machine_supervisor.py`, `services/roblox/roblox_launcher.py` |
| `roblox/roblox_launch_service.py` | บริการเปิดเกม: ประกอบ deeplink / join private-server | `runtime/launch/launch_attempt.py`, `runtime/account/account_worker.py` |
| `roblox/game_switch.py` | สลับเกมขณะรัน: เทียบ launch target ก่อน/หลัง, force-rejoin บัญชีที่เป้าหมายเปลี่ยน และหยุดบัญชีที่ไม่มีเกมแล้ว ("No game") | `api_routes/games_routes.py`, `api_routes/config_routes.py`, `runtime/farm/farm.py` |
| `roblox/roblox_launcher.py` | `HybridLauncher`: คุมขั้นตอน validate เป็น guard เป็น VIP เป็น ticket เป็นเปิดเกม | `services/roblox/roblox_launch_service.py`, `services/roblox/roblox_http.py`, `services/roblox/roblox_multibox.py` |
| `roblox/roblox_install_manager.py` | ตัวติดตั้ง/อัปเดตจาก official endpoint เท่านั้น + ล้างเวอร์ชันเก่า | `main.py` (`ROBLOX_INSTALLER`), `api_routes/system_routes.py` (Cronus Manager) |
| `roblox/roblox_processes.py` | แจกแจง/ผูกโปรเซส (PID เป็นบัญชี) | `services/process/process_service.py`, เทสโดย `tests/test_process_binding.py` |
| `roblox/roblox_liveness.py` | probe ความมีชีวิตของไคลเอนต์ (หน้าต่าง + heartbeat) | `runtime/maintenance/maintenance_liveness.py` |
| `roblox/roblox_windows.py` | กฎแจกแจงหน้าต่างร่วม (ล้วน ไม่มี Win32 ในเทส) | `services/roblox/window_control.py`, เทสโดย `tests/test_roblox_windows.py` |
| `roblox/roblox_log_evidence.py` | เก็บหลักฐานจากล็อกสำหรับ recovery hold | `runtime/recovery/recovery_engine.py`, `runtime/observability/diagnostic_bundle.py` |
| `roblox/multi_roblox_guard.py` | การ์ด mutex/event ของ Win32 (`ROBLOX_singletonMutex`) ให้รันหลายไคลเอนต์ได้ `main()` สำหรับโหมด `--multi-roblox-guard` ย้ายจาก root | `main.py` ใช้ `release.yml` ทดสอบด้วย `--multi-roblox-guard mutex` |
| `roblox/private_server_preflight.py` | preflight สร้าง Private Server อัตโนมัติตอน START | `runtime/farm/start_readiness.py`, `api_routes/runtime_routes.py` |
| `roblox/vip_tracker.py` | ตาม VIP/เซิร์ฟเวอร์ + สะพาน process manager | `runtime/account/machine_supervisor.py` |
| `roblox/window_control.py` | โฟกัส/ย่อ/ขยาย/จัดเลย์เอาต์หลายไคลเอนต์ | `api_routes/performance_routes.py` (หมวด Windows), `services/roblox/roblox_windows.py` |

## Executor

| ไฟล์ | ทำอะไร | เชื่อมกับ |
| ---- | --------- | ----------- |
| `executor/executor_compatibility.py` | สถานะ executor (WEAO ดูสถานะอย่างเดียว, official Roblox ดูเวอร์ชัน) + callback `on_transition` | `main.py` (`EXECUTOR_TRACKER`), `ui/runtime/executorCompatibility.js` |
| `executor/executor_relauncher.py` | ปิด Roblox+executor เปิดใหม่ ยืนยัน loader แล้ว rejoin | `main.py` (`EXECUTOR_RELAUNCHER`), start guard ใน `runtime/farm/farm.py` |
| `executor/lua_session_tokens.py` | token session/nonce ของ farm อายุ 24 ชม. สำหรับไคลเอนต์ Lua | `api_routes/lua_routes.py`, `runtime/lua/lua_identity.py` |

## เครื่อง / ประสิทธิภาพ

| ไฟล์ | ทำอะไร | เชื่อมกับ |
| ---- | --------- | ----------- |
| `performance/performance_settings.py` | ไฟล์ graphics `.json` ของ Roblox (ล็อก FPS, โหมดกราฟิกต่ำ) + priority โปรเซส ย้ายจาก root | `main.py`, `api_routes/performance_routes.py`, `api_routes/config_routes.py`, `runtime/maintenance/maintenance_performance.py` |
| `performance/cpu_limiter.py` | จำกัด CPU ของ PID Roblox | `runtime/maintenance/maintenance_performance.py` |
| `process/process_service.py` | เส้นแบ่ง ownership: PID ไหนเป็นของบัญชีไหน | `runtime/account/account_runtime_controller.py`, `services/process/process_backend.py` |
| `process/process_backend.py` | backend โปรเซสภายใน (cache snapshot psutil) | `services/process/process_service.py`, `services/performance/resource_monitor.py` |
| `process/process_account_runtime.py` | helper ฝั่ง account-runtime ช่วยตัดสิน ownership | `services/process/process_service.py` |
| `process/process_proof_policy.py` | ตัวให้คะแนนสัญญาณทรัพยากรแบบ single-owner | เทสโดย `tests/test_process_proof_policy.py`, ใช้โดย `runtime/maintenance/invariant_monitor.py` |
| `performance/process_trim.py` | trim `EmptyWorkingSet` ราย PID | `runtime/maintenance/maintenance_performance.py` |
| `performance/ram_cleanup.py` | ล้าง RAM (พอร์ต MemReduct) | `api_routes/performance_routes.py` (หมวด RAM) |
| `performance/virtual_memory.py` | คุม pagefile (เฉพาะไดรฟ์ C:) | `api_routes/performance_routes.py` (การ์ด VIRTUAL) |
| `performance/resource_monitor.py` | ตัวอย่าง CPU/RAM แบบ singleton | `api_routes/system_routes.py`, กราฟสดใน `ui` |
| `performance/network_monitor.py` | ตัวอย่างเน็ตเวิร์กขึ้น/ลง (ใช้ `infra/net_tls`) | `api_routes/system_routes.py` |
| `account/browser_tracker.py` | ตาม PID เบราว์เซอร์ล็อกอิน/popup (Playwright/Chrome/Edge) | `services/account/manual_login_service.py` |
| `app/startup_manager.py` | จัดการ shortcut Windows Startup | `api_routes/system_routes.py` |

## อัปเดตแอป / presence

| ไฟล์ | ทำอะไร | เชื่อมกับ |
| ---- | --------- | ----------- |
| `app/app_updater.py` | อัปเดตในแอปคลิกเดียวสำหรับ exe (ฝัง `_UPDATER_PS1`, ตรวจลายเซ็น + SHA256) | `main.py` (`APP_UPDATER`), `api_routes/system_routes.py` `release.yml` render แล้วตรวจ syntax ให้ |
| `app/app_version_check.py` | ตรวจอัปเดตแบบแจ้งเตือนอย่างเดียว (opencode-style, ใช้ `infra/net_tls`) | ป้ายเวอร์ชันใน `api_routes/system_routes.py` |
| `app/release_signing.py` | ลายเซ็น Ed25519 ของ release asset (exe/zip) | `release.yml` (`python -m services.app.release_signing`), ฝั่งตรวจใน `services/app/app_updater.py` |
| `app/discord_presence.py` | Discord Rich Presence (App ID ในตัว, `assets/cronus_icon.png`) | `main.py` (`DISCORD_PRESENCE`), `api_routes/discord_routes.py` |

## งานล็อก

| ไฟล์ | ทำอะไร | เชื่อมกับ |
| ---- | --------- | ----------- |
| `logging/safe_rotating_log.py` | file handler หมุนไฟล์แบบกันพัง | `infra/core_logging.py` |
| `logging/log_rate_limiter.py` | จำกัดความถี่ล็อกราย scope | `infra/core_logging.py`, loop ร้อนใน `runtime/*` |
