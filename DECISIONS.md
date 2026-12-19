# Architecture decisions

## Base and desktop

Keep the Debian 13 amd64 live-build recipe, KDE Plasma 6 and SDDM. Keep upstream login and lock implementations. The ISO is a live environment with no installer. Distinct versions, labels and output folders protect older images.

## Qt applications

Phase 3 replaces the original Tk windows. Use Debian python3-pyqt6 in the ISO and support PySide6 Essentials for the portable preview. Keep sampling, comparison and launcher logic independent of Qt. Run scans through QProcess to support cancellation and leave the UI responsive.

## Resource controls

Limit only the separate Quiet worker with a transient systemd user scope and a verified cgroup v2 CPU limit. Preserve the normal scan and the portable approximation. Reject mixed inputs and incomplete baselines. Store up to 50 complete results per selection in memory.

## Desktop and privacy

Use a single stock-panel guard and separate Plasma launcher URLs. Preserve the original menu and first-login marker. Monitor through read-only system interfaces and export only aggregate data at the user's request. Do not run project code or start a monitoring daemon.

## Workspace data

A local SQLite database stores unique absolute folder paths and versioned boards. Conflicting edits are rejected. Only an explicit export writes a portable JSON file. Import validates field types and size and asks for a folder. Template files are created exclusively inside new directories. Tool launches use fixed argument lists.

## Builder

Use the existing local Debian VM and SSH forwarding. The Windows helper creates a fresh directory and verifies the downloaded image. Retry mode downloads the existing result by ID. The builder moves the new ISO into dist using a hard link followed by unlink, with a copy and hash check across filesystems. Temporary live-build trees are preserved for inspection. Test bootability separately. No Git push, host reconfiguration, disk cleanup or automatic VM shutdown is performed.
