"""One-click in-app updater for the compiled Windows exe.

Notify-only checking lives in app_version_check; this module performs the
update opencode-installer-style: download the versioned exe asset from the
GitHub Release, verify it against the published checksums.txt, then hand
over to a console swap-and-relaunch script and exit so the new exe boots.

Safety rules (deliberate, do not soften without a product decision):
- Source runs (``python main.py``) are refused: there is no exe to swap.
- A running farm refuses unless the caller confirms the stop. The updater
  never auto-starts a farm: after the swap the user starts it themselves.
- Only HTTPS GitHub Release assets; the exe must pass SHA256 and a
  project-key signature check before it can replace the installed build.
- The app only exits after the swap script proves it started (first log
  marker). A stillborn script fails loudly instead of killing the app.
- The previous executable stays in place until the new build answers a
  process- and version-bound readiness check.
- The new exe is launched with retries and a long settle wait, because a
  PyInstaller onefile cold extract plus Defender scan can take a minute.
  The script only gives up after every attempt clearly fails.
- The new exe is launched with its own visible console, so the post-update
  session keeps a live terminal. Its fatal boot errors are persisted by the
  app itself to cronus_rt1.log (plus a message box), so a stillborn build
  still leaves a traceback instead of a bare "API never answered".
- When every attempt fails, the previous build is restored AND relaunched so
  the user is never left with no app and a console that just disappears.
"""

from __future__ import annotations

import ctypes
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from collections.abc import Callable
from typing import Any, NamedTuple
from urllib.parse import urlparse

from infra import app_paths, net_tls
from services.app.app_version_check import HTTP_TIMEOUT_SECONDS, UPDATE_USER_AGENT, check_app_update
from services.app.release_signing import verify_signature_manifest

CHECKSUMS_ASSET = "checksums.txt"
EXE_ASSET_PREFIX = "CronusLauncher-"
EXE_ASSET_SUFFIX = ".exe"
STAGE_DIRNAME = "app_update"
UPDATER_LOG_NAME = "updater.log"
SWAP_TIMEOUT_SECONDS = 300.0
_PROGRESS_CHUNK = 256 * 1024
MAX_EXE_SIZE_BYTES = 1024 * 1024 * 1024
MAX_CHECKSUMS_SIZE_BYTES = 1024 * 1024
MAX_SIGNATURE_SIZE_BYTES = 16 * 1024
_GITHUB_RELEASE_HOST = "github.com"

_PYI_ENV_PREFIXES = ("_PYI_", "PYINSTALLER_", "_MEIPASS")


def _clean_env_for_updater() -> dict[str, str]:
    """Environment for the updater child, minus PyInstaller runtime state.

    This app is itself a PyInstaller onefile child, so os.environ carries
    _PYI_APPLICATION_HOME_DIR / _PYI_ARCHIVE_FILE / _PYI_PARENT_PROCESS_LEVEL
    pointing at THIS build's extraction dir. The updater launches a DIFFERENT
    build; if those variables leak through, the new bootloader believes it is
    already extracted and loads the DLL from the old (now deleted) _MEI dir
    instead of extracting its own. Reproduced directly: with exactly those
    three variables set, the child dies with "Failed to load Python DLL".
    """
    clean: dict[str, str] = {}
    for key, value in os.environ.items():
        upper = key.upper()
        if upper.startswith(_PYI_ENV_PREFIXES):
            continue
        clean[key] = value
    return clean


def _validate_release_asset_url(url: str) -> str:
    """Accept only HTTPS release assets owned by this project."""
    parsed = urlparse(str(url or "").strip())
    if parsed.scheme.lower() != "https" or parsed.hostname != _GITHUB_RELEASE_HOST:
        raise RuntimeError("release asset URL is not a trusted HTTPS GitHub URL")
    if parsed.username or parsed.password or parsed.port:
        raise RuntimeError("release asset URL contains an unexpected authority")
    if not parsed.path.startswith("/xspww/Khabarovsk/releases/download/"):
        raise RuntimeError("release asset URL is outside the project releases")
    return url


