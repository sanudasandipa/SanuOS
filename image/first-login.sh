#!/bin/sh
# Apply the desktop once per live user. Keep stock KDE controls as the fallback.
set -eu
base=${XDG_CONFIG_HOME:-"$HOME/.config"}
state="$base/sanuos"
mkdir -p "$state"
[ ! -f "$state/.defaults-applied" ] || exit 0
[ -f /etc/sanuos-release ] || exit 0
exec >>"$state/first-login.log" 2>&1

n=0
until /usr/bin/plasma-apply-wallpaperimage /usr/share/wallpapers/SanuOS/Afterglow.png; do
    n=$((n+1))
    [ "$n" -lt 12 ] || exit 1
    sleep 2
done
# Only retry the wallpaper on startup if Plasma was unavailable.
: > "$state/.defaults-applied"
/usr/bin/plasma-apply-colorscheme BreezeDark || echo "Check the Breeze color scheme"
if /usr/bin/gdbus call --session --timeout 15 --dest org.kde.plasmashell \
    --object-path /PlasmaShell --method org.kde.PlasmaShell.evaluateScript \
    "$(cat /opt/sanuos/layout.js)"; then
    : > "$state/.layout-sent"
else
    echo "Panel request failed. Open SanuOS Home from the KDE menu."
fi
