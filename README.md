# SanuOS Developer Edition 0.4.0

A Debian 13 live desktop for amd64 with KDE Plasma 6, Afterglow artwork and four Qt 6 applications. Phase 4 adds a local project catalog and task boards. This is a source release candidate. Keep the previous 0.3.0 ISO for rollback.

**[Build and boot instructions](NEXT_STEPS.md)** · [Verification checklist](TASKS.md) · [Known issues](KNOWN_ISSUES.md)

## Start a project

Choose **SanuOS Workspaces** in Home or on the dock. Press Ctrl+N to create a Python, web or empty project in a new directory. Ctrl+O registers an existing folder. Ctrl+K searches paths and project names. Pin frequent projects and reconnect renamed directories with Locate.

The project view detects common development files. Open Dolphin or Konsole in the selected folder, open a recognized entry file in Kate, or open Project Pulse with the folder selected. Run scans explicitly. Mark tasks with Space and switch to Notes for longer text. Forget removes the board from the local catalog and keeps the source folder intact.

**Live session warning** — The board autosaves to SQLite under the user's data directory. A normal live reboot loses changes. Keep the project folder on persistent storage and save Export board there too. JSON includes your notes, tasks and pin state in plain text. Import board asks you to associate the data with an unlisted project folder. Board export excludes source files. Avoid writing secrets in the notes.

## Desktop tools

- **SanuOS Home** searches installed system applications and opens KDE controls. Use Ctrl+1 or Ctrl+2 to switch pages, Ctrl+K to search and Enter to open. The original KDE menu remains available. The dock now receives separate launcher URLs.
- **System Information** plots CPU, RAM and root filesystem usage every two seconds. View network rates, swap, uptime and system details. Filter running processes by PID or name and sort by resident memory. Pause the charts, switch the window theme or export a resource snapshot.
- **Project Pulse** compares Normal and Quiet using a generated 32 MiB sample or local source folder. Run one mode, run both in sequence or stop a scan. Edit files between scans to review changes. View or export the most recent 50 complete runs for the current selection.

## Interpreting the numbers

The monitor reads /proc on Linux. CPU is the busy fraction across all logical CPUs, counting idle and I/O wait as idle. The first CPU and network samples need a second reading. RAM usage is total minus available. Network rates sum interfaces other than loopback and can include virtual adapters. Root usage in a live session may represent an overlay. RSS can count shared pages in several processes.

Pulse measures worker CPU time divided by elapsed time on **one core**. Short runs below 100 ms omit the percentage. On Linux the worker requests a transient systemd scope with a 25% CPU quota and verifies cpu.max. Windows uses approximate pauses. Both modes hash and compress the same input. Only matching fingerprints, input sizes and compressed sizes share a comparison. A partial scan preserves the last complete baseline.

Source files stay local. Pulse skips hidden paths, common build and dependency directories, symlinks and unsupported extensions. Files above 4 MiB trigger a partial result. The monitor reads short process names without command lines. JSON exports omit process lists, filenames, paths and file fingerprints. Session history clears on changing the target or exiting.

## Development

Debian uses python3-pyqt6. Windows previews accept PyQt6 or PySide6 Essentials with Python 3.12+. After installing a binding, open Preview-Windows.cmd. Linux readings and KDE actions require the live desktop. Use the Debian builder for the release.

```bash
xvfb-run -a /usr/bin/python3 -m unittest discover -s tests -v
node tests/layout.cjs
sh -n start.sh && sh -n image/first-login.sh
for tool in home info pulse workspace; do
    xvfb-run -a /usr/bin/python3 app/$tool.py --smoke --capture || exit 1
done
```

The build uses Debian live-build, KDE, Linux, systemd, Qt and Python. Review upstream licenses before redistribution. The live session has no disk installer. See [architecture decisions](DECISIONS.md) and the [roadmap](ROADMAP.md).
