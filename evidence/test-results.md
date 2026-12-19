# Test results — Phase 4 attack simulation

Attacker: Kali `192.168.56.20`. Target: Ubuntu `ubuntu-target` `192.168.56.10`. Lab Host-Only network only. All times are UTC, and the three hosts were checked to be in sync within a few seconds before testing.

## Summary

| # | Scenario | ATT&CK | Detected? | Wazuh rule(s) |
|---|---|---|---|---|
| P1 | Port scan with service detection | T1046 | Partly | 86601 (Suricata) x4 |
| P2 | Failed SSH logins | T1110 | Partly | 5710 x4 |
| P3 | Web vulnerability scan (nikto) | T1595.002 | Yes, but every alert is level 3 | 86601 x30 |
| P4 | Webshell-like file in web root | T1505.003 | File drop yes, access no | 554, 550 (+5402) |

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

## P2 — Failed SSH logins

**Prerequisite:** the target allows **public-key login only** (`PasswordAuthentication no`, set in Phase 1). A password brute force cannot succeed by design. The test checks what still gets logged.

**Commands (Kali), 14:57:14 – 14:58:04:**

```bash
# one attempt each, 2 s apart, no key offered
for u in admin test oracle ubuntu socadmin; do
  ssh -o BatchMode=yes -o PubkeyAuthentication=no $u@192.168.56.10 true; sleep 2
done
# tiny password list (3 entries) against the real account
hydra -l socadmin -P pw.txt -t 2 -f ssh://192.168.56.10
```

**Attacker view:**

```
admin@192.168.56.10: Permission denied (publickey).   (same for test, oracle, ubuntu, socadmin)
[ERROR] target ssh://192.168.56.10:22/ does not support password authentication (method reply 4).
```

**Source log (sshd via journald):**

```
Invalid user admin from 192.168.56.20 port 49306
Invalid user test from 192.168.56.20 port 49314
Invalid user oracle from 192.168.56.20 port 49318
Invalid user ubuntu from 192.168.56.20 port 38072
Connection closed by authenticating user socadmin 192.168.56.20 port 38086 [preauth]
Disconnected from authenticating user socadmin 192.168.56.20 port 36934 [preauth]
```

**Wazuh alerts:**

| Time | Rule | Level | Description |
|---|---|---|---|
| 14:57:16 – 14:57:22 | 5710 (x4) | 5 | sshd: Attempt to login using a non-existent user |

![P2 alerts](../docs/screenshots/phase4-p2-ssh-alerts.jpg)

**Detected:** every attempt with a **non-existent** username.

**Not detected:**

1. **Attempts against the real account `socadmin`** (the plain SSH try and the hydra run). sshd only logs "Connection closed / Disconnected ... [preauth]" with no failure keyword, so no rule fires. An attacker who already knows a valid username is quieter than one guessing names.
2. **No brute-force correlation.** Rule 5712 (brute force with non-existent users) needs about 8 hits from one source within a short window. Four attempts stayed under that threshold on purpose, because the test is small scale. Intensity was not raised to force the alert.

**Why the server was safe anyway:** with key-only auth, hydra was refused before trying a single password.

## P3 — Web vulnerability scan (nikto)

**Command (Kali), 14:58:11 – 14:59:04:**

```bash
nikto -h http://192.168.56.10 -maxtime 60s -nointeractive
```

Result: 8,227 HTTP requests in 41 s, 8 findings reported by nikto.

**Suricata `eve.json`:** 8,227 `http` events from 192.168.56.20 and about 30 alerts. Top signatures:

```
4 SURICATA Applayer Detect protocol only one direction
3 SURICATA HTTP Host header ambiguous
2 SURICATA HTTP Host header invalid
2 ET WEB_SERVER ColdFusion administrator access
2 ET EXPLOIT D-Link DSL-2750B - OS Command Injection
2 ET EXPLOIT D-Link DSL-2750B Command Injection Attempt (CVE-2016-20017)
1 ET WEB_SPECIFIC_APPS Wordpress LiteSpeed Cache Plugin debug.log Access Attempt (CVE-2024-44000)
1 ET WEB_SPECIFIC_APPS Adobe ColdFusion Access Control Bypass (CVE-2023-38205)
1 ET INFO Request to Hidden Environment File - Inbound
...
```

