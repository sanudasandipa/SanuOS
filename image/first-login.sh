#!/bin/sh
set -eu

# Apply the included wallpaper only once, so later user choices are preserved.
marker="${XDG_CONFIG_HOME:-$HOME/.config}/sanuos/.defaults-applied"
[ -e "$marker" ] && exit 0
/usr/bin/plasma-apply-wallpaperimage /usr/share/wallpapers/SanuOS/wallpaper.svg
mkdir -p "$(dirname "$marker")"
: > "$marker"
