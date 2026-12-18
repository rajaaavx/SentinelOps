# Teardown and disk cleanup

The lab was removed after Phase 8 to free disk space. This records what was deleted and how the Docker disk was shrunk, so it can be repeated.

## Removed

| Item | Size | Command |
|---|---|---|
| Kali and Ubuntu VMs (disks, snapshots) | 22.6 GB | `VBoxManage unregistervm <vm> --delete` |
| ISO / image / installer downloads | 7.6 GB | deleted folder |
| Wazuh containers, volumes, images | ~7 GB inside Docker | `docker compose down -v --rmi all` |
| local `wazuh-docker` clone (certs, `.env`) | < 1 MB | deleted folder (secrets never left the laptop) |

Nothing in this repository depended on those files.

## Shrinking the Docker disk

Deleting data inside Docker does not shrink its virtual disk (`docker_data.vhdx`). Two steps were needed:

```powershell
# 1) tell the virtual disk which blocks are now free (Docker running)
wsl -d docker-desktop -u root sh -c "fstrim -av"
# 2) compact the file (Docker stopped, PowerShell as Administrator)
wsl --shutdown
# diskpart script: select vdisk file="...\docker_data.vhdx" / attach vdisk readonly / compact vdisk / detach vdisk
```

| Step | `docker_data.vhdx` |
|---|---|
| before | 118.9 GB |
| after `fstrim` | 92.0 GB |
| after `compact vdisk` | 7.6 GB |

Other Docker projects on the same machine were left untouched.

## Rebuilding

Follow the setup steps in the [README](../../README.md#setup-in-short). Configs are in `configs/`, rules in `rules/`.
