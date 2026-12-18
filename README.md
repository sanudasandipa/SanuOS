# SanuOS 0.1.0 / Developer Edition

SanuOS is a Debian 13 amd64 live-system project. Its initial desktop is KDE Plasma 6; original applications begin with Project Pulse and a read-only System Information view. Debian supplies the Linux kernel, Plasma desktop, login manager, and package base. SanuOS adds its build configuration, branding, and applications.

**Status.** Phase 1 is in progress. Application tests and build staging can run on Windows, but this repository does not contain a bootable ISO. The ISO must be built and booted in a disposable Debian 13 amd64 virtual machine. The Linux CPU quota and Plasma integration also require verification in that VM.

## 1. Try it on Windows

1. Extract the whole ZIP. Open the SanuOS folder.
2. With Python 3.12 or newer and Tk installed, double-click Preview-Windows.cmd. Alternatively, open a terminal here and run `python app/pulse.py`. There are no pip dependencies.
3. Select **Run normal**, then **Run quiet**. Both runs hash and compress the same 32 MiB of generated data. Look for **Same input**, then compare the two rows.
4. Select **Choose folder** and pick a small project you own. Run normal. Edit and save a source file in your editor, then run again. The report lists added, edited and removed files relative to the last full scan. If the input changes, the previous timing comparison clears.
5. For a repeatable demo, create a new folder containing just hello.py. Add a second file, edit the first and scan again. Delete the second test file yourself and rescan.

The tool reads local files and keeps results in memory. It does not execute the scanned project or create a compressed archive. Choose a trusted local folder. Closing the app forgets the baseline. An active scan may finish in the background if the window closes.

### Read the numbers

- Wall time includes waiting. CPU time measures how much processor time the worker used. Both exclude app startup and the launch of the worker.
- Average use of one core equals 100 times CPU time divided by wall time. Measurements below 0.1 seconds are too short for a useful comparison. Use the sample for timing.
- Windows quiet mode adds pauses to aim for 25% of a core. Windows is a preview. For Linux, the app starts a temporary systemd user scope and requests a CPU quota. The worker checks its own cgroup v2 cpu.max before scanning. If verification fails, it stops. This only limits the worker, leaving the rest of the desktop alone.
- The scanner hashes each file with SHA-256 and hashes the sorted mapping of names to hashes. It compresses each file separately to measure compressed size. The fingerprint is a change indicator, not a security guarantee.
- See SOURCE and SKIP in app/worker.py for the exact extensions and exclusions. Hidden entries, directory links, dependency folders and unsupported types are excluded. Source files over 4 MiB and access errors trigger a partial report. The subprocess has a 120-second timeout. A scan is not an atomic snapshot, so avoid editing during a scan.

## 2. Understand the OS

| Layer | Responsibility | Where to work |
| --- | --- | --- |
| Debian and Linux | Kernel, hardware support and package updates | Keep the upstream kernel for version 1 |
| KDE Plasma 6 and SDDM | Desktop session and login | image/packages.txt |
| Live image | Boot parameters, packages, file placement and checksum | build.py |
| Desktop integration | Menu entry and automatic launch | image/pulse.desktop |
| Resource control | Worker launch and quota verification | app/runner.py and app/worker.py |
| App | Window, background thread, comparison and results | app/pulse.py |
| Quality | Unit tests, UI test and a GitHub Actions template | tests/ and .github/workflows/ |

The live session uses English, a US keyboard and the Asia/Colombo time zone. The package list includes Python, Git, Node.js, npm, a C/C++ build toolchain and Noto fonts. The image targets virtual machines. It does not install to a hard drive. Files saved in a live session generally disappear at shutdown. Debian 13 includes KDE Plasma 6.3; the exact packages come from its signed Debian repositories.

## 3. Build the first ISO

Use a disposable **Debian 13 amd64 virtual machine** with internet access. Keep your normal Windows installation. As a starting point allow 2 virtual CPUs, 4 GB RAM and 40 GB free disk for the builder. These are planning estimates. Use the Linux filesystem in the VM for builds. No nested virtualization is required if you boot the final ISO in a separate VM on Windows.

