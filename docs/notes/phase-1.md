# Phase 1 — Virtual lab and network

**Goal:** VMs running and able to talk to each other on an isolated lab network.
**Status:** in progress (Kali done, Ubuntu next)

## 1. VirtualBox install

Source: download.virtualbox.org (official). Latest stable at install time: **7.2.22**.

Checksum and signature checked before installing:

```
size MB: 169.9
MATCH: True     (SHA256 = afd0ff1656cbe04ed88ce619594ae021419d97cce89fa9bdc443e9a963f1713f, from the official SHA256SUMS)
signature: Valid / CN="Oracle America, Inc."
```

Silent install:

```powershell
Start-Process VirtualBox-7.2.22-175245-Win.exe -ArgumentList "--silent","--ignore-reboot" -Verb RunAs -Wait
# installer exit code: 0
```

Verification:

```
VBoxManage version : 7.2.22r175245
Host-Only adapter  : VirtualBox Host-Only Ethernet Adapter, 192.168.56.1 / 255.255.255.0, Up
Default VM folder  : C:\VMs
```

## 2. Kali Linux VM

Image: `kali-linux-2026.3-vmware-amd64.7z` from cdimage.kali.org (official), 3,876,027,244 bytes.

```
actual:   f7a008dfc78de660f8e98b8cbbf94c36688e5441bf53d6c32643f0573177a096
expected: f7a008dfc78de660f8e98b8cbbf94c36688e5441bf53d6c32643f0573177a096
MATCH: True
```

The pre-built VMware image was reused in VirtualBox by attaching its `.vmdk` disk, so no second download was needed.
Extracted with the `tar` (bsdtar) built into Windows: 15.5 GB.

```powershell
VBoxManage createvm --name kali --ostype Debian_64 --basefolder C:\VMs --register
VBoxManage modifyvm kali --memory 2048 --cpus 2 --vram 128 --graphicscontroller vmsvga --firmware bios
VBoxManage storagectl kali --name SATA --add sata --controller IntelAhci
VBoxManage storageattach kali --storagectl SATA --port 0 --device 0 --type hdd --medium <kali>.vmdk
VBoxManage modifyvm kali --nic1 nat --nic2 hostonly --hostonlyadapter2 "VirtualBox Host-Only Ethernet Adapter" --nic-promisc2 deny
VBoxManage snapshot kali take "00-clean-import"
```

| Setting | Value | Why |
|---|---|---|
| RAM / CPU | 2 GB / 2 | enough for an attacker box, saves host RAM |
| NIC 1 | NAT | internet for `apt` updates |
| NIC 2 | Host-Only | isolated lab network `192.168.56.0/24` |
| Snapshot | `00-clean-import` | rollback point before the first boot |

### Troubleshooting: "same UUID as an existing virtual machine"

- **Symptom:** VirtualBox showed "Can't open machine… same UUID as an existing virtual machine".
- **Cause:** the VM was opened again through *Add*, but it was already registered.
- **Check:** `VBoxManage list vms` showed `"kali" {f085a5f5-…}` with state `poweroff`.
- **Fix:** none needed. Start the VM from the list on the left instead of *Add*.

### First boot result

![Kali ip a](../screenshots/phase1-kali-ip-a-first-boot.png)

| Interface | Address | Network |
|---|---|---|
| eth0 | 10.0.2.15/24 | NAT (internet) |
| eth1 | 192.168.56.101/24 (DHCP) | Host-Only (lab) |

Connectivity from the Windows host:

```
ping 192.168.56.101 → Reply from 192.168.56.101: time<1ms TTL=64, 0% loss
TCP 22 (SSH)        → TcpTestSucceeded : False   (SSH not enabled yet)
```

## 3. SSH into Kali with key-only login

The host manages the VMs over SSH. Copy-paste between Windows and the VM does not work yet, so commands were typed into the VM console from the host with `VBoxManage controlvm kali keyboardputstring`.

