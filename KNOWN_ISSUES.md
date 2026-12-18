# Known issues and boundaries

- Confirm the dock fix on a fresh Plasma session. The simulation checks the JavaScript arguments. Existing customized layouts are left alone. Native KDE menus remain available.
- Windows preview has no Linux /proc counters or KDE control commands. On Linux missing counters show a dash or unavailable value. The live root disk chart can reflect an overlay.
- Quiet mode requires a delegated systemd user CPU controller. If the kernel limit cannot be verified the worker stops. Timed pauses on Windows are approximate.
- Linux PyQt6, SSH transfer and live ISO boot still need the Debian builder and test VM. The previous VM freeze has no confirmed cause.
- A failed build can leave a dist folder or a large /var/tmp/sanuos-* directory. Inspect logs and available space before retrying. Never delete an active work tree.
- This is a temporary live session. Save exports off the VM before rebooting. The release does not install to a physical disk.
