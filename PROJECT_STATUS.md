# Current status • 18 December 2026

## 0.1.0 reference

The user built and booted a Debian 13 amd64 live image in BIOS mode on Wayland. Seven automated checks passed in the supplied screenshot. The test reported 32 MiB of identical work. Average single-core use was about 99% normally and 25% in quota mode. The Windows ISO digest matched the build output.

SHA-256 of the reference ISO:
e853e8b186b212781d3b7142678a3e1d026a88e4f8fb080a719546c12f64a591

The screenshots did not establish UEFI behavior, appearance, or persistence of user preferences across logouts.

## 0.2.0 desktop candidate

Source implementation and portable tests are available. The local Windows run passed 21 Python tests and the JavaScript panel simulation. The Qt window, actual Plasma layout, session splash, Debian build, ISO checks and VM boots still require Linux verification. The build script performs the Qt and shell checks before creating an image.
