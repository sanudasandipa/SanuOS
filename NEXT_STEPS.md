# Build and test SanuOS 0.2.0

## 1. Transfer from Windows

Keep the 0.1.0 ISO. Shut down the live test VM and start the Debian builder VM. Use the Debian system that previously answered as vboxuser at 127.0.0.1 port 2222. The steps below assume that forwarding and SSH already work. Keep the ZIP in Downloads with its original name.

Open a **new Windows PowerShell** window. Your prompt should begin with PS. Run each command separately and enter the Debian password when asked.

```powershell
scp -P 2222 "$HOME\Downloads\SanuOS-Phase2.zip" vboxuser@127.0.0.1:/home/vboxuser/
ssh -p 2222 vboxuser@127.0.0.1
```

If you see a changed host key, verify the VM's fingerprint in its own Konsole before accepting any new key. Never send your password in chat.

## 2. Build in Debian

The prompt should now show vboxuser. This kit extracts into a new folder. If that folder already exists, extract in another empty directory to keep your earlier files.

```bash
cd ~
unzip SanuOS-Phase2.zip
cd ~/SanuOS-0.2.0
bash start.sh
```

If you already have tmux, you can substitute `tmux new -s sanu02 'bash start.sh; exec bash'` for the final command. Use `tmux attach -t sanu02` after an SSH disconnect. Powering off the builder stops the build.

The setup script prints free space, installs build tools using apt and runs phase2.py as your user. The Qt test saves sanuos-home.png before the ISO build. The image uses zstd level 5 for compression. The previous freeze had no confirmed cause. Keep the VM running. Look for “ISO structure checked” before copying the image. Save phase2-*.log and phase2-report-*.json if something fails.

## 3. Copy and check the output

While the builder stays on, use a **second Windows PowerShell** window. The following commands copy the ISO and its metadata into a new folder. Stop if the transfer fails.

```powershell
$target = Join-Path $HOME 'Downloads\SanuOS-0.2.0'
New-Item -ItemType Directory -Path $target -ErrorAction Stop
Set-Location $target
scp -P 2222 "vboxuser@127.0.0.1:/home/vboxuser/SanuOS-0.2.0/dist/*" .
if ($LASTEXITCODE -ne 0) { throw "Copy failed" }
$expected = ((Get-Content .\SHA256SUMS -First 1) -split '\s+')[0]
$actual = (Get-FileHash .\SanuOS-Developer-0.2.0-amd64.iso -Algorithm SHA256).Hash
if ($actual -ne $expected) { throw "Checksum mismatch" }
Write-Output 'ISO checksum matches'
```

## 4. Boot and inspect

After a successful copy, shut down the builder normally. On the powered-off test VM, go to Storage, select the optical drive and choose SanuOS-Developer-0.2.0-amd64.iso. Start the live session with BIOS first. Use 4 GiB RAM, two CPUs and VMSVGA as a starting point. Never attach a physical drive. Retest UEFI separately when ready.

Inside the new desktop's **Konsole** run the following.

```bash
cat /etc/sanuos-release
python3 /opt/sanuos/verify_live.py
cat ~/.config/sanuos/first-login.log
```

Expect version 0.2.0. Save the results outside the live session. The layout request flag shows D-Bus delivery only. Use the visual checklist in TASKS.md. If the dock is missing, look up SanuOS Home from the standard Plasma menu. Capture a screenshot of the desktop and the first-login log. Keep the working Phase 1 image until the new checks pass.
