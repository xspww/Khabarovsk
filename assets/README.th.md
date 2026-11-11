# assets/: asset ไบนารีที่ bundle (ไม่มีโค้ด)

| เส้นทาง | ทำอะไร | เชื่อมกับ |
| ---- | --------- | ----------- |
| `cronus_icon.png` | ไอคอนแอป/tray, ภาพ Discord Rich Presence, ต้นฉบับ `.ico` ของ exe | `desktop/console_icon.py`, `services/discord_presence.py`, `cronus_launcher.spec` (`icon=`), `release.yml` (PIL → `.ico`) |
| `fonts/Kanit-*.ttf`, `fonts/Inter-*.ttf` | ฟอนต์ UI ที่ bundle | `ui/styles/*`, `ui/fonts/*.woff2` |
| `fonts/OFL.txt` | ไลเซนส์ฟอนต์ (SIL OFL) | ติดไปดิบๆ |

หมายเหตุบิลด์: `cronus_launcher.spec` bundle `assets/` เป็น `sys._MEIPASS/assets` อ้างผ่าน `infra/app_paths.resource_path()` ห้ามโหลดด้วย relative path ดิบๆ ไม่งั้น exe จะหาไม่เจอ

หน้าเว็บเก็บสำเนาฟอนต์ไว้เองที่ `docs/assets/fonts/*.woff2` พร้อมไฟล์ไลเซนส์ `OFL-*.txt` คู่กัน (มี Chakra Petch เพิ่มสำหรับฟอนต์หัวเรื่อง) เพราะ GitHub Pages เสิร์ฟเฉพาะโฟลเดอร์ `docs/`

### สรุป

มีแค่ asset ไบนารี (ไอคอน ฟอนต์ ไลเซนส์ฟอนต์) `cronus_launcher.spec` อัดเข้า `sys._MEIPASS` แล้วอ้างผ่าน `infra/app_paths.resource_path()`
