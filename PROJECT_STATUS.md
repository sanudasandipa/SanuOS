# SanuOS build status · 18 December 2026

## Phase 3 · 0.3.0 candidate

The source, tests, build helper and packaging are ready. Local verification covers Windows offscreen Qt 6 via PySide6 Essentials, simulated Linux counters, real portable worker processes and the Node panel model. The transfer test uses a simulated SSH transport and a small fixture. The live image uses Debian PyQt6.

VirtualBox management denied access and the existing SSH port was unavailable during development. The Windows Git Bash runtime could not initialize, so Debian shell validation remains in the build pipeline. No Phase 3 ISO build, BIOS or UEFI boot, live cgroup verification or real dock test is claimed.

## Previous evidence

Phase 1 booted in BIOS mode with seven automated checks. Phase 2 built successfully and booted Plasma on Wayland in BIOS mode. The supplied verification screenshot shows ten passing automated checks. Screenshots confirm the Afterglow wallpaper, top panel and Home window. A blank dock pin and “Unknown application folder” notification prompted the separate launcher URL change. Retain 0.2.0 for comparison.
