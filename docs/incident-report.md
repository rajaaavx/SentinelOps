# Incident report — IR-2026-001

Recon, SSH login attempts, web scan and webshell request against `ubuntu-target`.

| Field | Value |
|---|---|
| Date | 2026-12-17 |
| Activity window | 14:53:50 – 14:59:22 UTC (about 5.5 minutes) |
| Source | `192.168.56.20` (lab attacker, Kali) |
| Target | `ubuntu-target`, `192.168.56.10` (Ubuntu 24.04, nginx 1.24, OpenSSH, Wazuh agent 4.14.11, Suricata 7.0.3) |
| Services touched | TCP/22 (SSH), TCP/80 (HTTP), top-1000 TCP ports |
| Severity (analyst) | **Medium**: active attack attempts with no confirmed compromise |
| Status | Closed (controlled lab simulation, see [evidence/test-results.md](../evidence/test-results.md)) |

> This was a planned exercise. The report is written the way it would be for a real alert, so it separates what the data shows from what is inferred.

## 1. Summary

One internal host, `192.168.56.20`, scanned the target's ports, tried to log in over SSH with four usernames that do not exist and one that does, ran an automated web vulnerability scan with about 8,200 requests, and finally requested a PHP webshell file in the web root with a command parameter (`?cmd=id`).

No SSH login from the source succeeded. The webshell request returned the file as a download and was **not executed**, because PHP is not installed on the server. No impact on confidentiality, integrity or availability was found, apart from the webshell file itself appearing in the web root, which came from a separate admin session (see §5).

## 2. Evidence sources

| Source | Where | What it gave |
|---|---|---|
| Wazuh alerts | indexer `wazuh-alerts-*`, dashboard Threat Hunting | rule ID, level, timestamp, source IP |
| Suricata `eve.json` | target, `/var/log/suricata/eve.json`, read by the agent | signatures, HTTP events, flow counts |
| sshd log (journald) | target, read by the agent | per-attempt username and source port |
| FIM (syscheck) | Wazuh agent, realtime on `/var/www` | file create/modify with diff |
| nginx `access.log` | target | individual HTTP requests (**not** collected by Wazuh at the time) |

## 3. Timeline (UTC)

| Time | Event | Evidence |
|---|---|---|
| 14:53:50 | First packet from .20: SYN scan of top-1000 ports with service detection | Suricata flow/http events from .20 |
| 14:54:08 | SSH connection closed before authentication (version probe) | sshd: `Connection closed by 192.168.56.20` |
| 14:54:14 | Nmap HTTP probes (`/sdk`, `/HNAP1`, `/evox/about`) with Nmap User-Agent | **Wazuh 86601 x4** "ET SCAN Possible Nmap User-Agent Observed" (level 3); nginx 404s |
| 14:57:16 – 14:57:22 | SSH attempts as `admin`, `test`, `oracle`, `ubuntu` | **Wazuh 5710 x4** "Attempt to login using a non-existent user" (level 5); sshd `Invalid user ... from 192.168.56.20` |
| ≈14:57:24 – 14:58:04 | SSH attempts as `socadmin` (an existing account), incl. a password tool | sshd `Connection closed by authenticating user socadmin ... [preauth]`; **no Wazuh alert** |
| 14:58:11 | Web vulnerability scan starts | Suricata: 8,227 HTTP events from .20 by 14:59:04 |
| 14:58:24 – 14:59:11 | Exploit-style requests for products not installed (D-Link, ColdFusion, Citrix, F5, WordPress plugin) | **Wazuh 86601 x30** (all level 3) |
| 14:59:12 | `/var/www/html/shell.php` created | **Wazuh 554** "File added" (level 5); 5402 sudo by admin user; SSH session from 192.168.56.1 (5715) |
| 14:59:20 | `shell.php` modified | **Wazuh 550** "Integrity checksum changed" (level 7) with diff |
| 14:59:22 | .20 requests `GET /shell.php?cmd=id`, gets `200 application/octet-stream` | Suricata `http` + `fileinfo` event, no signature; **no Wazuh alert** |

## 4. MITRE ATT&CK mapping

Only techniques supported by the evidence above.

