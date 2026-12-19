# Known issues and boundaries

- Task and note autosave is scoped to the current user. Save boards and source files separately on persistent storage before a live reboot.
- Portable imports add a new entry. They cannot merge boards or recover lost source files.
- Folder detection checks conventional marker filenames at the project root. The Windows preview supports Files and Pulse. KDE actions require the live session.
- Download retry applies to completed automatic Phase 4 builds. It cannot resume an interrupted ISO build. Retain earlier versions until you have verified this release.

- Confirm the dock fix on a fresh Plasma session. The simulation checks the JavaScript arguments. Existing customized layouts are left alone. Native KDE menus remain available.
- Windows preview has no Linux /proc counters or KDE control commands. On Linux missing counters show a dash or unavailable value. The live root disk chart can reflect an overlay.
- Quiet mode requires a delegated systemd user CPU controller. If the kernel limit cannot be verified the worker stops. Timed pauses on Windows are approximate.
- Linux PyQt6, SSH transfer and live ISO boot still need the Debian builder and test VM. The previous VM freeze has no confirmed cause.
- A failed build can leave a dist folder or a large /var/tmp/sanuos-* directory. Inspect logs and available space before retrying. Never delete an active work tree.
- This is a temporary live session. Save exports off the VM before rebooting. The release does not install to a physical disk.
