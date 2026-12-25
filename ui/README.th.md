# ui/: หน้าแดชบอร์ด (ไม่ต้องบิลด์, ESM + CSS ล้วน)

`desktop/ui_dashboard.py` เสิร์ฟโฟลเดอร์นี้ที่ `/` กับ `/ui/` พร้อม header `no-store` (middleware ใน `main.py`) เรียก `api_routes/*` ผ่าน `runtime/api.js` ไม่มี `__init__.py` (asset เว็บ ไม่ใช่แพ็กเกจ Python)

| เส้นทาง | ทำอะไร | เชื่อมกับ |
| ---- | --------- | ----------- |
| `index.html` | เชลล์หน้าเดียว (ปุ่ม START, nav, ช่อง token/เวอร์ชัน) | `app.js`, `desktop/webview_window.py` เป็นโฮสต์ |
| `titlebar.js` | title bar วาดบนหน้าเว็บ (เฉพาะ WebView2 เดสก์ท็อป): ลากหน้าต่าง + ปุ่มควบคุมผ่านบริดจ์ `qtwebview2` | `styles/titlebar.css`, `desktop/webview_window.py` |
| `app.js` | ทางเข้า ESM เป็น `components/customSelect.js`, `app/dashboard.js` |  |
| `dashboard.css` | bundle เก่า (สไตล์จริงอยู่ใน `styles/`) |  |
| `app/dashboard.js` | logic หลัก (ค้นหา, ฟิลเตอร์, START) | `runtime/api.js`, `components/accountsTable.js` |
| `components/accountsTable.js` | ตาราง `#/STATUS/USERNAME/GAME/DESCRIPTION` + ข้อความตอนว่าง | `api_routes/accounts_routes.py` |
| `components/customSelect.js` | วิดเจ็ต select แบบ custom |  |
| `components/feedback.js` | toast/modal |  |
| `components/icons.js` | ชุดไอคอน |  |
| `events/bindings.js` | ผูกอีเวนต์ DOM |  |
| `panels/settingsPanels.js` | พาเนลตั้งค่า | `api_routes/config_routes.py`, `api_routes/settings_state.py` |
| `panels/ramExtra.js` | พาเนล RAM เสริม | `api_routes/performance_routes.py` |
| `runtime/api.js` | ไคลเอนต์ fetch ทุก route | `api_routes/*` |
| `runtime/status.js` | เม็ดสถานะ (Online/Queued/Finished/Captcha/Banned/… + timer Running) | `runtime/runtime_view_model.py` ผ่าน `runtime_routes.py` |
| `runtime/accountStatus.js` | ชิปสถานะรายบัญชี |  |
| `runtime/gamesManager.js` | UI คลังเกม (แจ้งจำนวนบัญชีที่กำลังสลับเกมสด) | `api_routes/games_routes.py` + `domain/games.py` |
| `runtime/executorCompatibility.js` | ป้าย compat ของ executor + แบนเนอร์รอแพตช์ | `services/executor_compatibility.py` ผ่าน `system_routes.py` |
| `runtime/cronusManager.js` | การ์ดเวอร์ชัน/ติดตั้งไคลเอนต์ | `services/roblox_install_manager.py` ผ่าน `system_routes.py` |
| `runtime/robloxSettingsCard.js` | การ์ด graphics/FPS | `services/performance_settings.py` ผ่าน `performance_routes.py` |
| `runtime/perfGuard.js` | กราฟสด CPU/RAM/VIRTUAL | `services/resource_monitor.py` ผ่าน `system_routes.py` |
| `runtime/updateNotice.js` | toast อัปเดต | `services/app_version_check.py`, `services/app_updater.py` |
| `runtime/customUi.js` | UI เบ็ดเตล็ดแยกจาก `ui_dashboard.py` |  |
| `runtime/hoverScrollbar.js`, `runtime/zoomLock.js` | เก็บงาน scroll/zoom |  |
| `runtime/sidebarFlyout.js` | ย่อ sidebar เป็นแถบไอคอน; ชี้แล้วโชว์ชื่อแบบกระชับ | `styles/sidebar-collapse.css` |
| `styles/*.css` (12) | ธีมแยกส่วน: `tokens`, `base-layout`, `controls-tables`, `accounts-dashboard`, `cards-modals-responsive` ฯลฯ |  |
| `styles/tokens.css` | แหล่งรวมสีทั้งหมด: `:root` (ธีม dark เริ่มต้น) + บล็อก `[data-theme="..."]` | `runtime/theme.js`, `domain/theme.py` |
| `runtime/theme.js` | ตัวจัดการธีมกลาง: ตั้ง `data-theme`, จำค่าที่เลือก, ซิงก์สีหน้าต่าง Qt ผ่าน `window.qtwebview2.api.setTheme`, ส่ง event `cronus:themechange` | `styles/tokens.css`, `desktop/ui_dashboard.py`, `desktop/webview_window.py` |
| `styles/sidebar-collapse.css` | แถบไอคอนแบบย่อ, ป้ายจำนวนบัญชี, การ์ด Session แนวตั้ง, ป้ายชื่อตอนชี้ | `runtime/sidebarFlyout.js` |
| `styles/titlebar.css` | เลย์เอาต์/สี/ปุ่มของ title bar เว็บ (ซ่อนใน browser fallback) | `titlebar.js`, `index.html` |
| `fonts/` | เว็บฟอนต์ `woff2` (ต้นฉบับ: `assets/fonts/` + `OFL.txt`) |  |

### โทเคนสี / ธีม

สีทั้งหมดอยู่ในที่เดียว: `styles/tokens.css` (`:root` คือธีม dark เริ่มต้น และมีบล็อก `[data-theme="id"]` สำหรับธีมอื่น) CSS ของ component ใช้ `var(--token)` ทั้งหมด ส่วน `styles/theme-overrides.css` มีไว้ override component เท่านั้น ไม่ประกาศโทเคนซ้ำ สีฝั่ง Python อยู่ใน `domain/theme.py` และใช้ชื่อธีมเดียวกัน

วิธีแก้สี: แก้โทเคนใน `styles/tokens.css` และค่าที่ตรงกันใน `domain/theme.py` วิธีเพิ่มธีมใหม่:
1. เพิ่มบล็อก `[data-theme="my-theme"]` ใน `styles/tokens.css` โดยเขียนทับเฉพาะโทเคนที่ต่างจากเดิม
2. ลงทะเบียน `"my-theme"` ใน `THEMES` ของ `runtime/theme.js` และ `THEMES` ของ `domain/theme.py`
3. เพิ่ม `<option value="my-theme">` ใน select Theme ของ `index.html` (`cronus-theme-card`) พร้อมคำแปลใน `runtime/language.js`
4. เปลี่ยนธีมใน Cronus Manager → รูปลักษณ์ หรือด้วย `window.CronusTheme.set("my-theme")`

หลังแก้ CSS/JS ต้อง bump `?v=` ตามที่ระบุใน `AGENTS.md`

### สรุป

ฟรอนต์แดชบอร์ดเป็น ESM + CSS ล้วน ไม่มี build step เสิร์ฟที่ `/` กับ `/ui/` พร้อม header `no-store` ข้อมูลทั้งหมดมาจาก `api_routes/*` ผ่าน `runtime/api.js`
