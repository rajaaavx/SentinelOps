# Phase 4 — Attack simulation

**Goal:** run real attacks from Kali against the Ubuntu target and record what the SOC stack does and does not see.
**Status:** done. Full results: [evidence/test-results.md](../../evidence/test-results.md).

## Rules of engagement

- Attacker `192.168.56.20` → target `192.168.56.10` only, on the isolated Host-Only network.
- Small scale on purpose: few attempts, short time limits (`nikto -maxtime 60s`). Intensity was never raised just to force an alert.
- No real exploit payloads. The webshell was a harmless sample on a server without PHP.

## Before testing

| Check | Why |
|---|---|
| Clocks on host, Ubuntu and Kali within a few seconds | timelines are built from timestamps on three machines |
| Wazuh agent `Active`, Suricata running, FIM realtime on `/var/www` | otherwise a miss could be a broken sensor, not a detection gap |
| Activity window written down per scenario | makes it possible to query exactly the alerts that belong to one test |

## Scenarios

| # | Scenario | Tool | ATT&CK |
|---|---|---|---|
| P1 | port scan with service detection | `nmap -sS -sV` | T1046 |
| P2 | SSH login attempts | `ssh`, `hydra` | T1110 |
| P3 | web vulnerability scan | `nikto` | T1595.002 |
| P4 | webshell drop and request | FIM + `curl` | T1505.003 |

## How results were collected

- Alerts: Wazuh dashboard (Threat Hunting → Events), filtered by `agent.name` and the activity window, plus direct queries to the indexer.
- Raw logs: Suricata `eve.json`, sshd via `journalctl`, nginx `access.log` on the target.
- Every scenario records: command, window, source logs, alerts, screenshot, detected / not detected, and why.

## Cleanup

Test files `shell.php` and `id-test.txt` were removed from the web root afterwards (FIM 553 "File deleted").

## Lessons

- A miss is a finding. The gaps listed at the end of the results file became the Phase 5 work list.
- Windows Defender quarantined the results file while it contained a literal webshell sample. Payloads are now described, not pasted.
