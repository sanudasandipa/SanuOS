# Tasks

Status values: Not started, In progress, Implemented, Tested, Verified, Blocked.

## Phase 0 — research and architecture

- [x] Inspect the workspace and the original requirements.
- [x] Check the available development tools and identify platform limitations.
- [x] Verify Debian 13 and KDE Plasma 6 availability and live-build configuration in official references.
- [x] Record architecture choices and development status.
- [ ] Establish a Git commit history. `git init` created repository metadata, but the sandbox owner differs from the workspace owner; Git now blocks inspection as dubious ownership. Do not alter global safe-directory configuration without the user's direction.

## Phase 1 — first bootable system

- [x] Select Debian 13 amd64 and KDE Plasma 6 packages.
- [x] Stage the Project Pulse app and desktop entry.
- [x] Add the first read-only System Information app and launcher entry.
- [x] Add SanuOS wallpaper source and version identity to image staging.
- [x] Include Git, Python, Node.js/npm and C/C++ build tools.
- [ ] Run all automated tests and address failures.
- [ ] Build the ISO on Debian 13 with live-build.
- [ ] Verify the ISO and SHA-256 checksum.
- [ ] Boot BIOS/UEFI configurations in disposable virtual machines and inspect Plasma and SanuOS apps.
- [ ] Run the Linux cgroup-v2 quota verification and project scan in the live session.
- [ ] Confirm/revise actual default wallpaper and launcher configuration in Plasma.

## Deferred phases

Phase 2+ work (dock, custom shell/theme, Control Center, resource manager, AI, MCP, workspace, installer) remains unstarted. Do not imply those features exist.