| Tactic | Technique | Evidence | Confidence |
|---|---|---|---|
| Discovery | **T1046** Network Service Discovery | Nmap User-Agent signature, NSE probe paths in nginx log, SSH version probe | High |
| Reconnaissance | **T1595.002** Active Scanning: Vulnerability Scanning | 8,227 requests in 41 s (nikto count), exploit signatures for many unrelated products | High |
| Credential Access | **T1110** Brute Force (attempt) | 5 usernames tried from one IP within 50 s, password tool against an existing user | Medium: no password was ever accepted for checking (server is key-only), so the sub-technique cannot be confirmed |
| Persistence | **T1505.003** Server Software Component: Web Shell (attempt) | PHP file with a command-execution pattern in web root, requested by .20 with `cmd=id` | Medium: file present and requested, **execution not possible** |

Not mapped, because there is no evidence: T1078 Valid Accounts (no successful login from .20), any Execution technique (nothing ran), Initial Access for the file drop (see §5).

## 5. Analysis: observation, interpretation, assumption

**Observations (facts in the data):**

- All network activity came from one IP, `192.168.56.20`, inside the lab segment.
- Four SSH usernames were rejected as invalid. Attempts on `socadmin` ended before authentication.
- `shell.php` was written by a local `sudo` command in an SSH session from `192.168.56.1`, not by a process serving `192.168.56.20`.
- The request for `shell.php` received HTTP 200 with the raw file.

**Interpretations:**

- The order scan → login attempts → web scan → webshell request matches a typical attacker workflow: find services, try the easy door (SSH), then look for web weaknesses.
- Trying common usernames (`admin`, `oracle`, `ubuntu`) points to a generic wordlist, not knowledge of this server. Trying `socadmin` suggests the attacker knew or guessed one real account.
- The 200 response means the webshell could have run on a server with PHP. On this server it only leaked its own source.

**Assumptions (not provable from this data):**

- That .20 and the person who planted `shell.php` are the same actor. The data links them only by timing and file name. In this lab the file was planted on purpose by the admin session to simulate a successful upload.
- That nothing happened outside the monitored channels. The Kali NAT interface and the host are not monitored.

## 6. Detection review

| What happened | Detected? | Why / why not |
|---|---|---|
| SYN port scan | ❌ | no source produces per-connection events, and no scan threshold rule |
| Nmap `-sV` HTTP probes | ✅ level 3 | ET Open matches the Nmap User-Agent, which the attacker can change |
| Invalid-user SSH attempts | ✅ level 5 | built-in rule 5710 |
| Attempts on existing user | ❌ | sshd logs only a pre-auth disconnect with no failure keyword |
| Web scan | ✅ but level 3 | every Suricata alert maps to rule 86601 level 3 |
| Webshell file created/changed | ✅ level 5/7 | FIM realtime on `/var/www` |
| Webshell request | ❌ | nginx logs not collected, no Suricata signature |

Follow-up done in Phase 5 ([notes](notes/phase-5.md)): nginx logs now collected (web scan then raised 31151 level 10 and 31168 level 15), new rules 100100/100101 (PHP in web root, level 12/10), 100110 (login after invalid-user attempts, level 10) and 100120 (Suricata severity 1 → level 10). All were tested positive and negative.

## 7. Recommendations

1. **Contain the source:** block `192.168.56.20` at the target firewall while investigating (candidate for Wazuh Active Response with a short timeout).
2. **Remove the webshell** and find how it got there: check upload paths, admin sessions and file ownership at 14:59:12.
3. **Keep SSH key-only.** It stopped the password tool before a single guess. Add `MaxAuthTries` and consider fail2ban or Active Response for repeated pre-auth disconnects.
4. **Keep PHP off this host,** or if PHP is ever needed, deny execution in upload directories.
5. **Collect web logs** for every web server (done in Phase 5).
6. **Tune severity:** raise high-severity Suricata signatures (done, rule 100120) and add a correlation rule for "many Suricata alerts from one IP in a short window".
7. **Add scan detection,** for example a Suricata threshold rule on SYNs to many ports, forwarded to Wazuh.

## 8. Limits of this analysis

- Wazuh did not collect nginx logs during the incident, so the full request list exists only on the target's disk and in Suricata `http` events.
- No packet capture was kept, so payloads of the 8,227 requests cannot be re-examined.
- Suricata watches only the lab interface (`enp0s8`). Traffic on the NAT interface is not seen.
- Clocks were checked to be within a few seconds before testing. Sub-second ordering across hosts is not reliable.
- Lab scale: one attacker, one target, short window. Real traffic would bring much more noise and false positives.
