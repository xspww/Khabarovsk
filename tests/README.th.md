# tests/: ยูนิตเทสต์ (ไม่มี Windows, ไม่มีเน็ตเวิร์ก, ไม่มีเบราว์เซอร์)

รัน: `python -m unittest discover -s tests` (CI: `compileall` แล้วรันคำสั่งนี้) ไม่มี `__init__.py` แต่ละไฟล์ปิดในตัวเองด้วย dict/fixture ล้วน คลุม helper ล้วนใน `domain/` + `runtime/` (+ ส่วนล้วนของ `services/`/`desktop/`) การเรียก Roblox จริงกับหน้าต่าง WebView2 ตั้งใจไม่เทส

| ไฟล์ | คลุม | เชื่อมกับ |
| ---- | ------ | ----------- |
| `test_status_priority.py` | ลำดับสถานะ + identity ฝัง + แยก hold + preview ของ record | `domain/account_model.py`, `api_routes/account_records.py` (`from core import account_launch_block_reason`) |
| `test_start_readiness.py` | ตารางตัดสินความพร้อม START | `runtime/farm/start_readiness.py` |
| `test_moderation_monitor.py` | ตัวเฝ้า moderation เบื้องหลัง: 403 "User is moderated" แยกเป็น Locked ก่อน Banned, resolve ไม่ได้จะไม่ mark, ข้ามบัญชีที่ติด Locked/Captcha/Recovery แต่ Suspended ยังตรวจต่อ | `runtime/maintenance/maintenance_moderation.py`, `services/guards/verify_guard.py`, `services/guards/ban_guard.py`, `services/guards/captcha_guard.py` |
| `test_moderation_fallback.py` | 403 "User is moderated" ที่ resolve ไม่ได้ (error หรือ unknown): import ไม่เขียน Banned, worker retry เหมือน transient; Locked/Banned ที่ยืนยันแล้วยัง mark ถูกต้อง | `services/account/account_hybrid.py`, `runtime/account/account_worker.py`, `services/roblox/roblox_identity.py` |
| `test_settings_state.py` | อะแดปเตอร์ settings แบบ dict | `api_routes/settings_state.py` |
| `test_recovery_policy.py` | helper recovery แบบ single-owner | `runtime/recovery/recovery_policy.py` |
| `test_process_binding.py` | predicate ผูก PID เป็นบัญชี (dict ล้วน) | `services/roblox/roblox_processes.py` |
| `test_process_proof_policy.py` | ตัวให้คะแนนทรัพยากรแบบ single-owner | `services/process/process_proof_policy.py` |
| `test_roblox_windows.py` | กฎแจกแจงหน้าต่าง (ไม่มี Win32) | `services/roblox/roblox_windows.py` |
| `test_manual_login.py` | เซสชัน Manual Login (ไม่มีเบราว์เซอร์/เน็ตเวิร์ก) | `services/account/manual_login_service.py` |
| `test_lua_hardening.py` | ความเปราะของ path ตัวช่วย Lua | `lua/run_in_executor.lua`, `api_routes/lua_routes.py` |
| `test_cookie_verdict.py` | mapping คำตัดสิน cookie (ล้วน ไม่มี store) | `services/roblox/roblox_validation.py` |
| `test_desktop_executors.py` | กันถดถอย lazy-import ของ executor มาตรฐาน (Qt/shiboken) | `desktop/webview_window.py` |
| `test_install_cleanup.py` | ล้างเวอร์ชันเก่า (ไฟล์ล้วน ไม่ต้องมี Roblox) | `services/roblox/roblox_install_manager.py` |
| `test_launch_target.py` | แตกแขนงตัวประกอบ launch-target | `services/roblox/roblox_launch_service.py` |
| `test_process_backend_wiring.py` | เส้น binder: ทุกชื่อที่ผูกไว้ต้อง resolve ได้ (AST + import) | `services/process/process_backend.py` |
| `test_recovery_seam.py` | ความแคบของ recovery seam (router ผ่าน 7 แอ็กชันเท่านั้น) | `runtime/recovery/recovery_seam.py`, `runtime/recovery/recovery_signal_router.py` |
| `test_vip_links.py` | helper ลิงก์ VIP (กรองราย place, shared-direct) | `domain/roblox_private_servers.py` |
| `test_game_switch.py` | สลับเกมขณะรัน: เทียบ target + rejoin/stop เมื่อ assign/config/แก้เกม | `services/roblox/game_switch.py`, `api_routes/games_routes.py`, `api_routes/config_routes.py` |
| `test_farm_runtime_reset.py` | ลำดับ reset runtime ของ farm ตอน stop/Finished (kill เป็น reset เป็น bump revision) | `runtime/farm/farm.py` |
| `test_console_activity.py` | กุญแจ identity ของคอนโซล, ตัวนับ, แจ้ง start ล้มเหลว, redact ก่อนออกจอ | `infra/console_activity.py`, `infra/core_logging.py` |
| `test_cookie_decrypt_recovery.py` | blob `dpapi:v1` จากเครื่องอื่น/เสียหาย: อ่านไฟล์ทั้งไฟล์ได้ต่อ, blob ยังอยู่, `cookie_state` รายงาน `unreadable` | `services/account/account_hybrid.py` |
| `test_force_rejoin_result.py` | ผล rejoin แบบแมนนวลต้องส่งถึงผู้เรียก และ retry แมนนวลต้องปลดเฉพาะ hold FAILED ชั่วคราว | `runtime/farm/farm.py`, `runtime/recovery/recovery_reports.py`, `runtime/recovery/recovery_signal_router.py`, `runtime/recovery/recovery_txn.py`, `services/account/auth_gate.py`, `services/guards/captcha_guard.py` |
| `test_runtime_view_model_status.py` | ป้ายสถานะใน dashboard หลังเน็ตหลุด (ต้องไม่โชว์ "Game Close" ที่ค้างอยู่) | `runtime/observability/runtime_view_model.py` |
