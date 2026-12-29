<p align="center">
  <a href="https://github.com/xspww/Khabarovsk">
    <img src="assets/cronus_icon.png" width="120" alt="Cronus Launcher logo" />
  </a>
</p>

<h1 align="center">Cronus Launcher</h1>

<p align="center">The open source multi-account launcher for Roblox on Windows. You can queue accounts, launch many clients at once, auto rejoin after a disconnect, AFK farm, and cap FPS / RAM / CPU from one dashboard.</p>

<p align="center">
  <a href="https://github.com/xspww/Khabarovsk/releases"><img alt="release" src="https://img.shields.io/github/v/release/xspww/Khabarovsk?style=flat-square&label=release" /></a>
  <a href="https://github.com/xspww/Khabarovsk/actions/workflows/ci.yml"><img alt="build" src="https://img.shields.io/github/actions/workflow/status/xspww/Khabarovsk/ci.yml?style=flat-square&branch=main&label=build" /></a>
  <a href="LICENSE"><img alt="license" src="https://img.shields.io/badge/license-GPLv3-blue?style=flat-square" /></a>
  <img alt="platform" src="https://img.shields.io/badge/platform-Windows-blue?style=flat-square" />
  <img alt="python" src="https://img.shields.io/badge/python-3.11+-blue?style=flat-square" />
</p>

<p align="center">
  <a href="README.md">English</a> |
  <a href="README.th.md">ไทย</a>
</p>

<p align="center">
  <a href="https://xspww.github.io/Khabarovsk/en/">Website</a> |
  <a href="https://github.com/xspww/Khabarovsk/releases/latest">Download</a> |
  <a href="https://discord.gg/zUpFZxy4Jc">Discord</a>
</p>

<p align="center">
  <img width="1124" height="843" alt="Cronus Launcher dashboard with online accounts" src="docs/assets/dashboard.png" />
</p>

---

### Installation

```powershell
# Recommended: standalone .exe, no Python required
# 1. Open https://github.com/xspww/Khabarovsk/releases
# 2. Download CronusLauncher-<version>.exe and run it

# Make sure that the download matches the published file
(Get-FileHash CronusLauncher-<version>.exe -Algorithm SHA256).Hash
```

> [!TIP]
> Compare the hash output with the SHA256 value published on the release page. Download only from the Releases page above.

#### Portable build

Release artifacts have two forms. The versioned file is the download artifact that the updater fetches by exact name. The portable zip holds the stable file and the script.

| File | Description |
| ---- | ----------- |
| `CronusLauncher-<version>.exe` | Versioned download artifact (the updater downloads this exact name) |
| `CronusLauncher-<version>-portable.zip` | `CronusLauncher.exe` (stable name, keeps shortcuts working across in-place updates) + `Api.lua` (executor loader that fetches `lua/run_in_executor.lua` from raw GitHub `main`) |

#### Updates and signatures

The project signs each release artifact with the release key. Before it installs an update, the app checks the signature and SHA256 digest. You need no certificate setup.

- In-app updater works with compiled release builds on Windows only and requires internet. It does not apply to source checkouts.
- The `.exe` has no commercial Windows publisher certificate. SmartScreen can warn on first run.
- If the `.exe` lives in a protected location such as `Program Files`, the updater requests administrator approval. Without admin access, move it to a user-writable folder.

### Quick start (from source)

```powershell
# Clone
git clone https://github.com/xspww/Khabarovsk.git
cd Khabarovsk

# Install
python -m pip install -r requirements.txt

# Run (either one)
.\Run.cmd
python main.py
```

The launcher starts the local service on `127.0.0.1` and opens the desktop dashboard.

### Requirements

You need the items in this table. The release file runs on Windows. The source version needs Python 3.11 or newer.

| Component | Requirement |
| --------- | ----------- |
| OS | Windows 10 or Windows 11, 64-bit |
| Runtime (release build) | None: `.exe` from Releases is standalone |
| Runtime (from source) | Python 3.11+ (`pip install -r requirements.txt`) |
| Game client | Roblox Player installed on the host |
| WebView2 | Evergreen Runtime (auto-prompted/downloaded if missing) |

### Build from source

```powershell
python -m pip install -r requirements.txt pyinstaller
python -c "from PIL import Image; Image.open('assets/cronus_icon.png').save('assets/cronus_icon.ico')"
pyinstaller cronus_launcher.spec
```

The output file is `dist/CronusLauncher.exe`.

GitHub Actions builds releases the same way when you push a `v*` tag. The tag must match `APP_VERSION` in `version.py`.

### Contributing

If you want to contribute, open an issue or pull request. Target the `main` branch. Keep account cookies, local data, and signed artifacts out of commits.

### License

Cronus Launcher: Copyright (C) 2026 xspww

This program is free software. You can redistribute it, modify it, or do both. The GNU General Public License by the Free Software Foundation governs under version 3 or a later version that you choose.

You can give this program to other people in the hope that it will be useful. This program comes with no warranty. This program comes with no warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. Read the GNU General Public License for more details.

You received a copy of the GNU General Public License with this program. If you did not receive it, read it at <https://www.gnu.org/licenses/>.

License: `GPL-3.0-or-later`. Read the full text in [LICENSE](LICENSE). Read the notices for third-party components in [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt).

Corresponding Source for release binaries is the tagged source on the [Releases page](https://github.com/xspww/Khabarovsk/releases) (tag matching `APP_VERSION` in `version.py`).

---

Join our community [Website](https://xspww.github.io/Khabarovsk/en/) | [Releases](https://github.com/xspww/Khabarovsk/releases) | [Issues](https://github.com/xspww/Khabarovsk/issues) | [Actions](https://github.com/xspww/Khabarovsk/actions) | [Discord](https://discord.gg/zUpFZxy4Jc)