1. Get Debian 13 amd64 installation media from [Debian](https://www.debian.org/releases/trixie/debian-installer/). Create a VM in a hypervisor such as VirtualBox, install Debian into its new virtual disk and use an account with sudo access.
2. Copy the extracted SanuOS folder to the Debian home directory. Open a terminal in that folder. Review build.py and the package list before running it with administrator privileges.
3. Run the following commands inside Debian.

```bash
sudo apt update
sudo apt install live-build debootstrap xorriso squashfs-tools python3 python3-tk xvfb xauth
xvfb-run -a python3 -m unittest discover -s tests -v
sudo python3 build.py
```

The builder creates a fresh directory under /var/tmp on each attempt. It configures live-build, copies the app and session settings into the image tree and runs lb build. The final lines print the ISO path and SHA-256 digest. The build uses current Debian repositories, so builds on different dates can differ. Keep the successful ISO and SHA256SUMS together. Check them from their directory with `sha256sum -c SHA256SUMS`. Repeated builds use additional disk space. Revert the disposable builder VM to a snapshot after saving what you need.

If the build fails, keep the first error from lb build and check free space, the Debian version, network connectivity and package availability. Do not write any image to your physical system disk.

## 4. Boot and verify

1. Copy the ISO to Windows. Create a second 64-bit Linux VM with 2 CPUs and 4 GB RAM. It needs no hard disk. Attach the ISO as its virtual optical disc and choose Live at boot.
2. Check that KDE Plasma opens and both SanuOS applications appear in the launcher. Start Project Pulse and System Information from the launcher; the latter reads the running kernel, memory and filesystem interfaces.
3. Run both sample modes. Confirm the same fingerprint and check that the quiet report says **quota**. For a direct test inside the desktop session, run the command below as the regular user.

```bash
systemd-run --user --scope -p CPUQuota=25% -- python3 /opt/sanuos/worker.py --mode quota
```

4. If the quota fails, check `systemctl --user status`, `cat /sys/fs/cgroup/cgroup.controllers` and `cat /proc/self/cgroup`. Confirm that a user session manager is running and that the cpu controller is available. Normal mode can run independently.
5. Change one source file between scans. Confirm that exactly one edit is reported. Reboot the test VM and verify a clean session.

## 5. Make this project your own

- **First contribution.** Add one extension to SOURCE, write a test for it and explain how the fingerprint changes. Run `python -m unittest discover -s tests -v` on Windows.
- **Personal desktop.** Change the app name, colors, package list and Plasma shortcuts. Add an original wallpaper. Keep Debian attribution visible.
- **Systems engineering.** Add a third CPU profile, display throttling statistics from the worker's cpu.stat file and handle missing controllers. Compare five runs per mode using the median wall time and core use.
- **Release engineering.** Package the app as a .deb, test an upgrade and rollback, and automate boot checks in a throwaway VM. The included CI workflow runs app tests only.
- **Optional research extension.** Add Sinhala interface strings and a language selector. Have a Sinhala speaker test font rendering in the live session.

For interviews, record a 90-second demo. Show the VM boot, run both modes, explain the cost of leaving more CPU time available, then show a file edit. Include your measured results and the VM specifications in your GitHub README. Describe your work as a customized Debian distribution and a resource-aware desktop application. Credit Debian, Linux and Xfce. Only claim features that you have built and verified.

### Official references

- [Debian Live Manual](https://live-team.pages.debian.net/live-manual/html/live-manual.en.html)
- [Debian 13 live-build options](https://manpages.debian.org/trixie/live-build/lb_config.1.en.html)
- [systemd-run](https://manpages.debian.org/trixie/systemd/systemd-run.1.en.html)
- [CPU quotas and control groups](https://manpages.debian.org/trixie/systemd/systemd.resource-control.5.en.html)
