# Phase 0 — Laptop audit and preparation

**Goal:** make sure the laptop can run the lab before downloading or installing anything.
**Date:** 2026-12-08 to 2026-12-11
**Where:** Windows 11 host (PowerShell, read-only checks)

## 1. Hardware and OS

```powershell
$os = Get-CimInstance Win32_OperatingSystem; $cpu = Get-CimInstance Win32_Processor
```

Output:

```
OS: Microsoft Windows 11 Home Single Language build 26300
CPU: AMD Ryzen 7 7435HS | cores 8 / threads 16 | VirtFirmware: True
RAM total GB: 15.8 | free GB: 6
```

- `VirtFirmware: True` means CPU virtualization (AMD-V) is already enabled in BIOS, so no BIOS change was needed.
- 16 GB RAM is enough, but the VMs and Wazuh cannot all run at full size together.

## 2. Disk

```
Name FreeGB UsedGB
C      24.9  422.5
```

Only about 25 GB was free, and the lab needs about 80 GB (ISO/images, two VM disks, Wazuh data, snapshots).
Fix: uninstalled games, then removed three old VMware VMs and their archives (about 41 GB, sent to the Recycle Bin).
After the cleanup: **119 GB free**.

## 3. Existing virtualization software

```
VirtualBox installed : False
Docker installed     : True   (Docker Desktop 29.10.1, WSL2 distro "docker-desktop")
Hypervisor present   : True   (Hyper-V / WSL2 active)
VMware Player 16.1.2 : installed (old, not used for this lab)
```

## Decisions

| Decision | Reason |
|---|---|
| Wazuh runs in **Docker Desktop** (single-node) | Docker is already installed. No extra guest OS, so it saves RAM and disk |
| Lab VMs run in **VirtualBox** | No vendor account needed. Host-Only networking is built in. VMware Workstation Pro was tried, but its download was blocked by vendor account screening |
| VMs stored in `C:\VMs` | Kept out of OneDrive (no syncing tens of GB) and out of the git repo |
| Kali stays off until Phase 4 | Saves RAM in the early phases |

## Result

Laptop inventory recorded and resource plan approved. Phase 0 done.
