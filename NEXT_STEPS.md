# Next steps

## Immediate Phase 1 work

1. On an isolated Debian 13 amd64 virtual machine with internet access and adequate free space, copy this project and install `live-build`, `debootstrap`, `xorriso`, and `squashfs-tools`.
2. Run `python3 -m unittest discover -s tests -v`; fix any failures before invoking the privileged image build.
3. Review the image package list and `build.py`, then run `sudo python3 build.py` in the disposable VM.
4. Preserve the build log, output checksum, package/build manifest and ISO; validate the digest with `sha256sum -c`.
5. Attach the ISO to a separate disposable VM and record boot mode, memory/CPU allocation, successful Plasma login, both app launches, and the CPU-quota result.
6. Only then mark Phase 1 Verified; implement wallpaper/default-launcher provisioning if the Plasma boot check shows those settings are not applied.

## Learning note

`live-build` builds an image in stages: it creates a Debian root filesystem, installs packages into it, adds SanuOS files, then creates bootable media. An ISO is a filesystem image, not a running OS. A VM boot is the end-to-end test that proves the bootloader can start the kernel and that the kernel can mount the live filesystem and start the desktop.