**Wazuh alerts:** rule 86601 x30, first at 14:58:24, last at 14:59:11. **All of them are level 3.**

![P3 alerts](../docs/screenshots/phase4-p3-nikto-alerts.jpg)

**Detected:** the scan is clearly visible. Suricata matched exploit attempts for products that are not even installed (ColdFusion, D-Link, Citrix, F5), which is typical scanner behaviour.

**Not detected or weak:**

1. **No severity.** Wazuh maps every Suricata alert to rule 86601 at level 3. A "Command Injection Attempt" and a harmless protocol anomaly get the same level, so nothing stands out in triage.
2. **No single "web scan in progress" alert.** 30 separate alerts in 47 seconds from one IP are not correlated into one incident.
3. **nginx logs are still unmonitored** (see P1), so Wazuh's own web rules (many 404s from one source) cannot fire.

## P4 — Webshell-like file in the web root

**Scenario:** an attacker who gained write access drops a PHP webshell, edits it, then calls it.

**Commands:**

```bash
# on Ubuntu, 14:59:12 (simulated upload), then an edit 8 s later
echo '<one-line PHP webshell: system() on GET param cmd>' | sudo tee /var/www/html/shell.php
echo '<same webshell, param renamed to c>' | sudo tee -a /var/www/html/shell.php
# from Kali, 14:59:22
curl "http://192.168.56.10/shell.php?cmd=id"
```

Safety: PHP is not installed on the target, so nginx returned the file as a download (`200 application/octet-stream`) and nothing was executed.

**Wazuh alerts:**

| Time | Rule | Level | Description |
|---|---|---|---|
| 14:59:12 | 554 | 5 | File added to the system (`/var/www/html/shell.php`) |
| 14:59:14 | 5402 | 3 | Successful sudo to ROOT executed |
| 14:59:20 | 550 | 7 | Integrity checksum changed (with diff of the added line) |

![P4 alerts](../docs/screenshots/phase4-p4-fim-alerts.jpg)

**Detected:** the file drop and the modification, in real time, including the content diff.

**Not detected:**

1. **The request `GET /shell.php?cmd=id` from Kali.** Suricata logged it as a normal `http` event with no signature match, and the nginx log is not read by Wazuh.
2. **No content-based judgement.** FIM reports "a file was added", and rates a `.php` file that runs shell commands from a URL parameter exactly like any other new file (level 5).

## Overall findings

| Gap | Seen in | Planned fix (Phase 5) |
|---|---|---|
| nginx access/error logs not collected | P1, P3, P4 | add `<localfile>` for `/var/log/nginx/*.log` |
| no detection of plain port scans | P1 | custom rule or Suricata threshold rule |
| all Suricata alerts at level 3 | P3 | custom rules raising level by `alert.severity` / signature category |
| new `.php` file in web root not treated as high risk | P4 | custom FIM rule on `/var/www` + `.php` |
| failed logins for valid users silent | P2 | custom rule on `Connection closed by authenticating user ... [preauth]` repeated |

## Cleanup

The test files `/var/www/html/shell.php` and `/var/www/html/id-test.txt` were removed after testing. This produced the expected FIM 553 "File deleted" alerts.

## Re-test after Phase 5

After nginx logs were added and the custom rules deployed, a shorter web scan was run again (2026-12-17, scan 15:06:36 – 15:07:21 UTC with `nikto -maxtime 30s`, alerts counted 15:06:40 – 15:08:00).

| Rule | Count | Level | Before Phase 5 |
|---|---|---|---|
| 31101 Web server 400 error code | 759 | 5 | 0 (nginx not collected) |
| 31151 Multiple 400 errors from same source IP | 62 | 10 | 0 |
| 31166 Shellshock attack attempt | 58 | 6 | 0 |
| 31168 Shellshock attack detected | 2 | 15 | 0 |
| 31104 / 31516 suspicious URL access | 4 / 2 | 6 | 0 |
| **100120** Suricata high severity (custom) | 3 | 10 | all such alerts were level 3 |
| 86601 Suricata low severity | 6 | 3 | unchanged, as intended |

The same scan went from "30 alerts at level 3" to alerts at level 10 and 15. P1 (nmap) and P4 (webshell request) were not re-run, so their after-state is not claimed here. FIM and SSH rule tests are in [phase-5 notes](../docs/notes/phase-5.md).
