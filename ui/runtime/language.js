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
        "visibility.hide": "Hide Roblox windows",
        "visibility.hideHint": "Hidden from screen and taskbar, still listed as Roblox in Task Manager."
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
        "visibility.hide": "ซ่อนหน้าต่าง Roblox",
        "visibility.hideHint": "ซ่อนจากหน้าจอและทาสก์บาร์ แต่ยังเห็นชื่อ Roblox ใน Task Manager อยู่"
      })
    })
  });

  var TEXT_MAP = Object.freeze({
    "START": "เริ่ม",
    "STOP": "หยุด",
    "Launcher": "Launcher",
    "Performance": "ประสิทธิภาพ",
    "Graphic": "กราฟิก",
    "RAM": "RAM",
    "Windows": "หน้าต่าง",
    "Tool": "เครื่องมือ",
    "Lua Manager": "จัดการ Lua",
    "Troubleshoot": "แก้ปัญหา",
    "Cronus Manager": "จัดการ Cronus",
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
    "Which place accounts join.": "บัญชีแต่ละตัวจะเข้า place ไหน",
    "Enter Place ID": "ใส่ Place ID",
    "Place ID": "Place ID",
    "Roblox Place ID to join.": "Place ID ของเกม Roblox ที่จะเข้าร่วม",
    "Game Mode": "โหมดเกม",
    "Shared": "ใช้ร่วมกัน",
    "Per-account": "แยกตามบัญชี",
    "GAME POOL": "คลังเกม",
    "+ Add": "+ เพิ่ม",
    "Assign accounts to these games on the Accounts page. Unassigned accounts don't launch in Per-account mode.": "กำหนดเกมให้บัญชีในหน้าบัญชี บัญชีที่ไม่ได้กำหนดจะไม่เริ่มในโหมดแยกตามบัญชี",
    "Private Server URL": "URL เซิร์ฟเวอร์ส่วนตัว",
    "Default VIP link - leave empty so accounts don't share a server": "ลิงก์ VIP เริ่มต้น ปล่อยว่างไว้ถ้าไม่ต้องการให้บัญชีใช้เซิร์ฟเวอร์เดียวกัน",
    "Auto Create Private Server": "สร้างเซิร์ฟเวอร์ส่วนตัวอัตโนมัติ",
    "Free VIP before launch": "ใช้ VIP ฟรีก่อนเริ่ม",
    "Multi Roblox": "หลาย Roblox",
    "Keep other accounts open": "ปล่อยบัญชีอื่นไว้",
    "Block Same Server": "กันเซิร์ฟเวอร์เดียวกัน",
    "This setting prevents accounts from sharing one JobId. The app moves extra accounts to another server.": "ตั้งค่านี้กันไม่ให้บัญชีใช้ JobId เดียวกัน แอปจะย้ายบัญชีที่ซ้ำไปเซิร์ฟเวอร์อื่น",
    "FPS, RAM and CPU limits": "จำกัด FPS, RAM และ CPU",
    "FPS Limiter": "ตัวจำกัด FPS",
    "Reduce CPU/GPU usage": "ลดการใช้ CPU/GPU",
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
    "Auto Process Priority": "ปรับลำดับความสำคัญอัตโนมัติ",
    "Set Roblox process priority": "ตั้งลำดับความสำคัญของกระบวนการ Roblox",
    "Priority": "ลำดับความสำคัญ",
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
    "Closes any instance over the size below. The account goes back to the queue.": "ปิดตัวที่เกินขนาดด้านล่าง แล้วส่งบัญชีกลับเข้าคิว",
    "Size per instance": "ขนาดต่อหนึ่งตัว",
    "Restart Roblox when memory stays high": "เริ่ม Roblox ใหม่เมื่อใช้ RAM สูงต่อเนื่อง",
    "RAM Cleanup": "ทำความสะอาด RAM",
    "Keep memory usage down.": "ลดการใช้ RAM",
    "Save your RAM usage.": "ประหยัด RAM",
    "Threshold": "ขีดเริ่มต้น",
    "Clean immediately when RAM exceeds this (50-95%)": "ทำความสะอาดทันทีเมื่อ RAM เกินค่านี้ (50-95%)",
    "Interval": "ช่วงเวลา",
    "Clean every N minutes (min 5)": "ทำความสะอาดทุก N นาที (ขั้นต่ำ 5)",
    "min": "นาที",
    "Not cleaned yet": "ยังไม่ได้ทำความสะอาด",
    "Clean Now": "ทำความสะอาดตอนนี้",
    "Virtual Memory": "หน่วยความจำเสมือน",
    "Give Windows more room when physical memory runs out.": "พอ RAM หมด Windows ก็จะมีพื้นที่ใช้เพิ่ม",
    "Current": "ปัจจุบัน",
    "Managed by Windows": "จัดการโดย Windows",
    "Size": "ขนาด",
    "Presets": "ค่าที่ตั้งไว้",
    "Sized against installed memory.": "คำนวณจาก RAM ที่ติดตั้ง",
    "Apply": "ใช้",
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
    "Apply current grid + size to all open Roblox windows": "ใช้ตารางและขนาดปัจจุบันกับหน้าต่าง Roblox ที่เปิดอยู่",
    "Re-arrange now": "จัดใหม่ตอนนี้",
    "Unlock Size": "ปลดล็อกขนาด",
    "Lets Roblox windows be resized below their normal minimum size": "ให้ย่อหน้าต่าง Roblox ได้ต่ำกว่าขนาดขั้นต่ำปกติ",
    "Auto Arrange Window": "จัดหน้าต่างอัตโนมัติ",
    "Automatically position each new Roblox window into the next grid cell": "วางหน้าต่าง Roblox ใหม่ในช่องถัดไปอัตโนมัติ",
    "Auto Resize": "ปรับขนาดอัตโนมัติ",
    "Resize each Roblox window to fit one grid cell": "ปรับขนาดหน้าต่าง Roblox ให้พอดีหนึ่งช่อง",
    "Auto Minimize": "ย่อหน้าต่างอัตโนมัติ",
    "Automatically minimize each Roblox window after N seconds": "ย่อหน้าต่าง Roblox ทุกตัวหลัง N วินาที",
    "Control how accounts launch and rotate": "กำหนดวิธีเริ่มและสลับบัญชี",
    "Max Concurrent Accounts": "จำนวนบัญชีสูงสุดที่ทำงานพร้อมกัน",
    "Maximum number of accounts running at the same time": "จำนวนบัญชีสูงสุดที่ทำงานพร้อมกัน",
    "Delay (Seconds)": "หน่วงเวลา (วินาที)",
    "Seconds to wait between launching accounts": "วินาทีที่รอระหว่างเริ่มบัญชีแต่ละตัว",
    "Automation": "ระบบอัตโนมัติ",
    "Rejoin, reload and disconnect detection": "เข้าร่วมใหม่ โหลดใหม่ และตรวจการหลุด",
    "Auto Close": "ปิดอัตโนมัติ",
    "Auto Reload Roblox (Minute)": "โหลด Roblox ใหม่อัตโนมัติ (นาที)",
    "Popup Detector": "ตัวตรวจหน้าต่าง popup",
    "Detect Roblox disconnect popup": "ตรวจหน้าต่างแจ้งหลุดของ Roblox",
    "Check Every": "ตรวจทุก",
    "Windows Per Scan": "จำนวนหน้าต่างต่อการตรวจ",
    "Currently installed:": "ที่ติดตั้งอยู่:",
    "Roblox Install": "ติดตั้ง Roblox",
    "Wipe or reinstall Roblox": "ล้างหรือติดตั้ง Roblox ใหม่",
    "Uninstall": "ถอนการติดตั้ง",
    "Remove all Roblox data": "ลบข้อมูล Roblox ทั้งหมด",
    "Download latest": "ดาวน์โหลดเวอร์ชันล่าสุด",
    "Install latest LIVE player": "ติดตั้ง Roblox เวอร์ชัน LIVE ล่าสุด",
    "Download": "ดาวน์โหลด",
    "Windows startup and auto farming": "เริ่มกับ Windows และฟาร์มอัตโนมัติ",
    "Start on Boot": "เริ่มตอนเปิดเครื่อง",
    "Launch Cronus automatically when Windows starts": "เปิด Cronus อัตโนมัติเมื่อ Windows เริ่ม",
    "Start Farming on Boot": "เริ่มฟาร์มตอนเปิดเครื่อง",
    "Start farming automatically 30s after Cronus starts": "เริ่มฟาร์มอัตโนมัติ 30 วินาทีหลัง Cronus เปิด",
    "Auto Update on Boot": "อัปเดตอัตโนมัติตอนเปิดเครื่อง",
    "Install Cronus updates automatically on boot before farming": "ติดตั้งอัปเดต Cronus อัตโนมัติก่อนฟาร์ม",
    "Dashboard Privacy": "ความเป็นส่วนตัวบนแดชบอร์ด",
    "Blur + randomize Roblox names on the Dashboard for streaming / recording": "เบลอและสุ่มชื่อ Roblox บนแดชบอร์ดตอนสตรีมหรืออัดวิดีโอ",
    "Blur Roblox Names": "เบลอชื่อ Roblox",
    "Blur account names in the Dashboard table so they cannot be read on screen": "เบลอชื่อบัญชีในตารางแดชบอร์ดไม่อ่านบนหน้าจอ",
    "Randomize Display Names": "สุ่มชื่อที่แสดง",
    "Replace Dashboard names with random fake names (never the real name) so viewers cannot guess them": "แทนชื่อบนแดชบอร์ดด้วยชื่อปลอมแบบสุ่ม ไม่ใช้ชื่อจริง ผู้ดูเลยเดาไม่ได้",
    "Discord Rich Presence": "Discord Rich Presence",
    "Show farming status on your Discord profile": "แสดงสถานะการฟาร์มบนโปรไฟล์ Discord",
    "Enable Rich Presence": "เปิด Rich Presence",
    "Show your Cronus status in Discord with one click. Open the Discord desktop app first.": "แสดงสถานะ Cronus บน Discord ด้วยคลิกเดียว ต้องเปิดแอป Discord ก่อน",
    "Show Accounts": "แสดงจำนวนบัญชี",
    "Include In-Game X/Y count in presence": "รวมจำนวนบัญชีในเกม X/Y ในสถานะ",
    "Show Game": "แสดงเกม",
    "Include current Place ID in presence": "รวม Place ID ปัจจุบันในสถานะ",
    "Connection": "การเชื่อมต่อ",
    "Disabled": "ปิดอยู่",
    "Test": "ทดสอบ",
    "Copy this loader into your Roblox executor": "คัดลอกตัวโหลดนี้ไปใส่ executor ของ Roblox",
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

  function t(key) {
    if (Object.prototype.hasOwnProperty.call(current.strings, key)) {
      return current.strings[key];
    }
    if (Object.prototype.hasOwnProperty.call(REGISTRY[DEFAULT_CODE].strings, key)) {
      return REGISTRY[DEFAULT_CODE].strings[key];
    }
    return key;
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
    t: t
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
