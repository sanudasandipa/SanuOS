# SanuOS 0.2.0 • Afterglow

A Debian 13 live desktop project for amd64, based on the SanuOS KDE 0.1.0 build. This is the **Phase 2 source kit**. Build and verify it on Linux before using it as a demo.

**Start with [NEXT_STEPS.md](NEXT_STEPS.md).** Keep the 0.1.0 ISO for comparison. The new archive extracts to its own directory, SanuOS-0.2.0.

## The desktop

- **SanuOS Home** is a Qt 6 application written in Python. Open it from the menu or dock. Search installed system applications by name, description or keyword. Arrow keys move the selection and Enter opens it. Ctrl+1 opens Applications, Ctrl+2 opens Quick settings, Ctrl+K focuses search, and Esc closes the window.
- **Quick settings** switches KDE between Breeze Dark and Breeze Light, restores either wallpaper, and opens KDE Display, Sound, Network and System Settings. Project Pulse and System Information retain their existing Tk interfaces.
- **Plasma layout** keeps the KDE menu and tray on top and moves the task manager into a centered bottom panel with pinned apps. It requests floating mode. KWin and the active theme determine visual effects. If the initial layout is unfamiliar, the script leaves it alone. Use the existing KDE launcher to find Home.
- **Afterglow** is the original generated mountain wallpaper. The Phase 1 vector wallpaper is also packaged. New icons use the existing SanuOS mark and distinct pulse and information symbols.
- **Session startup** uses a QML splash after Plasma starts. The SDDM and screen lock settings use the existing Breeze authentication screens. The live system may skip SDDM through auto-login. Firmware, GRUB and the early Plymouth boot animation stay unchanged.

## Try Home before building

In a graphical Debian 13 session open Konsole in this directory. The optional preview uses the builder's installed apps. Appearance buttons change the current account's settings. Use the headless test for a preview without changing settings.

```bash
sudo apt install python3-pyqt6 xvfb xauth
xvfb-run -a /usr/bin/python3 app/home.py --smoke --capture
```

Open sanuos-home.png to inspect the launcher's actual rendering. For an interactive preview in the graphical VM use `/usr/bin/python3 app/home.py`. Run only the build steps from SSH. Preview-Windows.cmd opens the older portable Project Pulse utility.

## How it works

| Source | Responsibility |
| --- | --- |
| start.sh and phase2.py | Builder setup, unit tests, panel model, headless launcher capture, image checks and reports |
| build.py | Debian live-build configuration, staging, checksum and input manifest |
| image/first-login.sh | Per-user setup, wallpaper retries and Plasma D-Bus request |
| image/layout.js | Native Plasma panel and widget placement |
| image/Splash.qml | KDE session splash |
| app/home_model.py | Desktop entry discovery, search and fixed control actions |
| app/home.py | Qt window and keyboard interaction |
| app/verify_live.py | Live boot, PyQt, Tk and resource quota checks |
| tests/ | Packaging, scanner, UI, launcher and layout model tests |

The search field only filters entries. It is never evaluated as a command. The app hands selected entries in /usr/share/applications to GIO. It ignores hidden or incompatible entries and skips user-defined shortcuts. Desktop settings use fixed commands without a shell. This build has no AI backend.

## Development

Run `python -B -m unittest discover -s tests -v` on Windows with Python 3.12+ and Tk. On Debian use `xvfb-run -a python3 -m unittest discover -s tests -v`. Run `node tests/layout.cjs` to simulate a single stock panel, a repeat invocation, no panel and an unsupported layout. Only an actual boot can prove Plasma behavior.

For future work see [CODEX-PHASE2.md](CODEX-PHASE2.md). The previous ISO is the rollback path. Keep it attached to a separate test VM or reattach it after shutting down the new VM. Changes made inside a live session disappear at reboot.

## References

- [KDE Plasma scripting API](https://develop.kde.org/docs/plasma/scripting/api/)
- [Debian Live Manual](https://live-team.pages.debian.net/live-manual/html/live-manual.en.html)
- [Debian live-build configuration](https://manpages.debian.org/trixie/live-build/lb_config.1.en.html)
- [Qt 6 Python bindings on Debian](https://packages.debian.org/trixie/python3-pyqt6)
- [systemd resource controls](https://manpages.debian.org/trixie/systemd/systemd.resource-control.5.en.html)

Credit Debian, the Linux kernel, KDE Plasma, Qt, PyQt and the programs packaged in the live system when presenting this project. Check the individual software licenses before distributing images.
