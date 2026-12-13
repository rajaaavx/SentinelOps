# Phase 2 — Wazuh SIEM in Docker

**Goal:** Wazuh (manager, indexer, dashboard) running in Docker, locked down, and receiving data from a first agent.
**Status:** done

## 1. Resource cap for WSL2

Docker Desktop runs inside a WSL2 VM. Without a cap it can take most of the host RAM, which the lab VMs also need. `%USERPROFILE%\.wslconfig`:

```ini
[wsl2]
memory=6GB
processors=4
swap=2GB
```

Verification after restarting Docker:

```
docker info  ->  CPUs: 4, Total Memory: 5.788GiB
```

### Troubleshooting: Docker Desktop would not start

Error: `Wsl/Service/CreateInstance/CreateVm/MountDisk/HCS/ERROR_NOT_SUPPORTED`.

What was ruled out:

| Test | Result |
|---|---|
| Start without `.wslconfig` | still failed, so not the cause |
| Lab VMs in saved state | still failed, so not the cause |
| Disk image compressed or sparse | no |

Root cause: the Windows virtual-disk stack was broken. Mounting any ISO failed with "virtual disk support provider not found", the `vhdmp` service was stopped, and the "Microsoft VHD Loopback Controller" device was in a phantom state. Starting `vhdmp` and rescanning devices were not enough. **A reboot fixed it.** After that, ISO mount worked and WSL booted.

## 2. Docker basics (hands-on)

Learned on throwaway containers before touching Wazuh:

| Step | Concept | Evidence |
|---|---|---|
| D1 | client vs daemon (`docker version`, `docker info`) | output above |
| D2 | image vs container, `pull`, exit codes | — |
| D3 | `run -d`, `-p host:container`, `logs`, `exec`, `stop`, `rm` | ![nginx](../screenshots/phase2-nginx-first-container.png) |
| D4 | named volumes: data survives removing the container | ![volume](../screenshots/phase2-volume-persistence.png) |

Pitfall: in PowerShell, `volume inspect ...` without the `docker` prefix runs the `Get-Volume` alias instead.

The project folder was also moved out of a cloud-synced folder into `C:\lab\SentinelOps`. Sync clients lock files and fight with Docker bind mounts.

## 3. Wazuh single-node deployment

Source: `github.com/wazuh/wazuh-docker`, tag **v4.14.11**, cloned to `C:\lab\wazuh-docker`. It is kept **outside this repo** on purpose, because it holds TLS private keys and passwords.

### 3.1 TLS certificates

Generated with the official `wazuh-certs-generator` container. Checks:

```
CN / SAN    : wazuh.indexer, wazuh.manager, wazuh.dashboard (match container hostnames)
valid until : Dec 2036
openssl verify (indexer, dashboard, admin vs root-ca; manager vs root-ca-manager): OK
```

`vm.max_map_count` was already 262144, which OpenSearch requires.

### 3.2 Port exposure (attack surface reduction)

The upstream compose file publishes every port on `0.0.0.0`, so anyone on the same Wi-Fi could reach them. Changed to:

| Port | Service | Bound to | Who needs it |
|---|---|---|---|
| 1514, 1515 | manager (agent events, enrollment) | `192.168.56.1` | lab VMs on Host-Only only |
| 55000 | manager API | `127.0.0.1` | dashboard (via Docker network) |
| 9200 | indexer | `127.0.0.1` | manager and dashboard (via Docker network) |
| 443 | dashboard | `127.0.0.1` | analyst browser on the host |
| 514/udp | syslog | removed | no syslog sources in the lab |

Containers talk to each other over the internal Docker network by hostname, so binding the published ports to loopback does not break them.

### 3.3 Default credentials replaced

The upstream defaults (`admin`, `kibanaserver`, `wazuh-wui`) are public. All three were replaced:

- Compose reads the passwords from a local `.env` file (`${ADMIN_PASSWORD}`, etc.), so each value lives in one place.
- New bcrypt hashes for `admin` and `kibanaserver` were generated with the indexer's `hash.sh` and placed in `internal_users.yml`.
- The API password in `config/wazuh_dashboard/wazuh.yml` matches the `.env` value.

