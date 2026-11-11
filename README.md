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
  <a href="https://xspww.github.io/Khabarovsk/en/">Website</a> ·
  <a href="https://github.com/xspww/Khabarovsk/releases/latest">Download</a> ·
  <a href="https://discord.gg/zUpFZxy4Jc">Discord</a>
</p>

<p align="center">
  <img width="1124" height="843" alt="image" src="https://github.com/user-attachments/assets/9372db2c-b3ed-4be6-87c2-6772373664cb" />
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
| `CronusLauncher-<version>-portable.zip` | `CronusLauncher.exe` (stable name, keeps shortcuts working across in-place updates) + `Api.lua` (executor loader script) |

#### Updates and signatures

The project signs each release artifact with the release key. Before it installs an update, the app makes sure that the signature and SHA256 digest match. You need no certificate setup.

- In-app updater works with compiled release builds on Windows only and requires internet. It does not apply to source checkouts.
- The `.exe` has no commercial Windows publisher certificate. SmartScreen can warn on first run.
- If the `.exe` lives in a protected location such as `Program Files`, the updater requests administrator approval. Without admin access, move it to a user-writable folder.

### Quick Start (from source)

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

> [!TIP]
> Your host needs Windows 10 or 11 64-bit. Your host needs Python 3.11 or newer and Roblox Player. Release `.exe` builds need no Python.

### Dashboard

The home screen holds the live resource graphs, the account search box, and a filterable account table.

![Cronus Launcher dashboard: CPU, RAM and VIRTUAL cards, the account table with one online account, and the status board](docs/assets/dashboard.png)

- CPU / RAM / VIRTUAL: live usage with thread count, `used / total GB`, and page-file usage
- Search accounts... + Set game: filter by username and assign the target Place ID to selected accounts
- All / Online / Queued + Reset columns: quick filters plus one-click column reset
- Account table: `# / STATUS / USERNAME / GAME / DESCRIPTION`, empty state reads `No accounts match the current filter`
- Status pills (bottom-left): `Online / Queued / Finished / Captcha / Banned / Suspended / Locked / Recovery / Invalid` + `Running: 0s` timer
- Top actions: `START`, `Close Roblox`, `Add Accounts`, `Reload Cookies`

### Launcher

You can queue and launch multiple accounts from one place. The launcher rejoins accounts automatically after a disconnect.

- Add Accounts: popup-browser sign-in with `Single` or `Multi` mode. `Multi` takes one `user:pass` per line for up to 50 entries. You complete 2FA, captcha, and passkey in the popup. The launcher captures the cookie automatically. The launcher uses installed Chrome or Edge. Source runs download Chromium once when neither is found. Compiled `.exe` builds require Chrome or Edge.
- Queue / Game: stage accounts, set the target game or server, then press `START` to run them together
- Automatic rejoin: the launcher detects disconnects and kicks and rejoins the configured server without manual clicks
- Close Roblox / Reload Cookies: kill all clients at once or refresh stored sessions

### Performance

Keep CPU, memory, graphics, and window load under control when running several clients on one machine.

- Graphic: FPS limit, low-graphics mode
- RAM: memory management for multi-instance sessions
- Windows: automatic window layout for many clients
- CPU: limiter + process priority applied to Roblox clients

### Tools

Helpers for scripts, executors, and client versions.

- Lua Manager: in-game loader script for faster rejoin telemetry. Run in your executor:
  ```text
  lua/run_in_executor.lua
  ```
  Portable zips ship the same file as `Api.lua` next to the `.exe`.
- Exploits Manager: this manager tracks compatibility of the executor with the official Roblox version. It offers an optional auto-relaunch flow. The flow closes Roblox and the executor. It reopens them. It makes sure that the loader runs. It rejoins the game.
- Cronus Manager: this manager makes sure that the client version matches the official version. It installs or updates the player. It auto-updates when enabled. It cleans up old versions.

### Data Directory

Runtime configuration and account state stay local-first:

```text
%LOCALAPPDATA%\Cronus Launcher\data
```

1. The launcher encrypts account cookies on the host with Windows DPAPI
2. The launcher never sends cookies to external servers and never commits cookies to the repo
3. Updates leave the data directory untouched. The launcher only opens the Releases page or replaces the `.exe`

Override the location with the `CRONUS_USER_ROOT` environment variable. Without `%LOCALAPPDATA%`, the launcher falls back to `~/.cronus_launcher`.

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

### Documentation

This root folder stays clean. The entry file is `main.py`. The public facade is `core.py`. The version source is `version.py`.

| Layer | Folder | README |
| ----- | ------ | ------ |
| Foundation | `infra/` (paths, logging, console, TLS) | [infra/README.md](infra/README.md) |
| Configuration | `config/` (validation + JSON store) | [config/README.md](config/README.md) |
| Models | `domain/` (pure account/state models) | [domain/README.md](domain/README.md) |
| Integrations | `services/` (Roblox, executor, OS, updater) | [services/README.md](services/README.md) |
| Orchestration | `runtime/` (farm, launch, recovery) | [runtime/README.md](runtime/README.md) |
| HTTP | `api_routes/` (localhost FastAPI) | [api_routes/README.md](api_routes/README.md) |
| Shell | `desktop/` (WebView2, tray, single-instance) | [desktop/README.md](desktop/README.md) |
| Frontend | `ui/` (dashboard ESM, no build) | [ui/README.md](ui/README.md) |
| Tests | `tests/` (no Windows/network/browser) | [tests/README.md](tests/README.md) |
| In-game | `lua/` (executor loader) | [lua/README.md](lua/README.md) |
| Binary | `assets/` (icon, fonts) | [assets/README.md](assets/README.md) |
| Website | `docs/` (landing page served by GitHub Pages) | [xspww.github.io/Khabarovsk/en](https://xspww.github.io/Khabarovsk/en/) |

### Contributing

If you want to contribute, open an issue or pull request. Target the `main` branch. Keep account cookies, local data, and signed artifacts out of commits.

### License

Cronus Launcher: Copyright (C) 2026 xspww

This program is free software. You can redistribute it, modify it, or do both. The GNU General Public License by the Free Software Foundation governs under version 3 or a later version that you choose.

You can give this program to other people in the hope that it will be useful. This program comes with no warranty. This program comes with no warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. Read the GNU General Public License for more details.

You received a copy of the GNU General Public License with this program. If you did not receive it, read it at <https://www.gnu.org/licenses/>.

License: `GPL-3.0-or-later`. Read the full text in [LICENSE](LICENSE). Read the notices for third-party components in [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt).

Corresponding Source for release binaries is the tagged source on the [Releases page](https://github.com/xspww/Khabarovsk/releases) (tag matching `APP_VERSION` in `version.py`).

### Summary

Cronus Launcher is a launcher for multiple Roblox accounts. It runs first on the local host. One dashboard drives queueing, launching, auto-rejoin, and performance controls. The launcher encrypts cookies on the host. The app makes sure that the update signature and SHA256 digest match before install.

---

Join our community [Website](https://xspww.github.io/Khabarovsk/en/) | [Releases](https://github.com/xspww/Khabarovsk/releases) | [Issues](https://github.com/xspww/Khabarovsk/issues) | [Actions](https://github.com/xspww/Khabarovsk/actions) | [Discord](https://discord.gg/zUpFZxy4Jc)
