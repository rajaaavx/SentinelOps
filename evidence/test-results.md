# Test results — Phase 4 attack simulation

Attacker: Kali `192.168.56.20`. Target: Ubuntu `ubuntu-target` `192.168.56.10`. Lab Host-Only network only. All times are UTC, and the three hosts were checked to be in sync within a few seconds before testing.

## Summary

| # | Scenario | ATT&CK | Detected? | Wazuh rule(s) |
|---|---|---|---|---|
| P1 | Port scan with service detection | T1046 | Partly | 86601 (Suricata) x4 |

## P1 — Port scan (nmap)

**Command (Kali):**

```bash
sudo nmap -sS -sV --top-ports 1000 192.168.56.10
```

**Activity window:** 14:53:50 – 14:54:14 (first and last Suricata event from 192.168.56.20).

**Source logs on the target:**

| Source | What it recorded |
|---|---|
| Suricata `eve.json` | 14 events from 192.168.56.20: 8 http, 4 alert, 1 fileinfo, 1 flow |
| nginx `access.log` | probes such as `POST /sdk`, `GET /HNAP1`, `GET /evox/about` (404) with User-Agent `Mozilla/5.0 (compatible; Nmap Scripting Engine; ...)` |
| auth log | `sshd: Connection closed by 192.168.56.20` at 14:54:08 (version probe on port 22) |

**Wazuh alerts:**

| Time | Rule | Level | Description | Source |
|---|---|---|---|---|
| 14:54:14 | 86601 (x4) | 3 | Suricata: Alert - ET SCAN Possible Nmap User-Agent Observed | Suricata via eve.json |

![P1 alerts](../docs/screenshots/phase4-p1-nmap-alerts.jpg)

**What was detected:** only the `-sV` HTTP probes. Nmap sends web requests with its own User-Agent string, and an ET Open signature matches that string.

**What was not detected:**

1. **The SYN scan of 1000 ports itself.** No Suricata alert and no Wazuh alert. ET Open has no generic "many ports touched" signature enabled for this traffic, and Wazuh has no rule that counts connection attempts per source. A scan without `-sV`, or with a changed User-Agent, would have gone completely unseen.
2. **The 404 probes in the nginx log.** The Wazuh agent does not read `/var/log/nginx/access.log`. It only monitors `journald`, `dpkg.log`, `active-responses.log` and `eve.json`. nginx was installed after the agent, so its logs were never added. Rule 31101 (web 400 errors) never had a chance to fire.
3. **The SSH version probe.** "Connection closed" before authentication is normal noise and has no default rule.

**Takeaway:** the only alert depends on a string the attacker controls. These gaps feed Phase 5, which will add the nginx logs to the agent and write a custom rule for scan detection.
