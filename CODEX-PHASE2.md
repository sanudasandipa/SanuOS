# Codex prompt • SanuOS Phase 2

Work in the extracted SanuOS-0.2.0 directory. Continue the existing desktop project. Read PROJECT_STATUS.md, TASKS.md, KNOWN_ISSUES.md, DECISIONS.md, NEXT_STEPS.md and the build and verification scripts first.

I have a working Debian 13 amd64 builder VM and a separate KDE test VM. Preserve SanuOS 0.1.0, both virtual disks, SSH settings and all source files. Do not reinstall Debian, change Windows settings, delete build trees, or overwrite the reference ISO. Use the ordinary Debian account. Never request passwords in chat.

My objective is to make Afterglow a polished, reliable KDE Plasma 6 desktop that I can demonstrate in a software engineering interview. Start with the current Qt Home app, mountain wallpaper, layout.js and Splash.qml. Check the native Qt launcher under Xvfb, run the Python suite and the Node layout test, examine the captured launcher, and fix any errors. Test a real BIOS boot followed by a separate UEFI boot when available. Check first login, wallpaper persistence across sign-out, dock alignment, task manager pins, system tray, both original apps, keyboard navigation, light and dark colors, 1024x768 and high DPI. Use the actual status and screenshots. Prefer small changes to tested components. Keep authentication and accessibility behavior in upstream KDE.

If you cannot reach the Linux VM, finish all local tests you can, then give me the exact Windows PowerShell or Debian command I need to run. Distinguish both terminals. Never mark a visual test as passed from package presence alone. Record outputs, fixes and limitations. Make a separate candidate for early boot branding after the session is stable. Defer AI and new background services until the desktop works.
