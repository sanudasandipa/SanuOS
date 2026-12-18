#!/bin/sh
# Run from the fresh Phase 2 folder on the Debian builder.
set -eu
cd "$(dirname "$0")"
if [ "$(id -u)" -eq 0 ]; then
    echo "Run bash start.sh as your normal Debian user."
    exit 1
fi
if [ ! -f /etc/debian_version ] || [ "$(dpkg --print-architecture)" != amd64 ] ||
   ! grep -q '^13\.' /etc/debian_version; then
    echo "This build requires the Debian 13 amd64 builder VM."
    exit 1
fi
if [ -e dist ]; then
    echo "A build folder exists. Keep it and use a new extraction directory."
    exit 1
fi
df -h . /var/tmp
if [ "$(df -Pk /var/tmp | awk 'END {print $4}')" -lt 20971520 ]; then
    echo "Less than 20 GiB free for the build. This is a planning estimate."
    printf 'Continue anyway? [y/N] '
    read -r answer
    case "$answer" in y|Y) ;; *) exit 1 ;; esac
fi
sudo apt-get update
sudo apt-get install -y live-build debootstrap xorriso squashfs-tools python3 python3-tk python3-pyqt6 xvfb xauth nodejs
exec /usr/bin/python3 phase2.py