No password is stored in this repository.

### 3.4 Start and verify

```powershell
cd C:\lab\wazuh-docker\single-node
docker compose up -d
```

![compose up](../screenshots/phase2-wazuh-compose-up.png)

Checks after start:

```
Listening on host : 192.168.56.1:1514, 192.168.56.1:1515, 127.0.0.1:443, 127.0.0.1:9200, 127.0.0.1:55000
admin / default password          -> HTTP 401
kibanaserver / default password   -> HTTP 401
wazuh-wui / default password (API)-> HTTP 401
dashboard /api/login (new creds)  -> HTTP 200
RAM: indexer 1.37 GiB, manager 0.48 GiB, dashboard 0.18 GiB
```

The early indexer log lines `Not yet initialized (you may need to run securityadmin)` stop as soon as `Node 'wazuh.indexer' initialized` appears. On first start the indexer loads `internal_users.yml` by itself, so no manual `securityadmin` run was needed.

The dashboard must be opened as `https://127.0.0.1`:
- `http://localhost` goes to port 80, which is closed.
- `localhost` may resolve to `::1`, which is not bound.

![dashboard](../screenshots/phase2-wazuh-dashboard-login.png)

The 187 alerts shown with zero agents all come from agent `000`, the manager monitoring itself. Most are SCA (CIS benchmark) checks on the manager container's OS. This is noise, not an attack.

### 3.5 Persistence test

`docker compose down` followed by `up -d` removes and recreates every container but keeps named volumes.

```
containers created : 16:57 (new)
volumes created    : 16:10 (unchanged)
default passwords  : still HTTP 401, so the changed security config survived
```

![down/up](../screenshots/phase2-wazuh-down-up-persistence.png)

Never use `docker compose down -v` unless a full reset is intended. `-v` deletes the volumes and every stored alert.

## 4. First agent: Ubuntu target

Connectivity from Ubuntu (192.168.56.10) before installing:

```
192.168.56.1:1514  OPEN
192.168.56.1:1515  OPEN
```

No Windows Firewall change was needed. Ping to the host fails, because Windows drops ICMP by default, and that does not affect Wazuh.

Install:

```bash
curl -s https://packages.wazuh.com/key/GPG-KEY-WAZUH | sudo gpg --no-default-keyring --keyring gnupg-ring:/usr/share/keyrings/wazuh.gpg --import && sudo chmod 644 /usr/share/keyrings/wazuh.gpg
echo "deb [signed-by=/usr/share/keyrings/wazuh.gpg] https://packages.wazuh.com/4.x/apt/ stable main" | sudo tee /etc/apt/sources.list.d/wazuh.list
sudo apt-get update
sudo WAZUH_MANAGER="192.168.56.1" WAZUH_AGENT_NAME="ubuntu-target" apt-get install -y wazuh-agent=4.14.11-1
sudo apt-mark hold wazuh-agent
sudo systemctl daemon-reload
sudo systemctl enable --now wazuh-agent
```

Notes on these commands:
- The signing key fingerprint ends in `96B3EE5F29111145`.
- The agent version is pinned to the manager version and held, because an agent newer than the manager is rejected.

![agent install](../screenshots/phase2-agent-install-ubuntu.png)

Result:

```
agent log : Requesting a key -> Valid key received -> Connected to the server (192.168.56.1:1514/tcp)
manager   : ID: 001, Name: ubuntu-target, Active
```

![agent running](../screenshots/phase2-agent-running-ubuntu.png)

## Known limitations

- Agent enrollment on 1515 has no password. Any host on the Host-Only network could enroll. This is acceptable for an isolated lab, but an enrollment password should be added before adding untrusted hosts.
- The demo indexer users (`kibanaro`, `logstash`, `readall`, `snapshotrestore`) keep upstream hashes. They are reachable only from `127.0.0.1`.
- The dashboard uses a self-signed CA, so the browser shows a warning.
- Docker Desktop does not start automatically. If it is not running, `docker` fails with `dockerDesktopLinuxEngine ... cannot find the file specified`.
