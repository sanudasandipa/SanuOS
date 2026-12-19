# Build SanuOS 0.4.0 on your Debian VM

Keep the 0.3.0 ISO and both virtual disks. Use the existing Debian builder with its SSH forwarding on port 2222. Shut down the separate live test VM while building. Keep the builder and Windows awake during compression.

## Easiest method on Windows

1. Extract SanuOS-Phase4.zip into a new folder. Open SanuOS-0.4.0.
2. Start the Debian builder in VirtualBox and wait for login. Check the builder has space for another build. The script warns below 20 GiB free in /var/tmp.
3. Double-click **Build-Windows.cmd**. It uses Windows Python 3.12+, ssh and scp. You can also open PowerShell in the extracted directory and run `python transfer.py`.
4. Enter the Debian vboxuser password locally when prompted by scp, ssh or sudo. Password input is invisible. If SSH reports a changed key, stop and verify the intended VM and its fingerprint in its console before changing any saved key.
5. Wait for the ISO checksum confirmation. The helper prints the full path in a new timestamped folder under Downloads. The Debian folder uses the same name. Retain the phase4 log, report and four Qt screenshots there.

The helper uploads only build sources to the local VM. On Debian it extracts a fresh folder, runs start.sh, installs build dependencies via apt, runs tests and builds the ISO. It downloads dist and verifies the checksum, size and manifest. A disconnection can interrupt the build. If only the download failed, double-click Retry-Download.cmd and enter the 14-digit build ID printed at the end of the Debian folder name. This runs only the download and checksum check. The builder must still be running. Each new run creates a fresh folder. Avoid repeated full builds when space is low.

## Manual alternative

If you prefer tmux or cannot use the helper, place the original ZIP in Downloads. Use **Windows PowerShell**.

```powershell
scp -P 2222 "$HOME\Downloads\SanuOS-Phase4.zip" vboxuser@127.0.0.1:/home/vboxuser/
ssh -p 2222 vboxuser@127.0.0.1
```

Use the **Debian builder shell** after login. Run the following once in a fresh directory.

```bash
cd ~
mkdir sanu04-build && cd sanu04-build && unzip -q ~/SanuOS-Phase4.zip && cd SanuOS-0.4.0 && bash start.sh
```

If tmux is installed, you can start `tmux new -s sanu04` before running the build and reconnect with `tmux attach -t sanu04`. Look for “ISO structure checked”. Keep the VM running. Use a second **Windows PowerShell** window.

```powershell
$target = Join-Path $HOME 'Downloads\SanuOS-0.4.0'
New-Item -ItemType Directory -Path $target -ErrorAction Stop
Set-Location $target
scp -P 2222 "vboxuser@127.0.0.1:/home/vboxuser/sanu04-build/SanuOS-0.4.0/dist/*" .
if ($LASTEXITCODE -ne 0) { throw "Copy failed" }
$expected = ((Get-Content .\SHA256SUMS -First 1) -split '\s+')[0]
$actual = (Get-FileHash .\SanuOS-Developer-0.4.0-amd64.iso -Algorithm SHA256).Hash
if ($actual -ne $expected) { throw "Checksum mismatch" }
Write-Output 'ISO checksum matches'
```

## Live test

After a verified copy, shut down the Debian builder normally. In VirtualBox select the powered-off **SanuOS-Test** VM, then Settings → Storage → Optical drive. Attach SanuOS-Developer-0.4.0-amd64.iso. Keep your existing BIOS settings for the first boot. Use a separate UEFI test when ready.

In **Konsole inside SanuOS-Test** run the commands below.

```bash
cat /etc/sanuos-release
python3 /opt/sanuos/verify_live.py
cat ~/.config/sanuos/first-login.log
```

Check every boolean, then follow TASKS.md. Test a new Python workspace and confirm Pulse opens the selected project folder. Capture screenshots or save reports outside the temporary session before power-off.

## Update your Git checkout separately

The optional SanuOS-Phase4.patch targets Phase 3 commit 7980135. Keep the patch outside the repository. From a clean checkout in Windows PowerShell, assuming the patch is in Downloads, run the following.

```powershell
Set-Location D:\Projects\SanuOS
git status --short
if (git status --porcelain) { throw 'Save your current changes first' }
git apply --check "$HOME\Downloads\SanuOS-Phase4.patch"
if ($LASTEXITCODE -ne 0) { throw 'Patch does not match. Keep your current checkout.' }
git apply "$HOME\Downloads\SanuOS-Phase4.patch"
git status --short
```

Review changes in VS Code before committing. Exclude ISOs, local logs and generated captures.