**Key pair (on the Windows host):** a dedicated lab key, so no personal key is reused.

```
ssh-keygen -t ed25519 -C "sentinelops-lab" -f %USERPROFILE%\.ssh\sentinelops_ed25519
fingerprint: SHA256:+aKuMSUdvIprRqsTyWPZZtjrULoGiTtwGp3ed2erp4I sentinelops-lab (ED25519)
```

Shortcut in `~/.ssh/config`: `Host kali` → `192.168.56.101`, user `kali`, that key only.
Trade-off: the key has no passphrase, so it can be used unattended. That is acceptable only because the lab is isolated.

**On Kali:**

```bash
sudo systemctl enable --now ssh                          # start sshd now and at every boot
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub         # Kali's host fingerprint
# 256 SHA256:C3diz5JlgRbjoPKMzQSq9yVVmIzdGLtQ5YSiLnUfSsE root@kali (ED25519)
mkdir -p ~/.ssh && chmod 700 ~/.ssh && echo '<public key>' >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys
printf 'PasswordAuthentication no\nPermitRootLogin no\n' | sudo tee /etc/ssh/sshd_config.d/10-sentinelops.conf
sudo sshd -t && sudo systemctl restart ssh               # validate the config before restarting
```

![Kali SSH setup](../screenshots/phase1-kali-ssh-setup.png)

**Host key check (man-in-the-middle protection):** the fingerprint the Windows client received matched the one read on the Kali console before the host was trusted.

```
debug1: Server host key: ssh-ed25519 SHA256:C3diz5JlgRbjoPKMzQSq9yVVmIzdGLtQ5YSiLnUfSsE   ← same as on Kali
Authenticated to 192.168.56.101 ([192.168.56.101]:22) using "publickey".
```

**Verification from Windows:**

```
1) key login            → OK as kali@kali
2) password-only login  → kali@192.168.56.101: Permission denied (publickey).
```

The default `kali` password is kept for the local console only. Over the network, only the lab key gets in.

### Troubleshooting: `ssh-keyscan` returned nothing

- **Symptom:** `ssh-keyscan` printed `choose_kex: unsupported KEX method sntrup761x25519-sha512@openssh.com`.
- **Cause:** the Windows `ssh-keyscan` (OpenSSH 9.5) does not negotiate with Kali's OpenSSH 10.4 the way the full client does.
- **Fix:** read the host key from `ssh -v` instead, where the client negotiated `curve25519-sha256` fine.

## 4. Static IP for Kali

DHCP gave Kali `192.168.56.101` with a 10-minute lease, so the address could change. Detection rules and Active Response need fixed addresses.

