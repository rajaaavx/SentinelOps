# SentinelOps — Home SOC Lab

[![checks](https://github.com/rajaaavx/SentinelOps/actions/workflows/checks.yml/badge.svg)](https://github.com/rajaaavx/SentinelOps/actions/workflows/checks.yml)

**A small Security Operations Center on one laptop. I attack my own server, check what the monitoring sees, and fix what it misses.**

An Ubuntu web server is watched by **Wazuh** (SIEM: collects logs and raises alerts), **Suricata** (IDS: inspects network traffic) and file integrity monitoring. A Kali Linux VM plays the attacker. I ran four attack scenarios, compared each one with the alerts it produced, and wrote my own detection rules for some of the gaps.

All numbers, alerts and screenshots in this repository come from this lab. Nothing is invented.

> **Status:** finished, except Active Response. The VMs were removed on 2026-12-18 ([teardown notes](docs/notes/teardown.md)); configs, rules and evidence stay here.

![Custom rules firing in Wazuh](docs/screenshots/phase5-custom-rules-alerts.jpg)

*All four custom rules firing in the Wazuh dashboard during the live tests: 6 alerts, levels 10 to 12.*

## Contents

**Overview:** [How it works](#how-the-project-works) · [Where to start](#where-to-start) · [Results](#results-at-a-glance) · [Architecture](#architecture) · [Phases](#what-was-built-phase-by-phase)
<br>**Security work:** [Attack results](#attack-simulation-results-phase-4-before-tuning) · [Example](#example-from-missed-attack-to-working-rule) · [Custom rules](#custom-detection-rules-phase-5) · [Incident report](#incident-report)
<br>**Reference:** [Layout](#repository-layout) · [More docs](#more-documentation) · [Setup](#setup-in-short) · [Limitations](#limitations) · [Lessons](#what-i-learned) · [Changelog](CHANGELOG.md) · [License](#license)

## How the project works

Installing a SIEM is the easy part. The question I wanted to answer is: **would it notice a real attack?** So the project follows a loop:

1. **Attack** the server from Kali.
2. **Compare** the raw logs with the alerts Wazuh raised.
3. **Find the gap:** what was missed, and why.
4. **Fix** it with a missing log source or a new rule.
5. **Test** that the rule fires on the attack and stays quiet on normal activity. Then the next gap.

## Where to start

| If you want to see | Open |
|---|---|
| how I investigate and write | [incident report](docs/incident-report.md) |
| how I build and test detections | [phase 5 notes](docs/notes/phase-5.md) and [`local_rules.xml`](rules/local_rules.xml) |
| raw commands, logs and alerts | [test results](evidence/test-results.md) |
| what went wrong and how I fixed it | [troubleshooting index](docs/troubleshooting.md) |

## Results at a glance

| Area | Result |
|---|---|
| Attack scenarios run | **4**: port scan, SSH login attempts, web vulnerability scan, webshell |
| Detection gaps | **5 found, 3 closed**. Still open: plain SYN scans, failed logins on a valid user |
| Custom Wazuh rules | **4**, each tested live, plus `wazuh-logtest` for the SSH and Suricata rules |
| Same web scan, highest alert level | **3 before** tuning, **15 after** |
| Incident report | **1**, with timeline, MITRE ATT&CK mapping, and facts kept apart from assumptions |
| Hardening | ports bound to loopback or the lab network, default passwords replaced, no secrets in git |

## Architecture

```mermaid
flowchart TB
    subgraph host["Windows 11 host · 192.168.56.1"]
        wazuh["Wazuh 4.14.11 (Docker)<br/>manager · indexer · dashboard"]
    end
    subgraph lab["Host-Only lab network 192.168.56.0/24 (isolated)"]
        kali["Kali Linux<br/>attacker · .20"]
        ubuntu["Ubuntu 24.04 · .10<br/>nginx · Wazuh agent<br/>Suricata · FIM"]
    end
    kali -. "nmap · ssh · nikto · webshell request" .-> ubuntu
    ubuntu -- "events 1514/1515" --> wazuh
```

Details and design choices: [topology](docs/architecture/topology.md). How an event becomes an alert: [data flow](docs/architecture/data-flow.md).

<details>
<summary><b>Components and versions</b></summary>

| Component | Version | Role |
|---|---|---|
| VirtualBox | 7.2.22 | runs the two VMs |
| Docker Desktop (WSL2) | — | runs Wazuh on the host |
| Wazuh manager / indexer / dashboard | 4.14.11 | SIEM: collects, correlates, alerts |
| Ubuntu Server | 24.04.5 LTS | monitored target, nginx 1.24, key-only SSH |
| Wazuh agent | 4.14.11 | ships logs, FIM and Suricata events |
| Suricata | 7.0.3, ET Open (53,677 rules) | network IDS on the lab interface |
| Kali Linux | 2026.3 | attacker (nmap, hydra, nikto) |

</details>

## What was built, phase by phase

| Phase | Result | Notes |
|---|---|---|
| 0. Planning | resource plan for a 16 GB / Ryzen 7 laptop | [phase-0](docs/notes/phase-0.md) |
| 1. Virtual lab | isolated Host-Only network, static IPs, key-only SSH, checksum-verified images | [phase-1](docs/notes/phase-1.md) |
| 2. SIEM | Wazuh in Docker, ports locked down, passwords replaced, agent enrolled | [phase-2](docs/notes/phase-2.md) |
| 3. Visibility | realtime FIM on `/var/www`, Suricata on the lab NIC feeding Wazuh | [phase-3](docs/notes/phase-3.md) |
| 4. Attack simulation | 4 scenarios, detected and missed events recorded | [phase-4](docs/notes/phase-4.md), [test-results](evidence/test-results.md) |
| 5. Detection engineering | nginx logs collected, 4 custom rules, tested | [phase-5](docs/notes/phase-5.md) |
| 6. Active Response | **not implemented**, design only | [phase-6](docs/notes/phase-6.md) |
| 7. Incident analysis | report with timeline and ATT&CK mapping | [phase-7](docs/notes/phase-7.md), [incident-report](docs/incident-report.md) |
| 8. Documentation | this README, configs, checklist | [phase-8](docs/notes/phase-8.md) |

## Attack simulation results (Phase 4, before tuning)

All attacks ran only between my own VMs on an isolated network, at small scale. Do not run these tools against systems you do not own or have permission to test.

| # | Scenario | ATT&CK | Detected? | What Wazuh showed |
|---|---|---|---|---|
| P1 | **Port scan:** `nmap -sS -sV`, top 1000 ports | T1046 | Partly | 4× Suricata "ET SCAN Nmap User-Agent" (level 3). The SYN scan itself was invisible. |
| P2 | **SSH login attempts:** 4 fake users + 1 real | T1110 | Partly | 4× rule 5710 "non-existent user". Attempts on the real user were silent. Key-only SSH refused the password tool outright. |
| P3 | **Web vulnerability scan:** `nikto`, 8,227 requests | T1595.002 | Yes, weakly | 30 Suricata alerts, **all level 3**, including command-injection signatures |
| P4 | **Webshell:** PHP file planted from an admin session (simulated upload), then requested from Kali | T1505.003 | Drop yes, use no | FIM 554/550. The `?cmd=id` request raised nothing (nginx logs not collected). |

Dashboard screenshots: [P1](docs/screenshots/phase4-p1-nmap-alerts.jpg) · [P2](docs/screenshots/phase4-p2-ssh-alerts.jpg) · [P3](docs/screenshots/phase4-p3-nikto-alerts.jpg) · [P4](docs/screenshots/phase4-p4-fim-alerts.jpg). Full commands and raw logs: [evidence/test-results.md](evidence/test-results.md).

## Example: from missed attack to working rule

**What happened.** I placed a test webshell, `shell.php`, in the web root. Wazuh reported it as "File added to the system", **level 5**, the same as any harmless new file. In a busy queue nobody would open it.

**Why it matters.** This server hosts static files only, so a new `.php` file has no good reason to exist.

**The fix.** A child rule that looks closer whenever Wazuh's built-in rule 554 (file added) fires:

```xml
<rule id="100100" level="12">
  <if_sid>554</if_sid>
  <field name="file" type="pcre2">^/var/www/.+\.php$</field>
  <description>New PHP file in web root: possible webshell</description>
</rule>
```

**The proof.** A new `.php` file now raises **level 12**. A new `.txt` file in the same folder still raises only the normal level 5 alert.

(Shortened. The full rule also carries its ATT&CK ID and groups.)

## Custom detection rules (Phase 5)

### The rules

Source: [`rules/local_rules.xml`](rules/local_rules.xml)

| ID | Level | Fires when | Gap closed |
|---|---|---|---|
| 100100 | 12 | FIM: new `.php` file under `/var/www` | webshell drop rated like any file (level 5) |
| 100101 | 10 | FIM: `.php` file under `/var/www` modified | webshell edit |
| 100110 | 10 | SSH login succeeds from an IP that tried a non-existent user in the last 5 min | login after username guessing |
| 100120 | 10 | Suricata alert with signature severity 1 | every IDS alert stuck at level 3 |

### Same scan, before and after

The other fix was a missing log source: the nginx access and error logs were added to the agent. The web scan was then repeated:

| Web scan with `nikto` | Before | After |
|---|---|---|
| Scan time limit | 60 s | 30 s |
| Highest alert level | 3 | 15 |
| "Multiple 400 errors from same IP" (31151, level 10) | 0 | 62 |
| "Shellshock attack detected" (31168, level 15) | 0 | 2 |
| Suricata high severity (100120, level 10) | 0 | 3 |

Rules 31151 and 31168 are built into Wazuh. They only needed the nginx logs.

### Tests

A positive test must raise the alert. A negative test must not.

<details>
<summary><b>Show test results</b></summary>

| Test | Type | Result |
|---|---|---|
| `.txt` file in web root | negative | only 554, no 100100 ✅ |
| `.php` file created / edited | positive | 100100 / 100101 ✅ |
| normal SSH login | negative | only 5715 ✅ |
| fake user, then login from same IP | positive | 100110 ✅ |
| Suricata severity 3 alerts | negative | stay at level 3 ✅ |
| Suricata severity 1 alerts | positive | 100120 ×3 ✅ |

</details>

False positives and false negatives of each rule are documented in [phase-5 notes](docs/notes/phase-5.md#6-false-positives-and-false-negatives).

## Incident report

[Read the full report](docs/incident-report.md). It covers the whole attack session as if it were a real case:

- **Source and target:** `192.168.56.20` against `ubuntu-target`, 14:53:50 to 14:59:22 UTC
- **Severity:** Medium. Active attack attempts, no confirmed compromise
- **Outcome:** no SSH login from the attacker succeeded, and the webshell could not run because PHP is not installed
- **Also inside:** timeline, evidence sources, ATT&CK mapping, detection review and recommendations

## Repository layout

<details>
<summary><b>Show folder tree</b></summary>

```text
├── docs/
│   ├── architecture/                topology and data flow
│   ├── incident-report.md           Phase 7
│   ├── attack-coverage.md           ATT&CK before and after tuning
│   ├── roadmap.md                   next steps
│   ├── troubleshooting.md           problems, causes, fixes
│   ├── glossary.md                  terms used
│   ├── portfolio-summary.md         short project description
│   ├── notes/                       build notes per phase, teardown
│   └── screenshots/                 all from this lab
├── configs/                         Wazuh and Suricata changes
├── rules/                           custom Wazuh rules and logtest samples
├── evidence/test-results.md         attack simulation results
├── scripts/                         repo checks, run by GitHub Actions
├── CHANGELOG.md
├── SECURITY.md
└── LICENSE                          MIT
```

</details>

Every push runs automated [repo checks](scripts/README.md): broken links, rule file validity and secret patterns.

## More documentation

| Document | What is in it |
|---|---|
| [Build notes](docs/notes/README.md) | every phase step by step, with commands |
| [ATT&CK coverage](docs/attack-coverage.md) | how well each technique is detected, before and after tuning |
| [Troubleshooting](docs/troubleshooting.md) | problems hit during the build, causes and fixes |
| [Glossary](docs/glossary.md) | SIEM, IDS, FIM and other terms in one line each |
| [Roadmap](docs/roadmap.md) | what I would do next |
| [Teardown](docs/notes/teardown.md) | removing the lab and reclaiming disk space |

## Setup in short

**Before you start:** 16 GB RAM, about 80 GB free disk, CPU virtualization enabled, VirtualBox and Docker Desktop installed. RAM is tight with everything running at once.

<details>
<summary><b>Show setup steps</b></summary>

Full commands are in the phase notes. In order:

1. **VMs** (VirtualBox): Ubuntu Server 24.04 (2 vCPU, 2 GB) and Kali (2 vCPU, 2 GB), each with NIC 1 = NAT and NIC 2 = Host-Only `192.168.56.0/24`. Static IPs `.10` and `.20` without a gateway on the lab NIC. Key-only SSH. → [phase-1](docs/notes/phase-1.md)
2. **Wazuh** on the host: clone `wazuh-docker` at tag `v4.14.11`, generate certs, bind ports as in [`configs/wazuh/docker-compose-ports.yml`](configs/wazuh/docker-compose-ports.yml), put your own passwords in a local `.env` and `internal_users.yml`, then `docker compose up -d`. → [phase-2](docs/notes/phase-2.md)
3. **Agent** on Ubuntu: install `wazuh-agent=4.14.11-1` with `WAZUH_MANAGER=192.168.56.1`, then apply [`configs/wazuh/agent-ossec-additions.xml`](configs/wazuh/agent-ossec-additions.xml). → [phase-2](docs/notes/phase-2.md), [phase-3](docs/notes/phase-3.md)
4. **Suricata** on Ubuntu: `apt install suricata`, apply [`configs/suricata/suricata-changes.md`](configs/suricata/suricata-changes.md), run `suricata-update`. → [phase-3](docs/notes/phase-3.md)
5. **Custom rules**: copy `rules/local_rules.xml` to `/var/ossec/etc/rules/` in the manager container, check with `wazuh-analysisd -t`, then restart the manager. → [phase-5](docs/notes/phase-5.md)

**Check that it works:** the agent shows as `Active` in the dashboard, and creating a `.php` file in `/var/www/html` on the target raises alert 100100 within seconds. Delete the file afterwards.

</details>

## Limitations

- **Active Response (automatic blocking) was not implemented.** The planned design is in [phase-6 notes](docs/notes/phase-6.md), untested.
- A plain SYN port scan is still not detected.
- Rule 100110 misses attackers who already know a valid username. Rule 100100 misses webshells with other extensions (`.phtml`, `.php5`).
- One attacker, one target, short test windows. Real networks are noisier, so thresholds and levels would need tuning.
- Single-node Wazuh on a laptop: no high availability, and data is lost when the lab is deleted.

Next steps are tracked in the [roadmap](docs/roadmap.md).

## What I learned

- **A SIEM only sees what it is fed.** The biggest gap was not a missing rule but a log file nobody added (nginx).
- **Detected is not the same as noticed.** A command-injection attempt at level 3 sits in the same pile as protocol noise.
- **Prevention and detection work together.** Key-only SSH stopped the password attack before a single guess, but it also made the attempt quieter in the logs.
- **Test both ways.** A rule is only useful if it fires on the attack and stays quiet on normal activity.
- **Write down what you cannot prove.** The incident report separates facts from interpretation and assumption.

### Skills used

| Area | In this project |
|---|---|
| Detection | Wazuh rule syntax and correlation, Suricata, file integrity monitoring, OpenSearch queries |
| Analysis | alert triage, timeline building, MITRE ATT&CK mapping, incident writing |
| Infrastructure | Docker Compose, VirtualBox networking, Linux service config, SSH hardening |

## License

[MIT](LICENSE)
