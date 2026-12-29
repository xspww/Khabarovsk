<p align="center">
  <a href="https://github.com/xspww/Khabarovsk">
    <img src="assets/cronus_icon.png" width="120" alt="โลโก้ Cronus Launcher" />
  </a>
</p>

<h1 align="center">Cronus Launcher</h1>

<p align="center">ลอนเชอร์ Roblox หลายบัญชีแบบโอเพนซอร์สสำหรับ Windows จัดคิวเปิดหลายบัญชีพร้อมกัน รีจอยอัตโนมัติเมื่อหลุด ปล่อย AFK farm และคุม FPS / RAM / CPU จากแดชบอร์ดเดียว</p>

<p align="center">
  <a href="https://github.com/xspww/Khabarovsk/releases"><img alt="release" src="https://img.shields.io/github/v/release/xspww/Khabarovsk?style=flat-square&label=release" /></a>
  <a href="https://github.com/xspww/Khabarovsk/actions/workflows/ci.yml"><img alt="build" src="https://img.shields.io/github/actions/workflow/status/xspww/Khabarovsk/ci.yml?style=flat-square&branch=main&label=build" /></a>
  <a href="LICENSE"><img alt="license" src="https://img.shields.io/badge/license-GPLv3-blue?style=flat-square" /></a>
  <img alt="platform" src="https://img.shields.io/badge/platform-Windows-blue?style=flat-square" />
  <img alt="python" src="https://img.shields.io/badge/python-3.11+-blue?style=flat-square" />
</p>

<p align="center">
  <a href="README.md">English</a> |
  ไทย
</p>

<p align="center">
  <a href="https://github.com/xspww/Khabarovsk/releases/latest">ดาวน์โหลด</a> |
  <a href="https://discord.com/invite/DxgUGKHxgB">Discord</a>
</p>

<p align="center">
  <img width="1124" height="843" alt="แดชบอร์ด Cronus Launcher พร้อมบัญชีออนไลน์" src="assets/dashboard.png" />
</p>

---

### การติดตั้ง

```powershell
# แบบแนะนำ: ไฟล์ .exe พร้อมใช้ ไม่ต้องลง Python
# 1. เปิด https://github.com/xspww/Khabarovsk/releases
# 2. โหลด CronusLauncher-<version>.exe แล้วเปิดได้เลย

# ตรวจไฟล์ที่โหลดมา
(Get-FileHash CronusLauncher-<version>.exe -Algorithm SHA256).Hash
```

> [!TIP]
> เทียบค่าที่ได้กับค่า SHA256 บนหน้า release โหลดจากหน้า Releases ด้านบนเท่านั้น

#### รุ่นพกพา

ไฟล์ release มีสองแบบ ไฟล์ตามเวอร์ชันคือไฟล์ที่ตัวอัปเดตดาวน์โหลดโดยใช้ชื่อนี้ตรงตัว ส่วน zip แบบพกพาเก็บไฟล์ชื่อคงที่กับสคริปต์ไว้

| ไฟล์ | คำอธิบาย |
| ---- | ----------- |
| `CronusLauncher-<version>.exe` | ไฟล์ดาวน์โหลดตามเวอร์ชัน (ตัวอัปเดตโหลดชื่อนี้ตรงตัว) |
| `CronusLauncher-<version>-portable.zip` | `CronusLauncher.exe` (ชื่อคงเดิม ชอร์ตคัตไม่หลุดตอนอัปเดตแบบแทนที่ไฟล์) + `Api.lua` (ตัวโหลดที่ดึง `lua/run_in_executor.lua` จาก raw GitHub `main`) |

#### อัปเดตและลายเซ็น

ไฟล์ทุกชิ้นใน release เซ็นด้วยคีย์ของโปรเจกต์ พอมีอัปเดตแอปจะตรวจลายเซ็นกับค่า SHA256 ก่อนติดตั้งให้ ไม่ต้องตั้งค่า certificate เอง

- ตัวอัปเดตในแอปใช้ได้กับไฟล์ release บน Windows ที่ต่อเน็ตอยู่เท่านั้น รันจากซอร์สจะอัปเดตแบบนี้ไม่ได้
- ไฟล์ `.exe` ไม่ได้เซ็นด้วยใบรับรอง publisher เชิงพาณิชย์ พอเปิดครั้งแรก SmartScreen ก็เลยอาจเตือน
- ถ้าเก็บ `.exe` ไว้ในโฟลเดอร์ที่ต้องใช้สิทธิ์แอดมินอย่าง `Program Files` ตัวอัปเดตจะขอสิทธิ์ก่อนเขียนไฟล์ ถ้าไม่มีสิทธิ์ย้ายไฟล์ไปไว้ในโฟลเดอร์ที่เขียนได้แทน

