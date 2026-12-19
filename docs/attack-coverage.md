# MITRE ATT&CK coverage

Techniques actually executed in this lab, and how well they are detected. Only tested behaviour is rated.

| Technique | Tested with | Before Phase 5 | After Phase 5 | Still missing |
|---|---|---|---|---|
| T1046 Network Service Discovery | `nmap -sS -sV` | partial: Nmap User-Agent signature, level 3 | not re-tested | plain SYN scan, no detection at all |
| T1595.002 Vulnerability Scanning | `nikto` | weak: 30 alerts, all level 3 | strong: 31151 (lvl 10), 31168 (lvl 15), 100120 (lvl 10) | one correlated "scan in progress" alert |
| T1110 Brute Force | `ssh` fake users, `hydra` | partial: 5710 per fake user, level 5 | + 100110 login after guessing (lvl 10) | attempts on a valid username are silent |
| T1505.003 Web Shell | `.php` drop + request | partial: FIM 554/550, level 5/7 | 100100 (lvl 12), 100101 (lvl 10) | request to the shell not re-tested; other extensions (`.phtml`) |

Legend: **partial** = some activity raised an alert, **weak** = alerted but at a level that would not stand out, **strong** = high-level alert on the core behaviour.

Sources: [test results](../evidence/test-results.md), [phase 5 notes](notes/phase-5.md), [incident report](incident-report.md).
