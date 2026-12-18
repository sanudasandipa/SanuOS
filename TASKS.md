# Phase 3 verification

- [x] Move Project Pulse and System Information to Qt 6 and remove the Tk dependency.
- [x] Add resource charts, searchable process table, local snapshots and bounded scan history.
- [x] Cover cancellation, worker failure, export privacy, matching work and incomplete scans.
- [x] Pass seven separate launchers to Plasma and check the panel simulation.
- [x] Prepare a fresh Windows-to-Debian transfer, build and checksum workflow.
- [ ] Run the real Debian PyQt6 checks. Inspect all three captured windows and preserve build metadata.
- [ ] Boot the 0.3.0 image in BIOS mode and run verify_live.py. Repeat separately in UEFI.
- [ ] Check all seven dock icons. Confirm each launches its own app without the Phase 2 notification.
- [ ] In System Information, watch the charts for 10 seconds, pause and resume, filter processes by PID, sort RSS and export a snapshot.
- [ ] In Project Pulse, run both modes on the sample, cancel a second run, then scan a project before and after a file edit. Check the history and exported JSON.
- [ ] Try keyboard navigation, light and dark palettes, 1024 × 768 and high DPI. Change the wallpaper, sign out and back in. Confirm no duplicate panel and no overwritten preferences.
- [ ] Capture the verification output and any issues outside the live VM before powering off.
