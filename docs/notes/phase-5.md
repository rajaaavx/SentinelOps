# Phase 5 — Detection engineering: custom rules

Goal: close the detection gaps found in Phase 4 with my own Wazuh rules, and prove each rule with positive and negative tests.

Wazuh version: 4.14.11 (manager in Docker). Rules: [`rules/local_rules.xml`](../../rules/local_rules.xml).

## 1. Log source fix: nginx

Phase 4 showed the agent never read the nginx logs. Added to the agent's `/var/ossec/etc/ossec.conf` (backup `ossec.conf.bak-before-nginx`):

```xml
<ossec_config>
  <localfile><log_format>syslog</log_format><location>/var/log/nginx/access.log</location></localfile>
  <localfile><log_format>syslog</log_format><location>/var/log/nginx/error.log</location></localfile>
</ossec_config>
```

Agent log after restart: `Analyzing file: '/var/log/nginx/access.log'`. No custom rule needed: Wazuh's built-in web rules (31xxx) now work (see test T5).

## 2. How a Wazuh rule works

| Part | Meaning |
|---|---|
| `id` | Unique number. 100000+ is reserved for local rules. |
| `level` | 0–15 severity. 0 = never alert, 12+ = high. |
| `if_sid` | Child rule: only checked when the parent rule ID already matched. |
| `field` / `match` | Extra condition on a decoded field or the raw log. |
| `if_matched_sid` + `timeframe` | Correlation: fire only if another rule matched earlier within N seconds. |
| `same_source_ip` | Both events must come from the same IP. |

A child rule **replaces** its parent in the alert: the event gets the more specific ID and level.

## 3. The rules

| ID | Level | Parent | Condition | Gap it closes |
|---|---|---|---|---|
| 100100 | 12 | 554 FIM file added | path matches `^/var/www/.+\.php$` | New PHP file in web root treated like any file (level 5) |
| 100101 | 10 | 550 FIM checksum changed | same path regex | Edited PHP file in web root |
| 100110 | 10 | 5715 SSH login success | 5710 (non-existent user) from **same IP** within 300 s | Login after username guessing |
| 100120 | 10 | 86601 Suricata alert | `alert.severity` = 1 | Every Suricata alert was level 3 |

### Why these conditions

- **100100/100101:** this nginx serves static files only and PHP is not installed, so a `.php` file in `/var/www` has no legitimate reason to appear. Matching on the extension inside the FIM event avoids reading file content.
- **100110:** the built-in rule 40112 needs a "multiple failures" alert first (8+ attempts). Guessing even one non-existent user and then logging in from the same IP is already suspicious.
- **100120:** Suricata's own `severity` field (1 = high, 3 = low) is set by the signature author. Using it is better than a list of signature names that would go out of date.

## 4. Validation

```bash
# 1) syntax check on the manager, before restart
docker exec single-node-wazuh.manager-1 /var/ossec/bin/wazuh-analysisd -t   # exit 0
# 2) dry run with sample logs
docker exec -i single-node-wazuh.manager-1 /var/ossec/bin/wazuh-logtest < samples.txt
# 3) then restart the manager
docker exec single-node-wazuh.manager-1 /var/ossec/bin/wazuh-control restart
```

`wazuh-logtest` results (sample logs, fake IPs):

| Sample | Expected | Got |
|---|---|---|
| SSH success from .98 (no prior failure) | 5715 only | 5715 ✅ |
| invalid user from .99, then success from .99 | 100110 | 5710 → **100110** ✅ |
| Suricata alert severity 1 | 100120 | **100120** ✅ |
| Suricata alert severity 3 | stays 86601 | 86601 ✅ |

## 5. Live tests (2026-12-17, 15:06–15:08 UTC)

| # | Action | Type | Expected | Result |
|---|---|---|---|---|
| T1 | create `readme-test.txt` in `/var/www/html` | negative | 554 only | 554 ✅ no 100100 |
| T2 | create `upload-test.php` (harmless `echo`) | positive | 100100 | **100100** lvl 12 ✅ |
| T3 | append to `upload-test.php` | positive | 100101 | **100101** lvl 10 ✅ |
| T4a | normal SSH login from host (no prior failure) | negative | 5715 only | 5715 ✅ no 100110 |
| T4b | SSH as `nosuchuser`, then real key login, same IP | positive | 100110 | 5710 → **100110** lvl 10 ✅ |
| T5 | nikto 30 s from Kali | positive | 100120 for sev 1, nginx rules | **100120** x3, plus 31101 x759, 31151 x62, 31166 x58, 31168 (lvl 15) ✅ |
| T5b | same scan, severity 3 signatures | negative | stay 86601 lvl 3 | 86601 x6 ✅ |

![Custom rule alerts](../screenshots/phase5-custom-rules-alerts.jpg)

Test files were deleted afterwards (expected FIM 553).

## 6. False positives and false negatives

| Rule | False positive (alert, but harmless) | False negative (attack, no alert) |
|---|---|---|
| 100100/101 | A real PHP deployment later (rule would then need an exception for the deploy path or user) | Webshell with another extension (`.phtml`, `.php5`, `.jsp`), or placed outside `/var/www` |
| 100110 | Admin mistypes the username once, then logs in correctly | Attacker guesses a **valid** username (no 5710, see Phase 4 P2), or switches IP between guessing and login |
| 100120 | Signature authors over-rate some rules (e.g. ColdFusion probe on a server without ColdFusion: real attack, zero impact) | Attacks with no Suricata signature, or severity 2 signatures stay at level 3 |

Not fixed in this phase: detection of a plain SYN port scan (no log source produces per-connection events yet). Candidate for later work.
