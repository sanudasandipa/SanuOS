# Architecture decisions

## ADR-001 — Use Debian live-build for the initial image

- **Decision:** use Debian 13 `trixie`, amd64, live-build and `iso-hybrid` output.
- **Why:** Debian is the requested base; live-build assembles a live root filesystem and boot medium from package lists and staged configuration.
- **Boundary:** the initial image is a live VM target without a disk installer (`--debian-installer none`). No physical-disk install is part of this milestone.
- **Verification:** build and boot are still pending on a Debian VM.

## ADR-002 — KDE Plasma 6 as desktop

- **Decision:** include KDE Plasma 6 and SDDM from Debian 13 repositories.
- **Why:** this aligns with the original requirements and preserves upstream KDE components instead of creating a desktop shell prematurely. The previous Xfce selection was inconsistent and has been removed.
- **Tradeoff:** KDE's larger package footprint must be measured in the VM; no performance claim is made yet.

## ADR-003 — Python/Tk for initial desktop utilities

- **Decision:** use Python standard library and Tk for the initial Project Pulse and System Information tools.
- **Why:** they can be developed and tested without pip dependencies and remain independent of AI services.
- **Tradeoff:** Tk is not a native Qt/Kirigami interface and does not satisfy the eventual Control Center design. Treat this as a small first vertical slice.

## ADR-004 — Keep resource limiting scoped to the scan process

- **Decision:** use a transient systemd user scope with CPUQuota for Linux; validate cgroup v2 `cpu.max` inside the worker before scanning. Windows pacing is explicitly an approximation.
- **Why:** the whole desktop should not be throttled, and the model should not report a quota it did not verify.
- **Verification:** unit-level parser and command tests exist; actual Linux delegation/quota behavior remains unverified.

## ADR-005 — Defer host Linux installation

- **Decision:** do not install/enable WSL or install virtualization tools on Windows for this step.
- **Why:** host-level changes are outside the requested build action and no existing Debian VM is available. Use an isolated Debian 13 VM when provisioned.

## ADR-006 — Ship Phase 2 as an independent live image

Keep the known working 0.1.0 ISO. The 0.2.0 project uses a distinct folder, volume label and artifact name. Choose zstd level 5 and record actual resource use on the next build. The earlier freeze was not conclusively diagnosed.

## ADR-007 — Extend Plasma and retain the KDE fallback

The Home utility uses Qt 6. The layout script moves the existing task manager, preserving access to the KDE menu. Use the standard SDDM and lock-screen implementation and change artwork only. Never ask the user for credentials through Home. The first-login marker protects later choices. D-Bus success alone does not prove rendering.
