# Lab topology

Actual lab topology. Dashed line = attack traffic.

> **Status:** the lab was removed on 2026-12-18 after the project ended. See [teardown notes](../notes/teardown.md). Everything below describes the lab as it ran.

```mermaid
flowchart TB
    internet((Internet))

    subgraph host["Windows 11 host — 192.168.56.1"]
        direction TB
        subgraph docker["Docker Desktop (WSL2)"]
            wazuh["Wazuh 4.14.11 single-node<br/>manager · indexer · dashboard<br/>1514/1515 on 192.168.56.1, 443 on 127.0.0.1"]
        end
        vbox["VirtualBox 7.2<br/>(runs on Hyper-V / NEM)"]
    end

    subgraph lab["Host-Only network 192.168.56.0/24 — isolated lab"]
        direction LR
        kali["Kali Linux — attacker<br/>192.168.56.20 (eth1)<br/>SSH key-only"]
        ubuntu["Ubuntu Server 24.04 — target<br/>192.168.56.10 (enp0s8, promisc)<br/>SSH key-only · nginx 1.24<br/>Wazuh agent + Suricata 7.0.3"]
    end

    nat["VirtualBox NAT 10.0.2.0/24<br/>(per-VM, internet only)"]

    host -- "SSH (ed25519 key)" --> kali
    host -- "SSH (ed25519 key)" --> ubuntu
    kali -. "attacks: scan, SSH, web scan" .-> ubuntu
    ubuntu -- "agent events 1514/1515" --> wazuh
    kali --- nat
    ubuntu --- nat
    nat --- internet
```

## Addresses

| Machine | Role | Lab IP (Host-Only) | NAT IP | Default route |
|---|---|---|---|---|
| Windows host | SOC analyst seat, runs Wazuh in Docker | 192.168.56.1 | — | home network |
| `ubuntu-target` | Monitored server (Wazuh agent, Suricata) | 192.168.56.10 | 10.0.2.15 | NAT |
| `kali` | Attacker | 192.168.56.20 | 10.0.2.15 | NAT |

## Design notes

- **Two NICs per VM.** NAT gives internet for updates. Host-Only is the lab network, which cannot reach the internet or the home LAN. The lab NIC has no gateway (`never-default`), so attack traffic stays inside the lab.
- **NAT is per-VM.** Both VMs show `10.0.2.15`, but they sit on separate NAT networks and cannot talk to each other there. They only talk over Host-Only.
- **Promiscuous mode on the Ubuntu lab NIC** (`allow-all`) lets Suricata see every packet on the lab segment, not only packets addressed to Ubuntu.
- **Wazuh runs on the host, not in a VM.** Agents reach the manager at `192.168.56.1:1514/1515`. Docker publishes those ports on Windows, no Windows Firewall change was needed.
- **SSH is key-only on both VMs**, with root login disabled.
