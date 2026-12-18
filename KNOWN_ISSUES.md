# Known issues and blockers

- The ISO has not been built or booted. Windows in this workspace has no WSL distribution, Linux `live-build`, or QEMU executable.
- The full automated suite did not finish in the initial attempt. The command was interrupted before results for every test were collected. No test-suite pass is claimed.
- Hardware/RAM/storage inspection via Windows WMI was denied by the environment; those figures remain unknown.
- `build.py` currently requires root on Debian 13 amd64 and writes the output in its temporary build directory. Reproducible artifact naming, checksum/report staging, and strong dependency checks need further work before claiming the build pipeline is complete.
- Plasma startup, custom wallpaper application, launcher behavior, SDDM behavior, language/font rendering, BIOS/UEFI boot, and cgroup delegation have not been verified in a VM.
- System Information and Project Pulse use Tk, not Qt/QML. Control Center integration is not implemented.
- `git init` created repository metadata, but the sandbox and workspace have different Windows SIDs. Git refuses normal inspection due to dubious ownership. After initialization, the command execution service returned a setup-refresh error for even simple commands; no global Git safety configuration was changed.
