# Build SanuOS 0.3.0 on your Debian VM

Keep the 0.2.0 ISO and both virtual disks. Use the existing Debian builder with its SSH forwarding on port 2222. Shut down the separate live test VM while building. Keep the builder and Windows awake during compression.

## Easiest method on Windows

1. Extract SanuOS-Phase3.zip into a new folder. Open SanuOS-0.3.0.
2. Start the Debian builder in VirtualBox and wait for login. Check the builder has space for another build. The script warns below 20 GiB free in /var/tmp.
3. Double-click **Build-Windows.cmd**. It uses Windows Python 3.12+, ssh and scp. You can also open PowerShell in the extracted directory and run `python transfer.py`.
4. Enter the Debian vboxuser password locally when prompted by scp, ssh or sudo. Password input is invisible. If SSH reports a changed key, stop and verify the intended VM and its fingerprint in its console before changing any saved key.
5. Wait for the ISO checksum confirmation. The helper prints the full path in a new timestamped folder under Downloads. The Debian folder uses the same name. Retain the phase3 log, report and three Qt screenshots there.

The helper uploads only build sources to the local VM. On Debian it extracts a fresh folder, runs start.sh, installs build dependencies via apt, runs tests and builds the ISO. It downloads dist and verifies the checksum, size and manifest. A disconnection can interrupt the build. If only the download failed, use the existing timestamped directory to copy dist again. Each new run creates a fresh folder. Avoid repeated full builds when space is low.

## Manual alternative

If you prefer tmux or cannot use the helper, place the original ZIP in Downloads. Use **Windows PowerShell**.

```powershell
scp -P 2222 "$HOME\Downloads\SanuOS-Phase3.zip" vboxuser@127.0.0.1:/home/vboxuser/
ssh -p 2222 vboxuser@127.0.0.1
```

Use the **Debian builder shell** after login. Run the following once in a fresh directory.

```bash
cd ~
mkdir sanu03-build && cd sanu03-build && unzip -q ~/SanuOS-Phase3.zip && cd SanuOS-0.3.0 && bash start.sh
```

If tmux is installed, you can start `tmux new -s sanu03` before running the build and reconnect with `tmux attach -t sanu03`. Look for “ISO structure checked”. Keep the VM running. Use a second **Windows PowerShell** window.

```powershell
$target = Join-Path $HOME 'Downloads\SanuOS-0.3.0'
New-Item -ItemType Directory -Path $target -ErrorAction Stop
Set-Location $target
scp -P 2222 "vboxuser@127.0.0.1:/home/vboxuser/sanu03-build/SanuOS-0.3.0/dist/*" .
if ($LASTEXITCODE -ne 0) { throw "Copy failed" }
$expected = ((Get-Content .\SHA256SUMS -First 1) -split '\s+')[0]
$actual = (Get-FileHash .\SanuOS-Developer-0.3.0-amd64.iso -Algorithm SHA256).Hash
if ($actual -ne $expected) { throw "Checksum mismatch" }
Write-Output 'ISO checksum matches'
```

## Live test

After a verified copy, shut down the Debian builder normally. In VirtualBox select the powered-off **SanuOS-Test** VM, then Settings → Storage → Optical drive. Attach SanuOS-Developer-0.3.0-amd64.iso. Keep your existing BIOS settings for the first boot. Use a separate UEFI test when ready.

In **Konsole inside SanuOS-Test** run the commands below.

```bash
cat /etc/sanuos-release
python3 /opt/sanuos/verify_live.py
cat ~/.config/sanuos/first-login.log
```

Check every boolean, then follow TASKS.md. Capture screenshots or save reports outside the temporary session before power-off.

## Update your Git checkout separately

The optional SanuOS-Phase3.patch targets Phase 2 commit 631fa2b. Keep the patch outside the repository. From a clean checkout in Windows PowerShell, assuming the patch is in Downloads, run the following.

```powershell
Set-Location D:\Projects\SanuOS
git status --short
if (git status --porcelain) { throw 'Save your current changes first' }
git apply --check "$HOME\Downloads\SanuOS-Phase3.patch"
if ($LASTEXITCODE -ne 0) { throw 'Patch does not match. Keep your current checkout.' }
git apply "$HOME\Downloads\SanuOS-Phase3.patch"
git status --short
```

Review changes in VS Code before committing. Exclude ISOs, local logs and generated captures.
