"use strict";
(function () {
  var STORAGE_KEY = "cronus_lang";
  var DEFAULT_CODE = "en";

  var REGISTRY = Object.freeze({
    en: Object.freeze({
      code: "en",
      label: "EN",
      htmlLang: "en",
      flag: "/assets/flags/gb.png",
      strings: Object.freeze({
        "nav.dashboard": "Dashboard",
        "nav.queue": "Queue",
        "nav.game": "Game",
        "title.dashboard": "Dashboard",
        "title.queue": "Queue",
        "title.game": "Game",
        "queue.autoRejoin": "Auto Rejoin",
        "queue.autoRejoinHint": "Rejoin accounts after disconnect, crash or kick",
        "action.closeRoblox": "Close Roblox",
        "action.addAccounts": "Add Accounts",
        "action.reloadCookies": "Reload Cookies",
        "table.status": "STATUS",
        "table.username": "USERNAME",
        "table.game": "GAME",
        "table.description": "DESCRIPTION",
        "executor.title": "Roblox Executor",
        "executor.hint": "Check Official Roblox compatibility before rejoin",
        "executor.monitor": "Executor compatibility monitor",
        "executor.monitorHint": "Uses Official Roblox version and executor status",
        "executor.select": "Roblox Executor",
        "executor.selectHint": "Select one Windows executor",
        "executor.selectPlaceholder": "Select Executor",
        "executor.path": "Executor path",
        "executor.pathHint": "Browse path for the selected Executor; Stop Auto Rejoin first",
        "executor.browse": "Browse",
        "executor.relaunch": "Auto Relaunch Executor",
        "executor.relaunchHint": "Close Roblox and Executor, reopen, verify Lua loader, then rejoin",
        "executor.autoUpdate": "Auto update Roblox version",
        "executor.autoUpdateHint": "Updates official Roblox client version from Official Roblox CDN",
        "meta.latest": "Roblox latest",
        "meta.compatibility": "Compatibility",
        "meta.relaunch": "Relaunch",
        "meta.local": "Local Executor",
        "executor.checkNow": "Check now",
        "executor.retry": "Retry",
        "visibility.title": "Visibility",
        "visibility.hint": "Show or hide game windows",
        "theme.dark": "Dark",
        "theme.light": "Light",
        "theme.thunderNight": "Thunder Night",
        "visibility.hide": "Hide Roblox windows",
        "visibility.hideHint": "Hidden from screen and taskbar, still listed as Roblox in Task Manager.",
        "running.uptime": "Running: {time}",
        "status.session": "Session",
        "status.onlineOf": "online of",
        "status.virtual": "Virtual",
        "res.threads": "{n} threads",
        "grid.windows": "{n} windows",
        "close.selected": "Close Selected",
        "close.selectedCount": "Close Selected ({n})",
        "accounts.detected": "{n} accounts detected",
        "accounts.detectedOne": "{n} account detected",
        "finish.markOne": "Mark <b>{n} account</b> Finished? Roblox closes and the account is skipped until you Unfinish.",
        "finish.markMany": "Mark <b>{n} accounts</b> Finished? Roblox closes and they are skipped until you Unfinish.",
        "vm.available": "Up to {gb} GB available on the system drive",
        "vm.customSize": "Custom {gb} GB",
        "vm.customUnmanaged": "Custom (Windows reports unmanaged)",
        "vm.usable": "Up to {gb} GB usable (keeps 5 GB headroom)",
        "vm.freeOnC": "{gb} GB free on C:",
        "manualLogin.done": "Manual Login finished ({done}/{total} imported)",
        "vip.empty": "Enter a private server URL",
        "vip.shareLink": "Roblox share link - launches through the Roblox app (room cannot be verified)",
        "vip.noPlace": "No Place ID in this link - paste the full private server link",
        "vip.noCode": "No link code - this link joins a PUBLIC server, not a private one",
        "vip.valid": "VIP link valid",
        "vip.validResolved": "VIP link valid and access code resolved",
        "vip.resolveFailed": "Access code resolve failed",
        "vip.invalid": "VIP link invalid",
        "changelog.whatsNew": "WHAT'S NEW",
        "changelog.gotIt": "Got it",
        "changelog.new": "NEW",
        "changelog.changed": "CHANGED",
        "changelog.fix": "FIX",
        "changelog.removed": "REMOVED",
        "changelog.releaseNotes": "Full release notes"
      })
    }),
    th: Object.freeze({
      code: "th",
      label: "TH",
      htmlLang: "th",
      flag: "/assets/flags/th.png",
      strings: Object.freeze({
        "nav.dashboard": "แดชบอร์ด",
        "nav.queue": "คิว",
        "nav.game": "เกม",
        "title.dashboard": "แดชบอร์ด",
        "title.queue": "คิว",
        "title.game": "เกม",
        "queue.autoRejoin": "เข้าร่วมใหม่อัตโนมัติ",
        "queue.autoRejoinHint": "เข้าร่วมบัญชีใหม่หลังหลุด แครช หรือถูกเตะ",
        "action.closeRoblox": "ปิด Roblox",
        "action.addAccounts": "เพิ่มบัญชี",
        "action.reloadCookies": "โหลดคุกกี้ใหม่",
        "table.status": "สถานะ",
        "table.username": "ชื่อผู้ใช้",
        "table.game": "เกม",
        "table.description": "คำอธิบาย",
        "executor.title": "executor ของ Roblox",
        "executor.hint": "เช็คความเข้ากันได้ของ Roblox ทางการก่อนเข้าร่วมใหม่",
        "executor.monitor": "ตัวตรวจความเข้ากันได้ของ executor",
        "executor.monitorHint": "ใช้เวอร์ชัน Roblox ทางการกับสถานะ executor",
        "executor.select": "executor ของ Roblox",
        "executor.selectHint": "เลือก executor สำหรับ Windows หนึ่งตัว",
        "executor.selectPlaceholder": "เลือก executor",
        "executor.path": "พาธของ executor",
        "executor.pathHint": "หยุด Auto Rejoin ก่อน แล้วเลือกพาธของ executor ที่ต้องการ",
        "executor.browse": "เลือกพาธ",
        "executor.relaunch": "เปิด executor ใหม่อัตโนมัติ",
        "executor.relaunchHint": "ปิด Roblox กับ executor เปิดใหม่ เช็คตัวโหลด Lua แล้วเข้าร่วมใหม่",
        "executor.autoUpdate": "อัปเดตเวอร์ชัน Roblox อัตโนมัติ",
        "executor.autoUpdateHint": "อัปเดตเวอร์ชัน Roblox ทางการจาก CDN ของ Roblox",
        "meta.latest": "Roblox ล่าสุด",
        "meta.compatibility": "ความเข้ากันได้",
        "meta.relaunch": "เปิดใหม่",
        "meta.local": "executor ในเครื่อง",
        "executor.checkNow": "เช็คตอนนี้",
        "executor.retry": "ลองใหม่",
        "visibility.title": "การแสดงหน้าต่าง",
        "visibility.hint": "แสดงหรือซ่อนหน้าต่างเกม",
        "theme.dark": "มืด",
        "theme.light": "สว่าง",
        "theme.thunderNight": "Thunder Night",
        "visibility.hide": "ซ่อนหน้าต่าง Roblox",
        "visibility.hideHint": "ซ่อนจากหน้าจอและทาสก์บาร์ แต่ยังเห็นชื่อ Roblox ใน Task Manager อยู่",
        "running.uptime": "กำลังทำงาน: {time}",
        "status.session": "เซสชัน",
        "status.onlineOf": "ออนไลน์จาก",
        "status.virtual": "Virtual",
        "res.threads": "{n} เธรด",
        "grid.windows": "{n} หน้าต่าง",
        "close.selected": "ปิดที่เลือก",
        "close.selectedCount": "ปิดที่เลือก ({n})",
        "accounts.detected": "ตรวจพบบัญชี {n}",
        "accounts.detectedOne": "ตรวจพบบัญชี {n}",
        "finish.markOne": "ทำเครื่องหมาย <b>{n} บัญชี</b> เป็นเสร็จแล้ว? Roblox จะปิดบัญชีนี้และข้ามไปจนกว่าจะเลิกทำเครื่องหมาย",
        "finish.markMany": "ทำเครื่องหมาย <b>{n} บัญชี</b> เป็นเสร็จแล้ว? Roblox จะปิดบัญชีเหล่านี้และข้ามไปจนกว่าจะเลิกทำเครื่องหมาย",
        "vm.available": "พื้นที่ว่างบนไดรฟ์ระบบสูงสุด {gb} GB",
        "vm.customSize": "กำหนดเอง {gb} GB",
        "vm.customUnmanaged": "กำหนดเอง (Windows รายงานว่าไม่ได้จัดการ)",
        "vm.usable": "ใช้ได้สูงสุด {gb} GB (เหลือที่ว่าง 5 GB)",
        "vm.freeOnC": "ว่างบน C: {gb} GB",
        "manualLogin.done": "เข้าสู่ระบบแบบกำหนดเองเสร็จแล้ว (นำเข้า {done}/{total})",
        "vip.empty": "ใส่ URL เซิร์ฟเวอร์ส่วนตัว",
        "vip.shareLink": "ลิงก์แชร์ของ Roblox - จะเปิดผ่านแอป Roblox (ตรวจสอบห้องไม่ได้)",
        "vip.noPlace": "ลิงก์นี้ไม่มี Place ID - วางลิงก์เซิร์ฟเวอร์ส่วนตัวแบบเต็ม",
        "vip.noCode": "ลิงก์นี้ไม่มีโค้ด - จะเข้าเซิร์ฟเวอร์สาธารณะ ไม่ใช่เซิร์ฟเวอร์ส่วนตัว",
        "vip.valid": "ลิงก์ VIP ใช้ได้",
        "vip.validResolved": "ลิงก์ VIP ใช้ได้และถอดรหัส access code แล้ว",
        "vip.resolveFailed": "ถอดรหัส access code ไม่สำเร็จ",
        "vip.invalid": "ลิงก์ VIP ใช้ไม่ได้",
        "changelog.whatsNew": "มีอะไรใหม่",
        "changelog.gotIt": "เข้าใจแล้ว",
        "changelog.new": "ใหม่",
        "changelog.changed": "เปลี่ยนแปลง",
        "changelog.fix": "แก้ไข",
        "changelog.removed": "ลบออก",
        "changelog.releaseNotes": "ดูรายละเอียด release"
      })
    })
  });

  var TEXT_MAP = Object.freeze({
    "START": "เริ่ม",
    "STOP": "หยุด",
    "Launcher": "Launcher",
    "Active": "ทำงานอยู่",
    "Paused": "หยุดชั่วคราว",
    "Performance": "ประสิทธิภาพ",
    "General": "ทั่วไป",
    "Tools": "เครื่องมือ",
    "Graphic": "กราฟิก",
    "RAM": "RAM",
    "Windows": "หน้าต่าง",
    "Tool": "เครื่องมือ",
    "Lua Manager": "จัดการ Lua",
    "Troubleshoot": "แก้ปัญหา",
    "Cronus Manager": "จัดการ Cronus",
    "Appearance": "รูปลักษณ์",
    "Launcher colors": "สีของ Launcher",
    "Theme": "ธีม",
    "Choose the dashboard and window colors": "เลือกสีของแดชบอร์ดและหน้าต่าง",
    "Online": "ออนไลน์",
    "Queued": "ในคิว",
    "Finished": "เสร็จแล้ว",
    "Captcha": "Captcha",
    "Banned": "ถูกแบน",
    "Suspended": "ถูกระงับ",
    "Locked": "ถูกล็อก",
    "Invalid": "ไม่ถูกต้อง",
    "All": "ทั้งหมด",
    "Idled": "ว่าง",
    "Blocked": "ถูกบล็อก",
    "Recovery": "กำลังกู้คืน",
    "Cooldown": "รอคูลดาวน์",
    "Disconnected": "หลุดการเชื่อมต่อ",
    "Launching": "กำลังเปิด",
    "Rejoining": "กำลังเข้าร่วมใหม่",
    "Waiting For Lua": "รอ Lua",
    "Game Close": "ปิดเกม",
    "Wait for exploit patch": "รอแพตช์ executor",
    "Checking": "กำลังตรวจ",
    "No game": "ไม่มีเกม",
    "Guard Failed": "Guard ล้มเหลว",
    "Cookie Mismatch": "Cookie ไม่ตรง",
    "Resume": "ดำเนินการต่อ",
    "Unmark": "ลบเครื่องหมาย",
    "Delete": "ลบ",
    "selected": "ที่เลือก",
    "Clear": "ล้าง",
    "Reset": "รีเซ็ต",
    "Save Changes": "บันทึกการเปลี่ยนแปลง",
    "Where accounts join.": "บัญชีจะเข้าเกมไหน",
    "Enter Place ID": "ใส่ Place ID",
    "Place ID": "Place ID",
    "Place ID...": "Place ID...",
    "Roblox Place ID to join.": "Place ID ของเกม Roblox ที่จะเข้าร่วม",
    "Game Mode": "โหมดเกม",
    "Shared": "ใช้ร่วมกัน",
    "Per-account": "แยกตามบัญชี",
    "GAME POOL": "คลังเกม",
    "+ Add": "+ เพิ่ม",
    "Game Pool": "คลังเกม",
    "Add games here, then pick one per account on the Accounts page.": "เพิ่มเกมที่นี่ แล้วเลือกให้แต่ละบัญชีในหน้าบัญชี",
    "Only used in Per-account mode.": "ใช้เฉพาะโหมดแยกตามบัญชี",
    "+ Add Game": "+ เพิ่มเกม",
    "Place ID or game link": "Place ID หรือลิงก์เกม",
    "Collapse Game Pool": "ย่อคลังเกม",
    "Assign accounts to these games on the Accounts page. Unassigned accounts don't launch in Per-account mode.": "กำหนดเกมให้บัญชีในหน้าบัญชี บัญชีที่ไม่ได้กำหนดจะไม่เริ่มในโหมดแยกตามบัญชี",
    "Private Server URL": "URL เซิร์ฟเวอร์ส่วนตัว",
    "Server": "เซิร์ฟเวอร์",
    "Private server and multi-client settings.": "ตั้งค่าเซิร์ฟเวอร์ส่วนตัวและหลายไคลเอนต์",
    "Collapse Server": "ย่อเซิร์ฟเวอร์",
    "VIP link to use. Leave empty to avoid sharing one server.": "ลิงก์ VIP ที่จะใช้ ปล่อยว่างถ้าไม่ให้บัญชีแชร์เซิร์ฟเวอร์เดียวกัน",
    "Auto Create Private Server": "สร้างเซิร์ฟเวอร์ส่วนตัวอัตโนมัติ",
    "Free VIP before launch": "สร้าง VIP ฟรีก่อนเริ่ม",
    "Multi Roblox": "เปิดหลาย Roblox",
    "Keep other accounts open": "ไม่ปิดบัญชีอื่น",
    "Block Same Server": "กันเซิร์ฟเวอร์เดียวกัน",
    "Keeps accounts out of the same server. Extras move to another server.": "กันบัญชีไม่ให้อยู่เซิร์ฟเวอร์เดียวกัน ตัวที่เกินจะย้ายไปเซิร์ฟเวอร์อื่น",
    "Shared: all accounts join the Place ID above. Per-account: each account gets its own game. Unassigned accounts won't launch.": "ใช้ร่วมกัน: ทุกบัญชีเข้า Place ID ด้านบน แยกตามบัญชี: กำหนดเกมให้แต่ละบัญชี บัญชีที่ยังไม่กำหนดจะไม่เริ่ม",
    "Check VIP": "ตรวจ VIP",
    "Check whether this VIP link is valid": "ตรวจว่าลิงก์ VIP นี้ใช้ได้หรือไม่",
    "Checking...": "กำลังตรวจ...",
    "Checking link...": "กำลังตรวจลิงก์...",
    "Enter a private server URL first": "ใส่ URL เซิร์ฟเวอร์ส่วนตัวก่อน",
    "FPS, RAM and CPU limits": "จำกัด FPS, RAM และ CPU",
    "FPS Limiter": "ตัวจำกัด FPS",
    "Reduce CPU/GPU usage": "ลดการใช้ CPU/GPU",
    "Limit FPS": "จำกัด FPS",
    "Off = Roblox's normal frame rate.": "ปิด = เฟรมเรตปกติของ Roblox",
    "Cap": "เพดาน",
    "FPS Cap": "จำกัด FPS",
    "Max frames per second per window.": "เฟรมสูงสุดต่อวินาทีต่อหน้าต่าง",
    "FPS": "FPS",
    "CPU Limiter": "ตัวจำกัด CPU",
    "Limit Roblox CPU usage": "จำกัดการใช้ CPU ของ Roblox",
    "Mode": "โหมด",
    "Hard cap or soft fallback": "จำกัดแบบเข้มงวดหรือแบบสำรอง",
    "Hard Cap": "แบบเข้มงวด",
    "Soft": "แบบสำรอง",
    "Default CPU Limit": "ขีดจำกัด CPU เริ่มต้น",
    "5-95% per Roblox": "5-95% ต่อ Roblox หนึ่งตัว",
    "Apply to all accounts": "ใช้กับทุกบัญชี",
    "Use default limit for every live account": "ใช้ขีดจำกัดเริ่มต้นกับบัญชีที่กำลังทำงาน",
    "Username": "ชื่อผู้ใช้",
    "Roblox PID": "PID ของ Roblox",
    "Enabled": "เปิดอยู่",
    "Limit %": "ขีดจำกัด %",
    "Status": "สถานะ",
    "Graphics": "กราฟิก",
    "Graphics quality and process priority": "คุณภาพกราฟิกและลำดับความสำคัญของกระบวนการ",
    "Graphics Quality": "คุณภาพกราฟิก",
    "Set Roblox graphics quality": "ตั้งค่าคุณภาพกราฟิกของ Roblox",
    "Quality Level": "ระดับคุณภาพ",
    "1 = lowest, 10 = highest.": "1 = ต่ำสุด, 10 = สูงสุด",
    "Auto Process Priority": "ปรับลำดับความสำคัญอัตโนมัติ",
    "Set Roblox process priority": "ตั้งลำดับความสำคัญของกระบวนการ Roblox",
    "Priority": "ลำดับความสำคัญ",
    "Applies to every Roblox process.": "มีผลกับทุกโปรเซส Roblox",
    "Low": "ต่ำ",
    "Below normal": "ต่ำกว่าปกติ",
    "Normal": "ปกติ",
    "Above normal": "สูงกว่าปกติ",
    "High": "สูง",
    "Volume": "ระดับเสียง",
    "Roblox master volume (MasterVolume)": "เสียงหลักของ Roblox (MasterVolume)",
    "Mute Roblox": "ปิดเสียง Roblox",
    "Set MasterVolume to 0 (keeps level)": "ตั้ง MasterVolume เป็น 0 โดยยังเก็บระดับเสียงไว้",
    "Volume Level": "ระดับเสียง",
    "0-10, same as the in-game menu": "0-10 เหมือนเมนูในเกม",
    "Roblox Settings": "การตั้งค่า Roblox",
    "Reset GlobalBasicSettings_13.xml": "รีเซ็ต GlobalBasicSettings_13.xml",
    "Delete settings file": "ลบไฟล์การตั้งค่า",
    "State": "สถานะ",
    "Loading": "กำลังโหลด",
    "Path": "พาธ",
    "RAM Limit": "ขีดจำกัด RAM",
    "Close an instance that grows too large.": "ปิด Roblox ตัวที่ใช้ RAM เกินกำหนด",
    "Closes any instance over this size. The account returns to the queue.": "ปิดตัวที่ใช้เกินขนาดนี้ แล้วส่งบัญชีกลับเข้าคิว",
    "Size per instance": "ขนาดต่อหนึ่งตัว",
    "Restart Roblox when memory stays high": "เริ่ม Roblox ใหม่เมื่อใช้ RAM สูงต่อเนื่อง",
    "RAM Cleanup": "ทำความสะอาด RAM",
    "Reduce memory usage.": "ลดการใช้หน่วยความจำ",
    "Frees unused memory on a schedule.": "คืน RAM ที่ไม่ได้ใช้ตามรอบ",
    "Threshold": "ขีดเริ่มต้น",
    "Clean as soon as RAM passes this (50-95%)": "ทำความสะอาดทันทีเมื่อ RAM เกินค่านี้ (50-95%)",
    "Interval": "ช่วงเวลา",
    "Clean every N minutes (min 5)": "ทำความสะอาดทุก N นาที (ขั้นต่ำ 5)",
    "min": "นาที",
    "Not cleaned yet": "ยังไม่ได้ทำความสะอาด",
    "Clean Now": "ทำความสะอาดตอนนี้",
    "Virtual Memory": "หน่วยความจำเสมือน",
    "Extra space for Windows when RAM runs out.": "พื้นที่สำรองให้ Windows ตอน RAM หมด",
    "Current": "ปัจจุบัน",
    "Managed by Windows": "จัดการโดย Windows",
    "Size": "ขนาด",
    "Presets": "ค่าสำเร็จรูป",
    "Based on installed RAM.": "อิงจาก RAM ที่ติดตั้ง",
    "Apply": "ใช้งาน",
    "Changing virtual memory requires a reboot.": "ต้องรีสตาร์ทเครื่องหลังเปลี่ยนหน่วยความจำเสมือน",
    "Apply Virtual Memory": "ใช้หน่วยความจำเสมือน",
    "Revert": "กลับค่าเดิม",
    "Window size, grid and arrangement": "ขนาดหน้าต่าง ตาราง และการจัดวาง",
    "Grid": "ตาราง",
    "Pick the layout": "เลือกแบบจัดวาง",
    "Cell Size": "ขนาดช่อง",
    "Size of each tile in pixels": "ขนาดของแต่ละช่องเป็นพิกเซล",
    "Custom size": "ขนาดกำหนดเอง",
    "Width and height": "กว้างและสูง",
    "Re-arrange existing windows": "จัดหน้าต่างที่เปิดอยู่ใหม่",
    "Apply this grid and size to every open window": "ใช้ตารางและขนาดนี้กับหน้าต่างที่เปิดอยู่ทั้งหมด",
    "Re-arrange now": "จัดใหม่ตอนนี้",
    "Unlock Size": "ปลดล็อกขนาด",
    "Allows windows smaller than Roblox's minimum": "ให้ย่อหน้าต่างได้เล็กกว่าขั้นต่ำของ Roblox",
    "Auto Arrange Window": "จัดหน้าต่างอัตโนมัติ",
    "Places each new window in the next cell": "วางหน้าต่างใหม่ในช่องถัดไป",
    "Auto Resize": "ปรับขนาดอัตโนมัติ",
    "Fits each window to one cell": "ปรับแต่ละหน้าต่างให้พอดีหนึ่งช่อง",
    "Auto Minimize": "ย่อหน้าต่างอัตโนมัติ",
    "Minimizes each window after N seconds": "ย่อแต่ละหน้าต่างหลัง N วินาที",
    "Control how accounts launch and rotate": "กำหนดวิธีเริ่มและสลับบัญชี",
    "Max Concurrent Accounts": "จำนวนบัญชีสูงสุดที่ทำงานพร้อมกัน",
    "Accounts that can run at once": "จำนวนบัญชีที่ทำงานพร้อมกันได้",
    "Delay (Seconds)": "หน่วงเวลา (วินาที)",
    "Wait between launches": "รอระหว่างเปิดบัญชีแต่ละตัว",
    "Automation": "ระบบอัตโนมัติ",
    "Auto Rejoin": "เข้าร่วมใหม่อัตโนมัติ",
    "Rejoin accounts after disconnect, crash or kick": "เข้าร่วมบัญชีใหม่หลังหลุด แครช หรือถูกเตะ",
    "Rejoin, reload and disconnect detection": "เข้าร่วมใหม่ โหลดใหม่ และตรวจการหลุด",
    "Auto Close": "ปิดอัตโนมัติ",
    "Restart Roblox on a timer.": "รีสตาร์ท Roblox ตามเวลา",
    "Minutes": "นาที",
    "Restart Roblox after this many minutes.": "เริ่ม Roblox ใหม่หลังผ่านไปกี่นาที",
    "Seconds": "วินาที",
    "Wait before minimizing each window.": "รอก่อนย่อแต่ละหน้าต่าง",
    "s": "วิ",
    "Currently installed:": "ที่ติดตั้งอยู่:",
    "Roblox Install": "ติดตั้ง Roblox",
    "Wipe or reinstall Roblox": "ล้างหรือติดตั้ง Roblox ใหม่",
    "Uninstall": "ถอนการติดตั้ง",
    "Remove all Roblox data": "ลบข้อมูล Roblox ทั้งหมด",
    "Download latest": "ดาวน์โหลดล่าสุด",
    "Install latest live version": "ติดตั้งเวอร์ชันล่าสุด",
    "Download": "ดาวน์โหลด",
    "Startup and auto farming": "ตั้งค่าตอนเปิดเครื่องและฟาร์ม",
    "Start on Boot": "เริ่มตอนเปิดเครื่อง",
    "Launch Cronus automatically when Windows starts": "เปิด Cronus อัตโนมัติเมื่อ Windows เริ่ม",
    "Start Farming on Boot": "เริ่มฟาร์มตอนเปิดเครื่อง",
    "Start farming 30 seconds after launch": "เริ่มฟาร์ม 30 วินาทีหลังเปิด",
    "Auto Update on Boot": "อัปเดตอัตโนมัติตอนเปิดเครื่อง",
    "Update Cronus before farming on boot": "อัปเดตก่อนฟาร์มทุกครั้งที่เปิดเครื่อง",
    "Dashboard Privacy": "ความเป็นส่วนตัวบนแดชบอร์ด",
    "Hide account names on stream or recording": "ซ่อนชื่อบัญชีตอนสตรีมหรืออัดวิดีโอ",
    "Blur Roblox Names": "เบลอชื่อ Roblox",
    "Blurs names in the accounts table.": "เบลอชื่อในตารางบัญชี",
    "Randomize Display Names": "สุ่มชื่อที่แสดง",
    "Shows random fake names instead of the real ones.": "แสดงชื่อปลอมสุ่มแทนชื่อจริง",
    "Discord Rich Presence": "Discord Rich Presence",
    "Show farming status on your Discord profile": "แสดงสถานะการฟาร์มบนโปรไฟล์ Discord",
    "Enable Rich Presence": "เปิด Rich Presence",
    "Shows your Cronus status in Discord. Open the Discord app first.": "แสดงสถานะ Cronus บน Discord ต้องเปิดแอป Discord ก่อน",
    "Show Accounts": "แสดงจำนวนบัญชี",
    "Include in-game X/Y count": "รวมจำนวนบัญชีในเกม X/Y",
    "Show Game": "แสดงเกม",
    "Include the current Place ID": "รวม Place ID ปัจจุบัน",
    "Connection": "การเชื่อมต่อ",
    "Disabled": "ปิดอยู่",
    "Test": "ทดสอบ",
    "Paste this loader into your executor": "วางตัวโหลดนี้ใน executor ของคุณ",
    "Use Lua": "ใช้ Lua",
    "Off = external detection": "ปิด = ตรวจจากภายนอก",
    "Lua Timeout (Seconds)": "หมดเวลา Lua (วินาที)",
    "Rejoin if Lua does not confirm in time": "ถ้า Lua ไม่ตอบภายในเวลา ก็เข้าร่วมใหม่",
    "LUAU": "LUAU",
    "Copy Loader": "คัดลอกตัวโหลด",
    "Loader": "ตัวโหลด",
    "Custom": "กำหนดเอง",
    "Ready": "พร้อม",
    "Game saved": "บันทึกเกมแล้ว",
    "Queue saved": "บันทึกคิวแล้ว",
    "Farm started": "เริ่มฟาร์มแล้ว",
    "Cancel": "ยกเลิก",
    "Back": "กลับ",
    "Confirm": "ยืนยัน",
    "Import Cookies": "นำเข้า Cookie",
    "Manual Login": "เข้าสู่ระบบแบบกำหนดเอง",
    "Single": "เดี่ยว",
    "Multi": "หลายบัญชี",
    "Cookie Import": "นำเข้า Cookie",
    "Join game": "เข้าร่วมเกม",
    "Select a Roblox version to join with": "เลือกเวอร์ชัน Roblox ที่จะใช้เข้าร่วม",
    "Manage": "จัดการ",
    "No Roblox versions detected on this PC.": "ไม่พบเวอร์ชัน Roblox ในเครื่องนี้",
    "Start Anyway": "เริ่มอยู่ดี",
    "VIRTUAL": "เสมือน",
    "Compatible": "รองรับ",
    "Not compatible": "ไม่รองรับ",
    "Version check unavailable": "เช็คเวอร์ชันไม่ได้",
    "Unknown": "ไม่ทราบ",
    "Idle": "ว่าง",
    "idle": "ว่าง",
    "Stopped": "หยุดแล้ว",
    "Not running": "ไม่ได้ทำงาน",
    "Auto Relaunch is available": "เปิดใหม่อัตโนมัติได้",
    "Selected Executor is not supported": "executor ที่เลือกไม่รองรับ",
    "Executor setup needed": "ต้องตั้งค่า executor",
    "Roblox is running": "Roblox กำลังทำงาน",
    "Action needed": "ต้องดำเนินการ",
    "Saved": "บันทึกแล้ว",
    "Heads up": "โปรดทราบ",
    "Executor settings saved": "บันทึกการตั้งค่า executor แล้ว",
    "Compatibility check complete": "เช็คความเข้ากันได้เสร็จแล้ว",
    "Game": "เกม",
    "Queue": "คิว",
    "Progress": "ความคืบหน้า",
    "Add Accounts": "เพิ่มบัญชี",
    "Mark Finished": "ทำเครื่องหมายเสร็จแล้ว",
    "Delete Account": "ลบบัญชี",
    "Delete accounts": "ลบบัญชี",
    "Removes this account and cookie": "ลบบัญชีนี้และ cookie",
    "Close Roblox": "ปิด Roblox",
    "Close Roblox only": "ปิดเฉพาะ Roblox",
    "Close All Roblox": "ปิด Roblox ทั้งหมด",
    "Closes every Roblox window, Cronus stays running": "ปิดหน้าต่าง Roblox ทั้งหมด Cronus ยังทำงานต่อ",
    "No running Roblox clients.": "ไม่มีไคลเอนต์ Roblox ที่ทำงานอยู่",
    "Select the running Roblox clients to close.": "เลือกไคลเอนต์ Roblox ที่ทำงานอยู่เพื่อปิด",
    "Could not load running clients.": "โหลดไคลเอนต์ที่ทำงานอยู่ไม่ได้",
    "Loading running clients…": "กำลังโหลดไคลเอนต์ที่ทำงานอยู่…",
    "Select All": "เลือกทั้งหมด",
    "Sign in via a popup browser. 2FA, captcha, passkey - all you.": "เข้าสู่ระบบผ่านหน้าต่างเบราว์เซอร์ที่เด้งขึ้นมา 2FA, captcha และ passkey ให้คุณกรอกเอง",
    "Paste user:pass:cookie or cookie-only lines.": "วางบรรทัด user:pass:cookie หรือ cookie อย่างเดียว",
    "Manual Login - Single": "เข้าสู่ระบบแบบกำหนดเอง - เดี่ยว",
    "Manual Login - Multi": "เข้าสู่ระบบแบบกำหนดเอง - หลายบัญชี",
    "Username (optional)": "ชื่อผู้ใช้ (ไม่บังคับ)",
    "Password (optional, never stored)": "รหัสผ่าน (ไม่บังคับ ไม่ถูกบันทึก)",
    "Start": "เริ่ม",
    "user:pass per line": "user:pass บรรทัดละบัญชี",
    "DETECTED": "ตรวจพบ",
    "No accounts detected yet": "ยังไม่พบบัญชี",
    "Accepts": "รับ",
    "cookie only": "เฉพาะ cookie",
    "or": "หรือ",
    "(one per line).": "(บรรทัดละหนึ่งรายการ)",
    "Enter": "ใส่",
    "One account. Enter optional credentials, sign in once.": "หนึ่งบัญชี ใส่ข้อมูลเข้าสู่ระบบถ้าต้องการ แล้วเข้าสู่ระบบครั้งเดียว",
    "Paste user:pass per line. Popups open one after another.": "วาง user:pass บรรทัดละบัญชี หน้าต่างจะเปิดทีละอัน",
    "Credentials are": "ข้อมูลเข้าสู่ระบบ",
    "optional": "ไม่บังคับ",
    "- they only prefill the popup.": "- ใช้เติมในหน้าต่างที่เด้งขึ้นมาเท่านั้น",
    "2FA, captcha and passkey": "2FA, captcha และ passkey",
    "are completed by you, then the cookie is captured automatically.": "ให้คุณกรอกเอง จากนั้นระบบจะเก็บ cookie ให้อัตโนมัติ",
    "Add description": "เพิ่มคำอธิบาย",
    "No accounts match the current filter": "ไม่มีบัญชีที่ตรงกับตัวกรอง",
    "No accounts yet": "ยังไม่มีบัญชี",
    "Paste user;pass lines or cookies, import a file, or pull them from a Google Sheet.": "วางบรรทัด user;pass หรือคุกกี้ นำเข้าไฟล์ หรือดึงจาก Google Sheet",
    "No accounts": "ไม่มีบัญชี",
    "Deletes GlobalBasicSettings_13.xml. Roblox recreates it on the next launch.": "ลบ GlobalBasicSettings_13.xml แล้ว Roblox จะสร้างใหม่ตอนเปิดครั้งถัดไป",
    "Up to -- GB available on the system drive": "พื้นที่ว่างบนไดรฟ์ระบบสูงสุด -- GB",
    "roblox username": "ชื่อผู้ใช้ Roblox",
    "password": "รหัสผ่าน",
    "Opening popup browser...": "กำลังเปิดหน้าต่างเบราว์เซอร์...",
    "Copying loader...": "กำลังคัดลอกตัวโหลด...",
    "Loading Lua...": "กำลังโหลด Lua...",
    "Loading versions...": "กำลังโหลดเวอร์ชัน...",
    "No versions found. Use Manage to repair or reinstall Roblox.": "ไม่พบเวอร์ชัน ใช้ Manage เพื่อซ่อมหรือติดตั้ง Roblox ใหม่",
    "Click trash again to delete": "กดถังขยะอีกครั้งเพื่อลบ",
    "Marked Finished": "ทำเครื่องหมายเสร็จแล้ว",
    "Roblox closed": "ปิด Roblox แล้ว",
    "Skipped to next account": "ข้ามไปบัญชีถัดไป",
    "Back to normal": "กลับสู่ปกติ",
    "Unknown action": "ไม่รู้จักคำสั่ง",
    "Cronus Manager saved": "บันทึกจัดการ Cronus แล้ว",
    "Lua Manager saved": "บันทึกจัดการ Lua แล้ว",
    "RAM Cleanup saved": "บันทึกทำความสะอาด RAM แล้ว",
    "Reboot required": "ต้องรีสตาร์ทเครื่อง",
    "Settings applied. Reboot Windows to apply the setting.": "ใช้ค่าแล้ว รีสตาร์ท Windows เพื่อให้มีผล",
    "Reverted to System Managed. Reboot Windows to apply the setting.": "กลับไปใช้ค่าที่ระบบจัดการแล้ว รีสตาร์ท Windows เพื่อให้มีผล",
    "Virtual memory staged. Press Apply.": "เตรียมหน่วยความจำเสมือนแล้ว กด Apply",
    "Later": "ภายหลัง",
    "OK": "ตกลง",
    "Update": "อัปเดต",
    "Retry update check": "ลองตรวจอัปเดตใหม่",
    "(No game)": "(ไม่มีเกม)",
    "Current Version:": "เวอร์ชันปัจจุบัน:",
    "No cookies entered": "ยังไม่ได้ใส่ cookie",
    "No games yet. Add a Place ID above.": "ยังไม่มีเกม เพิ่ม Place ID ด้านบน",
    "No launch target. Start stays blocked until you assign a game.": "ยังไม่มีเป้าหมายการเริ่ม START จะถูกบล็อกจนกว่าจะกำหนดเกม",
    "You use Shared game mode. Switch Game Mode to Per-account to assign games.": "คุณใช้โหมด Shared เปลี่ยนเป็น Per-account เพื่อกำหนดเกม",
    "Set game": "ตั้งเกม",
    "Game added": "เพิ่มเกมแล้ว",
    "Game deleted": "ลบเกมแล้ว",
    "Skip": "ข้าม",
    "Old": "เก่า",
    "Last": "ล่าสุด",
    "Select Executor": "เลือก executor",
    "Minimize": "ย่อหน้าต่าง",
    "Maximize": "ขยายหน้าต่าง",
    "Close": "ปิด",
    "Toggle sidebar": "ย่อ/ขยายแถบด้านข้าง",
    "Resource monitor": "ตัวตรวจทรัพยากร",
    "Toggle resource monitor": "เปิด/ปิดตัวตรวจทรัพยากร",
    "Search accounts": "ค้นหาบัญชี",
    "Search accounts...": "ค้นหาบัญชี...",
    "Selected accounts": "บัญชีที่เลือก",
    "Visible columns": "คอลัมน์ที่แสดง",
    "Resume selected CAPTCHA accounts": "ดำเนินการต่อบัญชี CAPTCHA ที่เลือก",
    "Clear a Banned or Suspended mark": "ลบเครื่องหมายแบนหรือระงับ",
    "Clear selection": "ล้างการเลือก",
    "Drag to reorder": "ลากเพื่อจัดลำดับ",
    "Collapse": "ย่อ",
    "Collapse Game": "ย่อเกม",
    "Private server URL": "URL เซิร์ฟเวอร์ส่วนตัว",
    "Collapse Performance": "ย่อประสิทธิภาพ",
    "Collapse Graphics": "ย่อกราฟิก",
    "Quality level slider": "แถบเลื่อนระดับคุณภาพ",
    "Collapse Volume": "ย่อเสียง",
    "Volume level slider": "แถบเลื่อนระดับเสียง",
    "Collapse Roblox Settings": "ย่อการตั้งค่า Roblox",
    "Collapse RAM Limit": "ย่อขีดจำกัด RAM",
    "Custom MB": "MB กำหนดเอง",
    "Collapse RAM Cleanup": "ย่อทำความสะอาด RAM",
    "Collapse Virtual Memory": "ย่อหน่วยความจำเสมือน",
    "Back to system managed": "กลับไปให้ระบบจัดการ",
    "Collapse Windows": "ย่อหน้าต่าง",
    "Collapse Queue": "ย่อคิว",
    "Collapse Automation": "ย่อระบบอัตโนมัติ",
    "seconds": "วินาที",
    "windows": "หน้าต่าง",
    "Collapse Roblox Install": "ย่อติดตั้ง Roblox",
    "Collapse Roblox Executor": "ย่อ executor ของ Roblox",
    "Select Executor first": "เลือก executor ก่อน",
    "Collapse Cronus Manager": "ย่อจัดการ Cronus",
    "Collapse Dashboard Privacy": "ย่อความเป็นส่วนตัวบนแดชบอร์ด",
    "Collapse Discord Rich Presence": "ย่อ Discord Rich Presence",
    "Collapse Lua": "ย่อ Lua",
    "Copy loader": "คัดลอกตัวโหลด",
    "playing": "กำลังเล่น",
    "visits": "เข้าชม",
    "per server": "ต่อเซิร์ฟเวอร์",
    "by": "โดย",
    "Roblox experience": "ประสบการณ์จาก Roblox",
    "Exploits Manager": "จัดการ Exploits",
    "Needs Attention": "ต้องดูแล",
    "Blur": "เบลอ",
    "Overlay": "ซ่อนหน้าต่าง",
    "Columns": "คอลัมน์",
    "Import File": "นำเข้าไฟล์",
    "Ctrl F": "Ctrl F",
    "Drag column edges to resize": "ลากขอบคอลัมน์เพื่อปรับความกว้าง",
    "Selected": "ที่เลือก",
    "Select all": "เลือกทั้งหมด",
    "Finish": "ทำเสร็จ",
    "Unfinish": "เลิกทำเสร็จ",
    "Reset column widths": "รีเซ็ตความกว้างคอลัมน์",
  });

  var current = REGISTRY[DEFAULT_CODE];

  function isCode(value) {
    return Object.prototype.hasOwnProperty.call(REGISTRY, value);
  }

  function parseCode(raw) {
    return isCode(raw) ? raw : DEFAULT_CODE;
  }

  function readStoredCode() {
    var raw = null;
    try {
      raw = window.localStorage && window.localStorage.getItem(STORAGE_KEY);
    } catch (error) {
      raw = null;
    }
    return parseCode(raw);
  }

  function persist(code) {
    if (typeof window.__cronusStore === "function") {
      window.__cronusStore(STORAGE_KEY, code);
    }
  }

  function get() {
    return current;
  }

  function format(template, params) {
    if (!params) return template;
    return String(template).replace(/\{(\w+)\}/g, function (match, name) {
      return Object.prototype.hasOwnProperty.call(params, name)
        ? String(params[name])
        : match;
    });
  }

  function t(key, params) {
    var template = key;
    if (Object.prototype.hasOwnProperty.call(current.strings, key)) {
      template = current.strings[key];
    } else if (Object.prototype.hasOwnProperty.call(REGISTRY[DEFAULT_CODE].strings, key)) {
      template = REGISTRY[DEFAULT_CODE].strings[key];
    }
    return format(template, params);
  }

  function text(key, fallback, params) {
    var value = t(key, params);
    return value && value !== key ? value : fallback;
  }

  function set(code) {
    if (!isCode(code)) return false;
    current = REGISTRY[code];
    persist(code);
    apply();
    return true;
  }

  function applyStrings() {
    var nodes = document.querySelectorAll("[data-i18n]");
    for (var i = 0; i < nodes.length; i += 1) {
      nodes[i].textContent = t(nodes[i].getAttribute("data-i18n"));
    }
  }

  function translateTextNode(node, toThai) {
    if (!node || node.nodeType !== 3) return;
    var raw = node.nodeValue;
    if (!raw) return;
    if (node.__cronusLang === current.code && node.__cronusLast === raw) return;
    if (
      node.__cronusSource === undefined ||
      (node.__cronusLast !== undefined && node.__cronusLast !== raw)
    ) {
      node.__cronusSource = raw;
    }
    var source = node.__cronusSource;
    var key = source.trim();
    var mapped =
      toThai && key && Object.prototype.hasOwnProperty.call(TEXT_MAP, key)
        ? TEXT_MAP[key]
        : key;
    var at = source.indexOf(key);
    var next = source.slice(0, at) + mapped + source.slice(at + key.length);
    node.__cronusLang = current.code;
    node.__cronusLast = next;
    if (raw !== next) node.nodeValue = next;
  }

  function walkText(root) {
    if (!root || typeof NodeFilter === "undefined") return;
    var toThai = current.code === "th";
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null, false);
    var node = walker.currentNode;
    while (node) {
      translateTextNode(node, toThai);
      node = walker.nextNode();
    }
  }

  function applyAttributes() {
    var toThai = current.code === "th";
    var nodes = document.querySelectorAll("[title],[aria-label],[placeholder]");
    var names = ["title", "aria-label", "placeholder"];
    for (var i = 0; i < nodes.length; i += 1) {
      var sources = nodes[i].__cronusAttrSource;
      if (!sources) {
        sources = {};
        nodes[i].__cronusAttrSource = sources;
      }
      for (var j = 0; j < names.length; j += 1) {
        var name = names[j];
        var value = nodes[i].getAttribute(name);
        if (!value) continue;
        if (!(name in sources)) sources[name] = value;
        var key = sources[name].trim();
        var next =
          toThai && key && Object.prototype.hasOwnProperty.call(TEXT_MAP, key)
            ? TEXT_MAP[key]
            : key;
        if (value !== next) nodes[i].setAttribute(name, next);
      }
    }
  }

  var textObserver = null;
  function observeText() {
    if (textObserver || !document.body || typeof MutationObserver === "undefined") return;
    textObserver = new MutationObserver(function (records) {
      for (var i = 0; i < records.length; i += 1) {
        var record = records[i];
        if (record.type === "characterData") {
          translateTextNode(record.target, current.code === "th");
        } else if (record.type === "childList") {
          for (var j = 0; j < record.addedNodes.length; j += 1) {
            walkText(record.addedNodes[j]);
          }
        }
      }
    });
    textObserver.observe(document.body, {
      childList: true,
      subtree: true,
      characterData: true,
    });
  }

  function apply() {
    document.documentElement.lang = current.htmlLang;

    var flag = document.getElementById("cronus-lang-flag");
    if (flag) flag.src = current.flag;

    var code = document.getElementById("cronus-lang-code");
    if (code) code.textContent = current.label;

    var trigger = document.getElementById("cronus-lang-btn");
    if (trigger) {
      trigger.setAttribute("aria-label", current.code === "th" ? "เปลี่ยนภาษา" : "Language");
    }

    var options = document.querySelectorAll("#cronus-lang-menu [data-lang]");
    for (var i = 0; i < options.length; i += 1) {
      var selected = options[i].getAttribute("data-lang") === current.code;
      options[i].setAttribute("aria-checked", selected ? "true" : "false");
      options[i].classList.toggle("is-selected", selected);
    }

    applyStrings();
    walkText(document.body);
    applyAttributes();
  }

  function wire() {
    var wrapper = document.getElementById("cronus-lang");
    var trigger = document.getElementById("cronus-lang-btn");
    var menu = document.getElementById("cronus-lang-menu");
    if (!wrapper || !trigger || !menu) return;

    function close() {
      menu.hidden = true;
      trigger.setAttribute("aria-expanded", "false");
    }

    trigger.addEventListener("click", function (event) {
      event.stopPropagation();
      var willOpen = menu.hidden;
      menu.hidden = !willOpen;
      trigger.setAttribute("aria-expanded", willOpen ? "true" : "false");
    });

    var options = menu.querySelectorAll("[data-lang]");
    for (var i = 0; i < options.length; i += 1) {
      options[i].addEventListener("click", function (event) {
        event.stopPropagation();
        set(this.getAttribute("data-lang"));
        close();
        trigger.focus();
      });
    }

    document.addEventListener("click", function (event) {
      if (!wrapper.contains(event.target)) close();
    });

    document.addEventListener("keydown", function (event) {
      if ((event.key === "Escape" || event.key === "Esc") && !menu.hidden) {
        close();
        trigger.focus();
      }
    });
  }

  function init() {
    if (document.documentElement.dataset.cronusLangInit === "1") return;
    document.documentElement.dataset.cronusLangInit = "1";
    current = REGISTRY[readStoredCode()];
    apply();
    wire();
    observeText();
  }

  window.CronusLanguage = Object.freeze({
    get: get,
    set: set,
    t: t,
    text: text
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