### เริ่มใช้จากซอร์ส

```powershell
# โคลน
git clone https://github.com/xspww/Khabarovsk.git
cd Khabarovsk

# ลงของที่ต้องใช้
python -m pip install -r requirements.txt

# รัน (แบบใดแบบหนึ่ง)
.\Run.cmd
python main.py
```

พอรันแล้ว local service จะขึ้นที่ `127.0.0.1` แล้วเปิดแดชบอร์ดให้เอง

### สิ่งที่ต้องมี

| องค์ประกอบ | ความต้องการ |
| --------- | ----------- |
| ระบบปฏิบัติการ | Windows 10 หรือ Windows 11 รุ่น 64-bit |
| รันไทม์ (ตัว release) | ไม่ต้องลงเพิ่ม ไฟล์ `.exe` จากหน้า Releases พร้อมใช้ |
| รันไทม์ (รันจากซอร์ส) | Python 3.11 ขึ้นไป (`pip install -r requirements.txt`) |
| ตัวเกม | ลง Roblox Player ไว้บนเครื่องแล้ว |
| WebView2 | Evergreen Runtime (ถ้ายังไม่มี แอปจะถามก่อนแล้วโหลดให้เอง) |

### สร้างจากซอร์ส

```powershell
python -m pip install -r requirements.txt pyinstaller
python -c "from PIL import Image; Image.open('assets/cronus_icon.png').save('assets/cronus_icon.ico')"
pyinstaller cronus_launcher.spec
```

ไฟล์ออกที่ `dist/CronusLauncher.exe`

ฝั่ง Releases ก็บิลด์แบบเดียวกันผ่าน GitHub Actions ทุกครั้งที่ดันแท็ก `v*` ชื่อแท็กต้องตรงกับ `APP_VERSION` ใน `version.py`

### ร่วมพัฒนา

ถ้าอยากช่วยทำ เปิด issue หรือ pull request มาที่ `main` ได้ อย่าใส่ cookie บัญชี ข้อมูลในเครื่อง กับไฟล์เซ็น release ลงคอมมิต

### สัญญาอนุญาต

Cronus Launcher (Copyright (C) 2026 xspww)

โปรแกรมนี้เป็นซอฟต์แวร์เสรี คุณสามารถแจกจ่ายได้ แก้ไขได้ หรือทำทั้งสองอย่างภายใต้เงื่อนไขของ GNU General Public License ตามที่ Free Software Foundation เผยแพร่ ไม่ว่าจะเป็นฉบับที่ 3 หรือ (ตามที่คุณเลือก) ฉบับใดก็ตามที่ใหม่กว่า

โปรแกรมนี้แจกจ่ายโดยหวังว่าจะมีประโยชน์ แต่ไม่มีการรับประกันใดๆ ทั้งโดยชัดแจ้งหรือโดยนัย รวมถึงการรับประกันโดยนัยว่าสามารถขายต่อได้หรือเหมาะกับวัตถุประสงค์เฉพาะ ดูรายละเอียดได้ใน GNU General Public License

คุณได้รับสำเนาของ GNU General Public License มาพร้อมกับโปรแกรมนี้ ถ้าไม่ได้รับ ดูที่ <https://www.gnu.org/licenses/>

สัญญาอนุญาต: `GPL-3.0-or-later` ข้อความเต็มอยู่ใน [LICENSE](LICENSE) ส่วนคอมโพเนนต์ของบุคคลที่สามและ notice อยู่ใน [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt) คำแปลในหัวข้อนี้มีไว้เพื่อความเข้าใจเท่านั้น ข้อความที่มีผลทางกฎหมายคือต้นฉบับภาษาอังกฤษ

ซอร์สของไฟล์ release คือแท็กบนหน้า [Releases](https://github.com/xspww/Khabarovsk/releases) ที่ตรงกับ `APP_VERSION` ใน `version.py`

---

ชวนคุย [Releases](https://github.com/xspww/Khabarovsk/releases) | [Issues](https://github.com/xspww/Khabarovsk/issues) | [Actions](https://github.com/xspww/Khabarovsk/actions) | [Discord](https://discord.com/invite/DxgUGKHxgB)
