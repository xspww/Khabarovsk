# Changelog

Entries are grouped by released version. Each release uses one `## [<version>]` section
with `- [NEW]` / `- [CHANGED]` bullets. `release.yml` publishes the matching section as
the GitHub Release body, and the in-app "What's New" dialog reads the same section.

## [3.3.4] - 2026-12-29
- [FIX] Roblox updates correctly when launched outside Cronus.

## [3.3.3] - 2026-12-29
- [NEW] improve something

## [3.3.2] - 2026-12-29
- [CHANGED] Portable `Api.lua` is now a small loader that fetches `lua/run_in_executor.lua` from raw GitHub `main`.
- [FIX] Lua helper no longer opens the Roblox debug console window.
- [FIX] Network disconnect label shows the real `network_drop` reason instead of the trigger that detected it.

## [3.3.1] - 2026-12-28
- [NEW] Faster Auto Rejoin: shorter Lua/cooldown/storm delays and engine-side launch caps.
- [NEW] Roblox START version pin, auto-update resume service, and partial-install cleanup.
- [CHANGED] Removed unused config keys, dead API endpoints, compat shims, and the visual popup detector.
- [FIX] Fixed source-mode Multi Roblox guard path.
- [CHANGED] Moved the update button into the title bar.
