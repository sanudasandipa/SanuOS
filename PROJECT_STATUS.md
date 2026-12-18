# SanuOS project status

Updated: 2026-12-18

## Current phase

**Phase 1 — First bootable operating system (in progress).** The workspace has an existing Project Pulse prototype and a `live-build` recipe. Its previous recipe selected Xfce, contrary to the original KDE Plasma 6 requirement. This has been corrected in the package manifest. A bootable ISO has not been generated or verified, so Phase 1 and version 0.1.0 are not complete.

## Environment inspected

- Host: Windows (WMI host and storage queries denied by the environment).
- Python 3.15 and Git are available.
- WSL is not installed. Docker, Podman, QEMU, Rust, Cargo and CMake were not found on PATH.
- No Debian build environment or virtual-machine boot tester is available through the current workspace.
- Host changes such as enabling WSL/installing virtualization software are outside this task. Build and boot the image in a disposable Debian 13 amd64 VM when one is available.

## Implemented in the workspace

- Project Pulse: selected-project source scanning, SHA-256 fingerprinting, change diffing, compression-size and CPU/time comparison, isolated worker process, and Linux CPU-quota verification.
- Read-only System Information application using the running system's Python platform APIs, `/proc/meminfo`, and filesystem usage.
- Debian 13 `live-build` recipe, KDE Plasma/SDDM package selection, desktop entries, SanuOS SVG wallpaper and release identification.
- Automated unit/integration tests for the worker, app staging, system-information data, and desktop packaging.

## Acceptance state

- [x] Debian 13 amd64 and KDE Plasma 6 selected and documented.
- [x] SanuOS wallpaper source and original application entries included in the image staging.
- [x] Developer tools selected in the image package manifest.
- [x] Project Pulse and read-only system information sources present.
- [ ] Full test suite passes in the current Windows environment.
- [ ] Build environment validation passes on Debian 13 amd64 with live-build and dependencies installed.
- [ ] ISO emitted with checksum and manifest.
- [ ] ISO boots in a disposable VM; Plasma session, launcher entries, and apps verified.
- [ ] Project Pulse's Linux cgroup-v2 quota test passes in the VM.

## Verification performed

Initial code review and package selection were performed. A first full test command was interrupted before completion; no full-suite pass is claimed. The ISO build and VM checks were not run because the host has no WSL/Linux environment, live-build, or QEMU. Git repository metadata was initialized, but SID ownership causes Git to refuse operations. Shortly after initialization the command execution helper stopped starting, so further tests and debugging are blocked in this session. See `KNOWN_ISSUES.md` and `NEXT_STEPS.md`.