class _HttpsOnlyRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlparse(str(newurl or "")).scheme.lower() != "https":
            raise RuntimeError("release asset redirected to a non-HTTPS URL")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _release_assets(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    assets = snapshot.get("assets")
    if not isinstance(assets, list):
        return []
    return [dict(item) for item in assets if isinstance(item, dict)]


def pick_exe_asset(snapshot: dict[str, Any], version: str) -> str:
    """Return the download URL of the versioned exe asset, or ''."""
    wanted = f"{EXE_ASSET_PREFIX}{version}{EXE_ASSET_SUFFIX}".lower()
    for item in _release_assets(snapshot):
        name = str(item.get("name") or "")
        url = str(item.get("browser_download_url") or item.get("url") or "")
        if name.lower() == wanted and url:
            return url
    return ""


def pick_checksums_asset(snapshot: dict[str, Any]) -> str:
    for item in _release_assets(snapshot):
        name = str(item.get("name") or "")
        url = str(item.get("browser_download_url") or item.get("url") or "")
        if name.lower() == CHECKSUMS_ASSET and url:
            return url
    return ""


def pick_signature_asset(snapshot: dict[str, Any], version: str) -> str:
    wanted = f"{EXE_ASSET_PREFIX}{version}{EXE_ASSET_SUFFIX}.sig".lower()
    for item in _release_assets(snapshot):
        if str(item.get("name") or "").lower() == wanted:
            url = str(item.get("browser_download_url") or item.get("url") or "")
            return url or ""
    return ""


def asset_size(snapshot: dict[str, Any], filename: str) -> int:
    wanted = str(filename or "").lower()
    for item in _release_assets(snapshot):
        if str(item.get("name") or "").lower() == wanted:
            try:
                return max(0, int(item.get("size") or 0))
            except (TypeError, ValueError):
                return 0
    return 0


def parse_checksums(text: str, filename: str) -> str:
    """Parse GNU sha256sum output; return the hex digest for filename."""
    wanted = str(filename or "").strip().lower()
    for raw_line in str(text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        digest, name = parts[0], parts[-1].lstrip("*").strip()
        if name.lower() == wanted and len(digest) == 64:
            return digest.lower()
    return ""


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


DOWNLOAD_RETRIES = 3


def _resume_offset(tmp: str) -> int:
    try:
        if os.path.exists(tmp):
            return max(0, int(os.path.getsize(tmp)))
    except Exception:
        return 0
    return 0


def _response_meta(response: Any) -> tuple[int, int]:
    try:
        status = int(getattr(response, "status", 200) or 200)
    except Exception:
        status = 200
    try:
        total = int(response.headers.get("Content-Length") or 0)
    except Exception:
        total = 0
    return status, total


def _download_mode(status: int, resume_from: int) -> tuple[str, int]:
    mode = "ab" if (status == 206 and resume_from > 0) else "wb"
    received = resume_from if mode == "ab" else 0
    return mode, received


def _adjusted_total(
    total: int,
    mode: str,
    resume_from: int,
    expected_size: int,
) -> int:
    if mode == "ab":
        total = total + resume_from if total > 0 else 0
    if expected_size > 0:
        total = expected_size
    return total


def _stream_download(
    response: Any,
    handle: Any,
    received: int,
    total: int,
    max_size: int,
    progress: Callable[[int, int], None] | None,
) -> int:
    while True:
        chunk = response.read(_PROGRESS_CHUNK)
        if not chunk:
            break
        handle.write(chunk)
        received += len(chunk)
        if max_size > 0 and received > max_size:
            raise RuntimeError(f"download exceeds size limit ({max_size} bytes)")
        if progress:
            try:
                progress(received, total)
            except Exception:
                "intentional: ignore exception"
    return received


def _validate_download_size(
    received: int,
    total: int,
    expected_size: int,
) -> None:
    if total > 0 and received != total:
        raise RuntimeError(f"truncated download ({received}/{total} bytes)")
    if expected_size > 0 and received != expected_size:
        raise RuntimeError(
            f"unexpected asset size ({received}/{expected_size} bytes)"
        )


def _download_once(
    url: str,
    dest: str,
    progress: Callable[[int, int], None] | None = None,
    *,
    expected_size: int = 0,
    max_size: int = 0,
) -> None:
    tmp = dest + ".part"
    resume_from = _resume_offset(tmp)
    headers = {"User-Agent": UPDATE_USER_AGENT}
    if resume_from > 0:
        headers["Range"] = f"bytes={resume_from}-"
    request = urllib.request.Request(
        _validate_release_asset_url(url),
        headers=headers,
    )
    # The shared TLS context matters here: without it the download trusted
    # ssl.create_default_context(), which on a frozen build can carry no CA
    # at all, and the update died with CERTIFICATE_VERIFY_FAILED on user
    # machines even though the version check (certifi) had just succeeded.
    opener = urllib.request.build_opener(
        _HttpsOnlyRedirectHandler(),
        net_tls.https_handler(),
    )
    with opener.open(
        request,
        timeout=max(120.0, float(HTTP_TIMEOUT_SECONDS or 20.0)),
    ) as response:
        status, total = _response_meta(response)
        mode, received = _download_mode(status, resume_from)
        total = _adjusted_total(total, mode, resume_from, expected_size)
        with open(tmp, mode) as handle:
            received = _stream_download(
                response,
                handle,
                received,
                total,
                max_size,
                progress,
            )
        _validate_download_size(received, total, expected_size)
    os.replace(tmp, dest)


def _download(
    url: str,
    dest: str,
    progress: Callable[[int, int], None] | None = None,
    *,
    expected_size: int = 0,
    max_size: int = 0,
) -> None:
    """Download with retries: a 200MB+ exe over a flaky link often drops once."""
    last_exc: BaseException | None = None
    try:
        part = dest + ".part"
        if os.path.exists(part):
            os.remove(part)
    except Exception:
        "intentional: ignore exception"
    for attempt in range(1, DOWNLOAD_RETRIES + 1):
        try:
            _download_once(url, dest, progress, expected_size=expected_size, max_size=max_size)
            return
        except Exception as exc:
            last_exc = exc
            if net_tls.looks_like_certificate_error(exc):
                # Retrying a TLS trust failure three times only wastes the
                # user's time, and the bare OpenSSL text ("unable to get local
                # issuer certificate") does not say which trust store was used.
                # Fail immediately with what was actually loaded.
                raise RuntimeError(
                    "TLS certificate verification failed for the release download"
                    f" (trusted: {', '.join(net_tls.trust_sources()) or 'nothing'})"
                    " - this machine's HTTPS may be inspected by a proxy whose CA is"
                    " not trusted. Retry after installing that CA, or set SSL_CERT_FILE"
                    " to a CA bundle the machine trusts."
                ) from exc
            if progress:
                try:
                    progress(0, 0)
                except Exception:
                    "intentional: ignore exception"
            time.sleep(2.0 * attempt)
    raise RuntimeError(f"download failed after {DOWNLOAD_RETRIES} tries: {last_exc}")


_UPDATER_PS1 = r"""# Cronus one-click updater (generated, user-initiated only).
# Waits for the old app PID to exit, atomically installs the verified exe,
# relaunches it and checks its PID/version readiness before cleanup. It
# downloads nothing; its only network probe is the local readiness endpoint.
param([int]$ParentPid, [string]$CurrentExe, [string]$StagedExe, [string]$LogFile, [string]$Version, [string]$AppArgs, [string]$ExpectedHash, [string]$BootLog)
$ErrorActionPreference = "Stop"
# The updater is spawned by the app, which is itself a PyInstaller onefile
# child. Its _PYI_* environment points at the OLD build's extraction dir.
# Start-Process inherits this process's environment, so without this cleanup
# the NEW build's bootloader believes it is already extracted, skips its own
# extraction, and dies with "Failed to load Python DLL ... _MEI...python311.dll"
# from the old (now deleted) directory. Verified by direct reproduction.
Get-ChildItem Env: | Where-Object { $_.Name -like "_PYI_*" -or $_.Name -like "PYINSTALLER_*" -or $_.Name -like "_MEIPASS*" } | ForEach-Object {
  try { Remove-Item "Env:$($_.Name)" -ErrorAction SilentlyContinue } catch {}
}
function Log([string]$m) { Add-Content -LiteralPath $LogFile ("[{0}] {1}" -f (Get-Date -Format "HH:mm:ss"), $m) }
# The old app owns the console until it exits. After that, the updater owns
# it only through installation and hands it to the new app at launch.
try { $Host.UI.RawUI.WindowTitle = "Cronus Launcher Update" } catch {}
$script:ConsoleReady = $false
function Phase([string]$m) {
  Log($m)
  if (-not $script:ConsoleReady) { return }
  try {
    Write-Host ("> " + $m) -ForegroundColor Gray
  } catch { try { Write-Host $m -ForegroundColor Gray } catch {} }
}
function WaitPump([int]$seconds) {
  Start-Sleep -Seconds $seconds
}
$pendingExe = ""
$backupExe = ""
$swapped = $false
$launchedPid = 0
try {
  Log("waiting for PID $ParentPid")
  $deadline = (Get-Date).AddSeconds(__TIMEOUT__)
  while ($true) {
    try { $p = Get-Process -Id $ParentPid -ErrorAction Stop; Start-Sleep -Milliseconds 400 }
    catch { break }
    if ((Get-Date) -gt $deadline) { Log("parent still alive; aborting"); exit 3 }
  }
  WaitPump 1
  $script:ConsoleReady = $true
  Write-Host "Cronus Launcher updater" -ForegroundColor Blue
  Write-Host ("Installing v" + $Version) -ForegroundColor Gray
  if (-not (Test-Path -LiteralPath $StagedExe)) { Phase("Update package is missing; stopping"); exit 4 }
  Phase("Preparing files")
  # Copy beside the target first: stage may be on another volume, and a
  # cross-volume Move-Item is not atomic. The old install remains untouched.
  $updateId = [guid]::NewGuid().ToString("N")
  $pendingExe = "$CurrentExe.pending-$updateId"
  $backupExe = "$CurrentExe.previous-$updateId"
  Copy-Item -LiteralPath $StagedExe -Destination $pendingExe -Force
  $copiedHash = (Get-FileHash -LiteralPath $pendingExe -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($copiedHash -ne $ExpectedHash.ToLowerInvariant()) { throw "copied package checksum mismatch" }
  $swapped = $false
  for ($i = 1; $i -le 10; $i++) {
    try {
      if (Test-Path -LiteralPath $CurrentExe) {
        try {
          [System.IO.File]::Replace($pendingExe, $CurrentExe, $backupExe)
        } catch {
          # Some Windows filesystems do not support ReplaceFile. Keep a
          # reversible same-directory rename fallback for portable drives.
          Log("atomic replace unavailable; trying reversible rename: $($_.Exception.Message)")
          [System.IO.File]::Move($CurrentExe, $backupExe)
          try { [System.IO.File]::Move($pendingExe, $CurrentExe) }
          catch {
            [System.IO.File]::Move($backupExe, $CurrentExe)
            throw
          }
        }
      } else {
        [System.IO.File]::Move($pendingExe, $CurrentExe)
      }
      $swapped = Test-Path -LiteralPath $CurrentExe
      if ($swapped) { break }
    } catch {
      Log("swap try $i failed: $($_.Exception.Message)")
    }
    WaitPump 2
  }
  if (-not $swapped) { throw "could not install verified package; previous app is still available" }
  # Pre-launch sweep: make sure no same-app process is still around (a
  # lingering old instance trips the single-instance guard and the new
  # app would exit right away). The script itself is excluded.
  $exeBase = [System.IO.Path]::GetFileNameWithoutExtension($CurrentExe)
  Phase("Checking for leftover app processes")
  $sweepDeadline = (Get-Date).AddSeconds(30)
  while ((Get-Date) -lt $sweepDeadline) {
    $left = @()
    try {
      $left = @(Get-Process -Name $exeBase -ErrorAction SilentlyContinue | Where-Object { $_.Id -ne $PID })
    } catch {}
    if ($left.Count -eq 0) { break }
    Log("leftover same-app PIDs: $(($left | ForEach-Object { $_.Id }) -join ',')" + " - waiting")
    WaitPump 2
  }
  try {
    $still = @(Get-Process -Name $exeBase -ErrorAction SilentlyContinue | Where-Object { $_.Id -ne $PID })
    if ($still.Count -gt 0) {
      Log("leftover PIDs still present after sweep: $(($still | ForEach-Object { $_.Id }) -join ',')")
    }
  } catch {}
  Phase("Starting v$Version")
  $workDir = Split-Path -Parent $CurrentExe
  $launchedPid = 0
  $readyUrl = ""
  # The freshly installed build is launched from $CurrentExe, whose image name
  # is the INSTALLED name (CronusLauncher.exe), while the staged file the user
  # just verified is named after its version (CronusLauncher-<v>.exe). Matching
  # only on the installed name therefore missed the running build entirely:
  # the sweep found nothing, the readiness probe could not confirm, and the
  # update rolled back even though the new app was healthy. Query both names.
  function Get-AppImageNames() {
    $names = @()
    foreach ($candidate in @($CurrentExe, $StagedExe)) {
      if (-not $candidate) { continue }
      try {
        $name = [System.IO.Path]::GetFileName($candidate)
        if ($name -and $names -notcontains $name) { $names += $name }
      } catch {}
    }
    return @($names)
  }
  function Get-TargetAppPids([string]$ExpectedExe) {
    $ids = @()
    try {
      $expectedPath = [System.IO.Path]::GetFullPath($ExpectedExe)
      $names = @(Get-AppImageNames)
      if ($names.Count -eq 0) { return @() }
      $filter = ($names | ForEach-Object { "Name='$_'" }) -join " OR "
      foreach ($item in @(Get-CimInstance Win32_Process -Filter $filter -ErrorAction Stop)) {
        if (-not $item.ExecutablePath) { continue }
        try {
          $actualPath = [System.IO.Path]::GetFullPath([string]$item.ExecutablePath)
          if ([string]::Equals($actualPath, $expectedPath, [StringComparison]::OrdinalIgnoreCase)) {
            $ids += [int]$item.ProcessId
          }
        } catch {}
      }
    } catch {}
    return @($ids | Select-Object -Unique)
  }
  function Test-ProcessDescendsFrom([int]$ProcessId, [int]$RootPid) {
    $cursor = $ProcessId
    for ($depth = 0; $depth -lt 16; $depth++) {
      if ($cursor -eq $RootPid) { return $true }
      try {
        $node = Get-CimInstance Win32_Process -Filter "ProcessId = $cursor" -ErrorAction Stop
        if ($null -eq $node) { return $false }
        $parent = [int]$node.ParentProcessId
        if ($parent -le 0 -or $parent -eq $cursor) { return $false }
        $cursor = $parent
      } catch { return $false }
    }
    return $false
  }
  function Get-LaunchTreePids([int]$RootPid) {
    $script:ProcessTreeQueryOk = $false
    $ids = New-Object 'System.Collections.Generic.HashSet[int]'
    [void]$ids.Add($RootPid)
    try {
      $items = @(Get-CimInstance Win32_Process -Property ProcessId, ParentProcessId -ErrorAction Stop)
      $script:ProcessTreeQueryOk = $true
      $changed = $true
      while ($changed) {
        $changed = $false
        foreach ($item in $items) {
          $childProcessId = [int]$item.ProcessId
          $parentProcessId = [int]$item.ParentProcessId
          if ($childProcessId -gt 0 -and $ids.Contains($parentProcessId) -and $ids.Add($childProcessId)) {
            $changed = $true
          }
        }
      }
    } catch { Log("could not inspect launched process tree: $($_.Exception.Message)") }
    return @($ids)
  }
  function ProbeReady([int]$StartedPid, [string]$ExpectedExe, [string]$ExpectedVersion) {
    for ($port = 7777; $port -le 7796; $port++) {
      try {
        $r = Invoke-RestMethod -Uri "http://127.0.0.1:${port}/api/app/ready" -TimeoutSec 2 -ErrorAction Stop
        # Record what is actually listening, even on mismatch: without this
        # every failure looks identical ("API never answered") and a
        # version/PID mismatch is impossible to diagnose from the log.
        try {
          $script:LastSeenPort = $port
          $script:LastSeenVersion = [string]$r.version
          $script:LastSeenPid = [int]$r.pid
        } catch {}
        if ([string]$r.version -ne $ExpectedVersion) { continue }
        $reportedPid = 0
        try { $reportedPid = [int]$r.pid } catch {}
        if ($reportedPid -gt 0 -and $reportedPid -eq $StartedPid) { return $true }
        # A PyInstaller one-file bootstrapper hands off to a Python worker and
        # then exits, so $StartedPid is a dead handle while the worker (the
        # PID the API reports) lives on as an orphan. Walking the parent chain
        # is therefore unreliable: it only succeeds while the dead parent's
        # process row still exists, and it fails on any machine that reuses or
        # reaps PIDs quickly. The worker's image is the installed exe, which is
        # the durable identity to match on.
        if ($reportedPid -gt 0 -and ((Get-TargetAppPids -ExpectedExe $ExpectedExe) -contains $reportedPid)) {
          return $true
        }
        if ($reportedPid -gt 0 -and (Test-ProcessDescendsFrom -ProcessId $reportedPid -RootPid $StartedPid)) { return $true }
      } catch {}
    }
    return $false
  }
  # A onefile cold extract plus Defender scan can take a minute, so give
  # each attempt a long settle window instead of a few seconds.
  if (-not $AppArgs) { $AppArgs = "--post-update" }
  # Start-Process treats one string as one argument vector entry: a value
  # like "--post-update --autostart" would arrive as a SINGLE argv token and
  # the `"--post-update" in sys.argv` / `"--autostart" in sys.argv` checks
  # in the new app would silently miss. Always launch with a token array.
  $AppArgsArray = @($AppArgs -split '\s+' | Where-Object { $_ })
  if ($AppArgsArray.Count -eq 0) { $AppArgsArray = @("--post-update") }
  $script:LastSeenPort = 0
  $script:LastSeenVersion = ""
  $script:LastSeenPid = 0
  for ($attempt = 1; $attempt -le 5; $attempt++) {
    $script:LastSeenPort = 0
    $script:LastSeenVersion = ""
    $script:LastSeenPid = 0
    try {
      if ($attempt -gt 1) { Phase("Retrying app startup ($attempt of 5)") }
      # Launch the new app with its own visible console. A previous version
      # redirected the child's stdout/stderr into the boot log permanently:
      # the healthy new build then ran its whole session with no terminal
      # output (farm worked, console stayed silent) until a manual restart.
      # Stillborn diagnosis does not need that redirect: the app persists
      # fatal boot errors to cronus_rt1.log itself, and the updater tails
      # that file below when an attempt fails. $BootLog keeps only the
      # per-attempt marker lines as an audit trail.
      try {
        if ($BootLog) {
          $bootDir = Split-Path -Parent $BootLog
          if ($bootDir -and -not (Test-Path -LiteralPath $bootDir)) { New-Item -ItemType Directory -Path $bootDir -Force | Out-Null }
          Add-Content -LiteralPath $BootLog ("[attempt $attempt] launching $CurrentExe args: $($AppArgsArray -join ' ')")
        }
      } catch {}
      $p = Start-Process -FilePath $CurrentExe -WorkingDirectory $workDir -WindowStyle Normal -ArgumentList $AppArgsArray -PassThru
      if ($null -eq $p) {
        Log("launch attempt ${attempt}: no process handle returned")
      } else {
        Log("launch attempt $attempt started PID $($p.Id); waiting")
        # A onefile launcher can exit while its same-exe worker is still
        # starting. Treat the process handle as a hint, not proof of failure;
        # wait for the versioned local API from the verified executable path.
        $readyWaitSeconds = if ($attempt -eq 1) { 180 } else { 60 }
        $readyDeadline = (Get-Date).AddSeconds($readyWaitSeconds)
        # The bootstrapper exits the moment it has forked the worker, so "no
        # processes at all" is briefly TRUE on a perfectly healthy start. Give
        # the handoff a real grace period before treating it as a crash, and
        # remember the exit code the first time the handle reports one (after
        # the process is gone the code is no longer readable, which is why the
        # old log always printed an empty exit code).
        $handoffGraceSeconds = 30
        $handoffDeadline = (Get-Date).AddSeconds($handoffGraceSeconds)
        $starterExitCode = "unknown"
        $starterExitRecorded = $false
        Phase("Waiting for v$Version to become ready (up to $readyWaitSeconds seconds)")
        while ((Get-Date) -lt $readyDeadline) {
          if (ProbeReady -StartedPid $p.Id -ExpectedExe $CurrentExe -ExpectedVersion $Version) { $readyUrl = "ready"; break }
          $targetPids = @(Get-TargetAppPids -ExpectedExe $CurrentExe)
          $starterAlive = $false
          try { $null = Get-Process -Id $p.Id -ErrorAction Stop; $starterAlive = $true } catch {}
          if (-not $starterAlive -and -not $starterExitRecorded) {
            # Read the code once, while the handle still knows it.
            try { if ($p.HasExited) { $starterExitCode = [string]$p.ExitCode; $starterExitRecorded = $true } } catch {}
          }
          $launchTreePids = @()
          $launchTreeAlive = $false
          $treeQueryOk = $true
          if ($targetPids.Count -eq 0 -and -not $starterAlive) {
            $launchTreePids = @(Get-LaunchTreePids -RootPid $p.Id)
            $treeQueryOk = [bool]$script:ProcessTreeQueryOk
            foreach ($treePid in $launchTreePids) {
              if ([int]$treePid -eq [int]$p.Id) { continue }
              try { $null = Get-Process -Id ([int]$treePid) -ErrorAction Stop; $launchTreeAlive = $true; break } catch {}
            }
          }
          if ($targetPids.Count -eq 0 -and -not $starterAlive -and -not $launchTreeAlive -and $treeQueryOk) {
            if ((Get-Date) -lt $handoffDeadline) {
              # Still inside the bootstrapper-to-worker handoff window.
              WaitPump 3
              continue
            }
            Log("launch attempt ${attempt}: no target executable process remains after ${handoffGraceSeconds}s grace; starter exit code=$starterExitCode")
            break
          }
          WaitPump 3
        }
        if ($readyUrl -ne "") {
          $launchedPid = $p.Id
          # The launched app may now be writing to this same console. Keep
          # the handoff silent to avoid corrupting its startup display.
          Log("new version is ready")
          break
        }
        # A stillborn build persists its traceback to the app log (see the
        # fatal_boot_error handler in main.py). Tail it here: without this
        # the user only ever sees "API never answered", which says nothing
        # about the actual cause. The path is derived from the stage layout
        # (stage dir lives next to the logs dir), so no new parameter is needed.
        $bootTail = ""
        try {
          $appLogFile = Join-Path (Join-Path (Split-Path -Parent (Split-Path -Parent $StagedExe)) "logs") "cronus_rt1.log"
          if ($appLogFile -and (Test-Path -LiteralPath $appLogFile)) {
            $bootTail = ((Get-Content -LiteralPath $appLogFile -Tail 6 -ErrorAction SilentlyContinue) -join " | ")
          }
        } catch {}
        if ($targetPids.Count -gt 0) {
          Log("launch attempt ${attempt}: API never answered; stopping target PIDs $(($targetPids) -join ',') (last seen: version='$script:LastSeenVersion' pid=$script:LastSeenPid port=$script:LastSeenPort; starter exit code=$starterExitCode; app log tail: $bootTail)")
          foreach ($targetPid in $targetPids) {
            try { Stop-Process -Id $targetPid -Force -ErrorAction SilentlyContinue } catch {}
          }
        } else {
          Log("launch attempt ${attempt}: API never answered (last seen: version='$script:LastSeenVersion' pid=$script:LastSeenPid port=$script:LastSeenPort; starter exit code=$starterExitCode; app log tail: $bootTail)")
        }
        $launchTreePids = @(Get-LaunchTreePids -RootPid $p.Id)
        if ($launchTreePids.Count -gt 0) {
          Log("launch attempt ${attempt}: stopping launched process tree $(($launchTreePids) -join ',')")
          foreach ($treePid in @($launchTreePids | Where-Object { [int]$_ -ne [int]$p.Id })) {
            try { Stop-Process -Id ([int]$treePid) -Force -ErrorAction SilentlyContinue } catch {}
          }
          try { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue } catch {}
        }
        WaitPump 2
      }
    } catch {
      Log("launch attempt $attempt failed: $($_.Exception.Message)")
    }
    WaitPump 3
  }
  if ($launchedPid -eq 0) {
    $restored = $false
    if (Test-Path -LiteralPath $backupExe) {
      try {
        Remove-Item -LiteralPath $CurrentExe -Force -ErrorAction SilentlyContinue
        [System.IO.File]::Move($backupExe, $CurrentExe)
        Log("restored prior target executable")
        $restored = Test-Path -LiteralPath $CurrentExe
      } catch { Log("rollback failed: $($_.Exception.Message)") }
    } else {
      Remove-Item -LiteralPath $CurrentExe -Force -ErrorAction SilentlyContinue
    }
    $msg = "Could not start v$Version after 5 attempts. Recovery was attempted."
    Log("launch failed after retries; " + $msg)
    # Never leave the user with nothing running and a console that just
    # vanishes: bring the restored previous build back so the app is usable,
    # then keep this console open long enough to actually read the message.
    if ($restored) {
      try {
        Log("relaunching restored previous build")
        Start-Process -FilePath $CurrentExe -WorkingDirectory $workDir -WindowStyle Normal | Out-Null
      } catch { Log("relaunch of restored build failed: $($_.Exception.Message)") }
    }
    try {
      Write-Host ("> " + $msg) -ForegroundColor Red
      Write-Host ("  App: " + $CurrentExe) -ForegroundColor Gray
      Write-Host ("  Log: " + $LogFile) -ForegroundColor Gray
      if ($BootLog) { Write-Host ("  Boot output: " + $BootLog) -ForegroundColor Gray }
      if ($restored) { Write-Host "> Previous version was restored and relaunched." -ForegroundColor Gray }
    } catch {}
    WaitPump 60
    exit 7
  }
  Log("done ($readyUrl)")
  if (Test-Path -LiteralPath $backupExe) { Remove-Item -LiteralPath $backupExe -Force -ErrorAction SilentlyContinue }
  try {
    Remove-Item -LiteralPath $StagedExe -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path (Split-Path -Parent $StagedExe) "checksums.txt") -Force -ErrorAction SilentlyContinue
    # The new build owns its own console now, so the attempt-marker boot log
    # is not locked by any running process and is removed with the stage.
    if ($BootLog) { Remove-Item -LiteralPath $BootLog -Force -ErrorAction SilentlyContinue }
    try { Remove-Item -LiteralPath ($BootLog + ".err") -Force -ErrorAction SilentlyContinue } catch {}
  } catch {}
  exit 0
} catch {
  if ($launchedPid -eq 0 -and $swapped) {
    try {
      if (Test-Path -LiteralPath $backupExe) {
        Remove-Item -LiteralPath $CurrentExe -Force -ErrorAction SilentlyContinue
        [System.IO.File]::Move($backupExe, $CurrentExe)
        Log("restored previous executable after updater error")
      } else {
        Remove-Item -LiteralPath $CurrentExe -Force -ErrorAction SilentlyContinue
      }
    } catch { Log("automatic rollback failed: $($_.Exception.Message)") }
  }
  Log("failed: $($_.Exception.Message)")
  # Once the new app answers its readiness check it may already be writing
  # startup output to this console. Never let updater cleanup/error output
  # corrupt the new app's terminal view.
  if ($launchedPid -eq 0) {
    try {
      Write-Host "> Update failed. Check the log, then start the app again." -ForegroundColor Red
      Write-Host ("  Log: " + $LogFile) -ForegroundColor Gray
    } catch {}
  }
  WaitPump 10
  exit 5
} finally {
  try { Remove-Item -LiteralPath $pendingExe -Force -ErrorAction SilentlyContinue } catch {}
  try { Remove-Item -LiteralPath $PSCommandPath -Force -ErrorAction SilentlyContinue } catch {}
}
""".replace("__TIMEOUT__", str(int(SWAP_TIMEOUT_SECONDS)))


class _UpdatePlan(NamedTuple):
    version: str
    exe_url: str
    sums_url: str
    signature_url: str
    exe_size: int
    sums_size: int
    signature_size: int
    requires_elevation: bool


class _UpdateStage(NamedTuple):
    stage: str
    exe_name: str
    staged_exe: str
    staged_sums: str
    staged_signature: str


def _sizes_within_limits(
    exe_size: int,
    sums_size: int,
    signature_size: int,
) -> bool:
    return (
        0 < exe_size <= MAX_EXE_SIZE_BYTES
        and 0 < sums_size <= MAX_CHECKSUMS_SIZE_BYTES
        and 0 < signature_size <= MAX_SIGNATURE_SIZE_BYTES
    )


def _requires_elevation() -> bool:
    try:
        install_dir = os.path.dirname(os.path.abspath(app_paths.EXECUTABLE_PATH))
        with tempfile.NamedTemporaryFile(
            prefix=".cronus-update-check-",
            dir=install_dir,
            delete=False,
        ) as probe:
            probe_path = probe.name
        os.remove(probe_path)
    except Exception:
        return True
    return False


def _app_args() -> str:
    app_args = "--post-update"
    if "--autostart" in sys.argv:
        app_args += " --autostart"
    return app_args


def _swap_args(
    script: str,
    version: str,
    new_exe: str,
    stage: _UpdateStage,
    log_file: str,
    boot_log: str,
    expected: str,
    app_args: str,
) -> list[str]:
    return [
        "-NoProfile",
        "-NonInteractive",
        "-WindowStyle",
        "Normal",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        script,
        "-ParentPid",
        str(os.getpid()),
        "-CurrentExe",
        new_exe,
        "-StagedExe",
        stage.staged_exe,
        "-LogFile",
        log_file,
        "-Version",
        version,
        "-AppArgs",
        app_args,
        "-ExpectedHash",
        expected,
        "-BootLog",
        boot_log,
    ]


class AppUpdater:

    """Small interface, deep implementation: start_update() + status()."""

    def __init__(self, farm: Any, logger: Callable[..., None] | None = None):
        self._farm = farm
        self._log = logger or (lambda *args, **kwargs: None)
        self._lock = threading.RLock()
        self._job = self._new_job("idle")

    @staticmethod
    def _new_job(state: str, **extra: Any) -> dict[str, Any]:
        payload = {
            "active": False,
            "state": state,
            "ok": state in {"idle", "done"},
            "msg": "",
            "version": "",
            "progress": "",
            "error": "",
            "need_confirm_stop": False,
            "started_at": None,
            "finished_at": None,
        }
        payload.update(extra)
        return payload

    def _set_job(self, **values: Any) -> dict[str, Any]:
        with self._lock:
            self._job.update(values)
            return dict(self._job)

    def status(self) -> dict[str, Any]:
        with self._lock:
            job = dict(self._job)
        snap = check_app_update()
        job["available"] = bool(snap.get("update_available"))
        job["latest_version"] = str(snap.get("latest_version") or "")
        job["latest_url"] = str(snap.get("latest_url") or "")
        job["current_version"] = str(snap.get("current_version") or "")
        job["compiled"] = bool(app_paths.IS_COMPILED)
        return {"ok": True, "job": job}

    def start_update(self, confirm_stop_farm: bool = False) -> dict[str, Any]:
        if not app_paths.IS_COMPILED:
            return {
                "ok": False,
                "accepted": False,
                "msg": "Source run: pull the latest code instead",
            }
        with self._lock:
            if self._job.get("active"):
                return {
                    "ok": True,
                    "accepted": False,
                    "duplicate": True,
                    "msg": "Update already running",
                    "job": dict(self._job),
                }
            self._job = self._new_job(
                "starting",
                active=True,
                ok=False,
                started_at=time.time(),
            )
        snap = check_app_update()
        plan, error = self._update_plan(snap)
        if error is not None:
            return error
        assert plan is not None
        farm_running = bool(getattr(self._farm, "running", False))
        if farm_running and not confirm_stop_farm:
            self._set_job(
                active=False,
                state="idle",
                ok=False,
                need_confirm_stop=True,
                msg="Farm is running",
                version=plan.version,
            )
            return {
                "ok": False,
                "accepted": False,
                "need_confirm_stop": True,
                "msg": "Farm is running. Confirm to stop it and update.",
                "version": plan.version,
            }
        self._set_job(
            state="downloading",
            version=plan.version,
            msg=f"Downloading v{plan.version}",
        )
        thread = threading.Thread(
            target=self._run,
            args=(
                plan.version,
                plan.exe_url,
                plan.sums_url,
                plan.signature_url,
                plan.exe_size,
                plan.sums_size,
                plan.signature_size,
                bool(farm_running and confirm_stop_farm),
                plan.requires_elevation,
            ),
            name="CronusAppUpdate",
            daemon=True,
        )
        thread.start()
        return {
            "ok": True,
            "accepted": True,
            "msg": f"Updating to v{plan.version}",
            "job": self.status()["job"],
        }

    def _update_plan(
        self,
        snap: dict[str, Any],
    ) -> tuple[_UpdatePlan | None, dict[str, Any] | None]:
        version = str(snap.get("latest_version") or "")
        if not snap.get("update_available") or not version:
            self._set_job(
                active=False,
                state="idle",
                ok=False,
                msg="No update available",
            )
            return None, {
                "ok": False,
                "accepted": False,
                "msg": "No update available",
            }
        if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?", version):
            message = "Update rejected: invalid release version"
            self._set_job(
                active=False,
                state="failed",
                ok=False,
                error=message,
                msg=message,
                finished_at=time.time(),
            )
            return None, {
                "ok": False,
                "accepted": False,
                "msg": message,
            }
        exe_name = f"{EXE_ASSET_PREFIX}{version}{EXE_ASSET_SUFFIX}"
        exe_url = pick_exe_asset(snap, version)
        sums_url = pick_checksums_asset(snap)
        signature_url = pick_signature_asset(snap, version)
        if not exe_url or not sums_url or not signature_url:
            self._set_job(
                active=False,
                state="idle",
                ok=False,
                msg="Release assets missing",
            )
            return None, {
                "ok": False,
                "accepted": False,
                "msg": "Release assets missing for v" + version,
            }
        exe_size = asset_size(snap, exe_name)
        sums_size = asset_size(snap, CHECKSUMS_ASSET)
        signature_size = asset_size(snap, exe_name + ".sig")
        if not _sizes_within_limits(exe_size, sums_size, signature_size):
            message = (
                "Update rejected: release asset size is missing or outside "
                "safe limits"
            )
            self._set_job(
                active=False,
                state="failed",
                ok=False,
                error=message,
                msg=message,
                version=version,
                finished_at=time.time(),
            )
            return None, {
                "ok": False,
                "accepted": False,
                "msg": message,
            }
        return _UpdatePlan(
            version=version,
            exe_url=exe_url,
            sums_url=sums_url,
            signature_url=signature_url,
            exe_size=exe_size,
            sums_size=sums_size,
            signature_size=signature_size,
            requires_elevation=_requires_elevation(),
        ), None

    def _prune_stage_logs(self, stage: str) -> None:
        try:
            for name in os.listdir(stage):
                if name.startswith("newapp_boot_") and name.endswith(".log"):
                    try:
                        os.remove(os.path.join(stage, name))
                    except Exception:
                        "intentional: ignore exception"
        except Exception:
            "intentional: ignore exception"

    def _prepare_update_stage(self, version: str) -> _UpdateStage:
        stage = os.path.join(app_paths.APP_DATA_DIR, STAGE_DIRNAME)
        os.makedirs(stage, exist_ok=True)
        # Attempt-marker boot logs from previous updates are not held
        # open by any running build (the child keeps its own console),
        # so prune them instead of accumulating one file per update.
        self._prune_stage_logs(stage)
        exe_name = f"{EXE_ASSET_PREFIX}{version}{EXE_ASSET_SUFFIX}"
        return _UpdateStage(
            stage=stage,
            exe_name=exe_name,
            staged_exe=os.path.join(stage, exe_name),
            staged_sums=os.path.join(stage, CHECKSUMS_ASSET),
            staged_signature=os.path.join(stage, exe_name + ".sig"),
        )

    def _progress_callback(
        self,
        kind: str,
    ) -> Callable[[int, int], None]:
        def report(received: int, total: int) -> None:
            pct = (
                f"{received * 100 // total}%"
                if total > 0
                else f"{received // 1024}KB"
            )
            self._set_job(progress=f"{kind} {pct}")

        return report

    def _download_and_verify(
        self,
        plan: _UpdatePlan,
        stage: _UpdateStage,
    ) -> str:
        self._set_job(
            state="downloading",
            msg=f"Downloading v{plan.version}",
        )
        _download(
            plan.exe_url,
            stage.staged_exe,
            self._progress_callback("downloading"),
            expected_size=plan.exe_size,
            max_size=MAX_EXE_SIZE_BYTES,
        )
        self._set_job(
            state="verifying",
            progress="verifying",
            msg="Verifying checksum",
        )
        _download(
            plan.sums_url,
            stage.staged_sums,
            expected_size=plan.sums_size,
            max_size=MAX_CHECKSUMS_SIZE_BYTES,
        )
        _download(
            plan.signature_url,
            stage.staged_signature,
            expected_size=plan.signature_size,
            max_size=MAX_SIGNATURE_SIZE_BYTES,
        )
        with open(stage.staged_sums, encoding="utf-8", errors="replace") as handle:
            expected = parse_checksums(handle.read(), stage.exe_name)
        if not expected:
            raise RuntimeError("checksum entry missing for " + stage.exe_name)
        actual = sha256_file(stage.staged_exe)
        if actual != expected:
            raise RuntimeError("checksum mismatch (download corrupted?)")
        with open(stage.staged_signature, "rb") as handle:
            signature_manifest = handle.read(MAX_SIGNATURE_SIZE_BYTES + 1)
        if not verify_signature_manifest(
            stage.staged_exe,
            signature_manifest,
            plan.version,
            stage.exe_name,
        ):
            raise RuntimeError(
                "release signature is invalid or does not match this version "
                "and file"
            )
        self._log("UPDATE", "package_verified", version=plan.version)
        return expected

    def _write_swap_script(self, stage: str, version: str) -> str:
        script = os.path.join(stage, f"cronus_updater_{version}.ps1")
        with open(script, "w", encoding="utf-8") as handle:
            handle.write(_UPDATER_PS1)
        return script

    def _snapshot_log_pos(self, log_file: str) -> int:
        try:
            return os.path.getsize(log_file)
        except Exception:
            return 0

    def _launch_swap_script(
        self,
        ps_args: list[str],
        requires_elevation: bool,
    ) -> subprocess.Popen[Any] | None:
        if requires_elevation:
            # Ask for UAC before stopping the farm. Declining elevation
            # leaves the running app and farm untouched.
            shell_execute = ctypes.windll.shell32.ShellExecuteW
            shell_execute.restype = ctypes.c_void_p
            result = shell_execute(
                None,
                "runas",
                "powershell.exe",
                subprocess.list2cmdline(ps_args),
                None,
                1,
            )
            if not result or int(result) <= 32:
                raise RuntimeError(
                    "administrator permission was not granted for the "
                    "protected install folder"
                )
            return None
        return subprocess.Popen(
            ["powershell.exe", *ps_args],
            close_fds=True,
            env=_clean_env_for_updater(),
        )

    @staticmethod
    def _read_log_delta(log_file: str, log_pos: int) -> tuple[str, int]:
        try:
            with open(log_file, "rb") as handle:
                handle.seek(log_pos)
                chunk = handle.read().decode("utf-8", errors="replace")
                log_pos = handle.tell()
        except Exception:
            chunk = ""
        return chunk, log_pos

    def _wait_for_script_start(
        self,
        proc: subprocess.Popen[Any] | None,
        log_file: str,
        log_pos: int,
    ) -> None:
        # Verified handoff: a stillborn swap script (e.g. a syntax error)
        # exits instantly and writes nothing. Never suicide the app until
        # the script proves it started via its first log marker.
        marker = f"waiting for PID {os.getpid()}"
        script_started = False
        script_exit: int | None = None
        deadline = time.time() + 15.0
        while time.time() < deadline:
            script_exit = proc.poll() if proc is not None else None
            if proc is not None and script_exit is not None:
                break
            chunk, log_pos = self._read_log_delta(log_file, log_pos)
            if marker in chunk:
                script_started = True
                break
            time.sleep(0.5)
        if not script_started:
            if proc is not None:
                try:
                    proc.kill()
                except Exception:
                    "intentional: ignore exception"
            if script_exit is not None:
                raise RuntimeError(
                    "updater script exited immediately "
                    f"(code {script_exit}) - see {log_file}"
                )
            raise RuntimeError(
                "updater script did not start "
                f"(no log marker in 15s) - see {log_file}"
            )

    def _finish_update(self, stop_farm: bool, version: str) -> None:
        if stop_farm:
            try:
                self._farm.stop()
            except Exception as exc:
                self._log(
                    "UPDATE",
                    "farm_stop_failed",
                    "warning",
                    error=exc,
                )
        self._set_job(
            state="restarting",
            progress="restarting",
            msg="Verified. Restarting into the new version…",
        )
        self._log("UPDATE", "relaunching", version=version)
        time.sleep(2.0)
        # Single writer: the swap script already printed the progress
        # line and the "> updating to vX..." header, and it announces
        # "> new version running" itself. Anything typed here lands
        # mid-stream between the script's lines, so stay silent.
        os._exit(0)

    def _run(
        self,
        version: str,
        exe_url: str,
        sums_url: str,
        signature_url: str,
        exe_size: int,
        sums_size: int,
        signature_size: int,
        stop_farm: bool,
        requires_elevation: bool,
    ) -> None:
        try:
            plan = _UpdatePlan(
                version=version,
                exe_url=exe_url,
                sums_url=sums_url,
                signature_url=signature_url,
                exe_size=exe_size,
                sums_size=sums_size,
                signature_size=signature_size,
                requires_elevation=requires_elevation,
            )
            stage = self._prepare_update_stage(plan.version)
            expected = self._download_and_verify(plan, stage)
            current_exe = os.path.abspath(app_paths.EXECUTABLE_PATH)
            # Keep the installed path stable so desktop/taskbar shortcuts and
            # startup entries continue to point at the same executable.
            new_exe = current_exe
            script = self._write_swap_script(stage.stage, plan.version)
            log_file = os.path.join(stage.stage, UPDATER_LOG_NAME)
            boot_log = os.path.join(
                stage.stage,
                f"newapp_boot_{plan.version}.log",
            )
            # Snapshot first: the script may log its marker within
            # milliseconds of starting.
            log_pos = self._snapshot_log_pos(log_file)
            # Forward boot mode so an update during --autostart resumes the
            # boot chain (auto farm) in the new process.
            app_args = _app_args()
            ps_args = _swap_args(
                script,
                plan.version,
                new_exe,
                stage,
                log_file,
                boot_log,
                expected,
                app_args,
            )
            proc = self._launch_swap_script(
                ps_args,
                plan.requires_elevation,
            )
            self._wait_for_script_start(proc, log_file, log_pos)
            self._finish_update(stop_farm, plan.version)
        except Exception as exc:
            self._log(
                "UPDATE",
                "update_failed",
                "error",
                error=exc,
                version=version,
            )
            self._set_job(
                active=False,
                state="failed",
                ok=False,
                error=str(exc),
                msg=f"Update failed: {exc}",
                finished_at=time.time(),
            )