IP plan for the lab network (outside VirtualBox's DHCP pool, which starts at `.100`):

| Host | Address |
|---|---|
| Windows host (Wazuh in Docker) | 192.168.56.1 |
| Ubuntu Server (target) | 192.168.56.10 |
| Kali (attacker) | 192.168.56.20 |

```bash
sudo nmcli con mod 'Wired connection 2' ipv4.method manual ipv4.addresses 192.168.56.20/24 ipv4.never-default yes
sudo nmcli con up 'Wired connection 2'
```

`ipv4.never-default yes` keeps the default route (internet) on the NAT interface, so the lab interface never becomes a path out.

![Kali static IP](../screenshots/phase1-kali-static-ip.png)

Verification from Windows:

```
Server host key: ssh-ed25519 SHA256:C3diz5JlgRbjoPKMzQSq9yVVmIzdGLtQ5YSiLnUfSsE   ← same host, new address
eth1   UP   192.168.56.20/24
default via 10.0.2.2 dev eth0                                                    ← internet still via NAT
ping 192.168.56.20 → time<1ms TTL=64, 0% loss
```

### Troubleshooting: terminal stuck at `dquote>`

- **Symptom:** the typed command left the Kali shell waiting at `dquote>`.
- **Cause:** Windows PowerShell 5.1 drops embedded double quotes when it passes an argument to a native program (`VBoxManage`), so the shell got an unclosed `"`.
- **Fix:** cancel with Ctrl+C, then resend using single quotes only.

## 5. Ubuntu Server VM (monitored target)

Source: `ubuntu-24.04.5-live-server-amd64.iso`, SHA256 `97f3d7ff…fae0fd8`, matches the official `SHA256SUMS`.

| Setting | Value |
|---|---|
| Name / hostname | `ubuntu` / `ubuntu-target` |
| OS type | Ubuntu_64, BIOS |
| RAM / CPU | 2 GB / 2 (3 GB only during install, see below) |
| Disk | 25 GB VDI, dynamic |
| NIC 1 | NAT (internet, updates) |
| NIC 2 | Host-Only `192.168.56.0/24`, promiscuous **allow-all** (Suricata will sniff this interface) |
| User | `socadmin`, SSH key only, passwordless sudo |

Installed with `VBoxManage unattended install`. Before boot, the generated autoinstall `user-data` was extended with:

- `ssh: install-server: true, allow-pw: false` + the lab public key in `authorized-keys`
- `network:` `enp0s3` DHCP (NAT), `enp0s8` static `192.168.56.10/24` (no gateway)
- `timezone: Asia/Jakarta`
- a late-command that puts `socadmin ALL=(ALL) NOPASSWD:ALL` in `/etc/sudoers.d/90-socadmin`

### Troubleshooting: installer hung at "Loading essential drivers"

![Ubuntu installer hang](../screenshots/phase1-ubuntu-install-hang.png)

- **Symptom:** the console stayed on `Begin: Loading essential drivers ...` for ~2 hours.
- **How we knew it was stuck, not slow:** `ubuntu.vdi` stayed at 2 MB, so nothing was ever written to disk.
- **Cause:** VirtualBox runs on top of Hyper-V here (`HM: Attempting fall back to NEM` in `VBox.log`, because Docker/WSL2 owns AMD-V). With only 2 GB RAM the 24.04 live installer did not get past the initramfs.
- **Fix:** power off, raise RAM to 3 GB for the install, boot again. After install RAM went back to 2 GB.
- **Second gotcha:** port 22 on `.10` opened after 30 s, but that was the *live installer* (it already applies the network config). Real "done" signal = key login as `socadmin` succeeds.

### Result

![Ubuntu installed](../screenshots/phase1-ubuntu-installed.png)

```
$ ssh ubuntu
socadmin@ubuntu-target
enp0s3  UP  10.0.2.15/24          ← NAT
enp0s8  UP  192.168.56.10/24      ← lab
default via 10.0.2.2 dev enp0s3   ← internet only via NAT
sudo -n true → OK (NOPASSWD)
Ubuntu 24.04.5 LTS, / 25G (12% used)

$ ssh -o PubkeyAuthentication=no socadmin@192.168.56.10
Permission denied (publickey).    ← password login refused

$ ping 192.168.56.20  (from Ubuntu to Kali)
2 packets transmitted, 2 received, 0% packet loss
```

Host key `SHA256:DmGY51dNrm5Cz93/HqzbOgX8rqwzV9AhDumHMQggii0` (ED25519). Accepted on first use: the console had already cleared cloud-init's fingerprint print, and the host-only network has no other machines on it.

Hardening, same as Kali: `/etc/ssh/sshd_config.d/10-sentinelops.conf` with `PasswordAuthentication no` and `PermitRootLogin no` (default was `without-password`). Checked with `sshd -t` before the restart.

Cleanup: the temporary password file and the `Unattended-*` files (which held the password) were deleted, and the installer DVD was detached. Snapshot `00-clean-install` taken.

## Open items

- [x] Static IP for Kali on eth1
- [x] SSH on Kali, key-only login
- [x] Ubuntu Server 24.04 VM
- [x] Topology diagram from the real addresses — see [topology.md](../architecture/topology.md)
