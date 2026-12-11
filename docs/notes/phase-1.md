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

## Open items

- [ ] Static IP for Kali on eth1 (the DHCP lease can change the address)
- [ ] SSH on Kali, key-only login (the default password is kept, so password login over SSH will be disabled)
- [ ] Ubuntu Server 24.04 VM
- [ ] Topology diagram from the real addresses
