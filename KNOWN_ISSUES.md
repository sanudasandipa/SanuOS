# Known issues

- The desktop has not yet booted as 0.2.0. A successful package test cannot establish working Plasma widgets.
- The layout script assumes a single bottom panel with Plasma's icons-only task manager. Other layouts retain existing panels. Floating style, blur, icon rendering and dialog placement are controlled by Plasma and KWin.
- SDDM may be skipped by the Debian Live automatic login. The animated splash runs during KDE startup. Early kernel boot branding remains future work.
- Project Pulse and System Information still use Tk. Their window interiors do not automatically follow the Qt color scheme.
- Home searches system-wide desktop files only. Quick settings delegates hardware controls to KDE. There is no AI assistant yet.
- The live session is temporary. Copy important files to the host before powering down.
- A failed build may leave a dist folder and /var/tmp/sanuos-* work tree. Preserve the logs and review the exact work directory before clearing any data.
