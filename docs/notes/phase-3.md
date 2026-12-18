# Phase 3 — File integrity monitoring and Suricata

**Goal:** detect file changes and network activity on the Ubuntu target, and see both in Wazuh.
**Status:** done

Two new data sources on `ubuntu-target` (192.168.56.10):

| Source | Watches | Example of what it catches |
|---|---|---|
| FIM (built into the Wazuh agent) | file changes | a webshell dropped into the web root, a changed SSH config |
| Suricata (network IDS) | packets on the lab interface | port scans, web exploits, attack tool traffic |

Suricata only writes its own log (`eve.json`). The Wazuh agent reads that file and forwards it to the manager, which turns matching events into alerts:

```
packets -> Suricata (enp0s8) -> /var/log/suricata/eve.json -> wazuh-agent -> manager -> dashboard
```

## 1. Web server on the target

```bash
sudo apt-get install -y nginx
```

nginx 1.24 is active, enabled at boot, and reachable from the host at `http://192.168.56.10`. It provides `/var/www` for FIM, and a target for the Phase 4 attacks.

## 2. File integrity monitoring

The default agent config scans `/etc`, `/usr/bin`, `/usr/sbin`, `/bin`, `/sbin` and `/boot` every 12 hours, with no real-time monitoring and nothing under `/var/www`. A file dropped in the web root could go unnoticed for half a day.

Line added to the `<syscheck>` block of `/var/ossec/etc/ossec.conf` (backup kept as `ossec.conf.bak-before-fim`):

```xml
<directories realtime="yes" report_changes="yes">/var/www</directories>
```

- `realtime` reports a change as soon as it happens.
- `report_changes` stores a diff for text files, so the alert shows what was changed.

`/etc` stays on the 12-hour scan, which is enough for this lab.

Agent log after restart:

```
(6003): Monitoring path: '/var/www', with options '... | report_changes | realtime'
(6012): Real-time file integrity monitoring started.
```

### Test

A harmless test file in the web root was created, then modified, then deleted:

```bash
echo "versi 1" | sudo tee /var/www/html/fim-test.txt
echo "versi 2 - disisipin penyerang" | sudo tee -a /var/www/html/fim-test.txt
sudo rm /var/www/html/fim-test.txt
```

| Action | Rule | Level |
|---|---|---|
| created | 554 File added to the system | 5 |
| modified | 550 Integrity checksum changed | 7 |
| deleted | 553 File deleted | 7 |

The 550 alert carried the diff of the change:

```
"diff": "1a2\n> versi 2 - disisipin penyerang\n"
```

Each action was also preceded by rule 5402 (`Successful sudo to ROOT executed`) from the auth log. FIM shows which file changed, and the auth log shows who ran the command at the same time.

![FIM events](../screenshots/phase3-fim-events.png)

### Troubleshooting: config edit not saved

The first `nano` edit was never written to disk, but the agent was restarted anyway, so nothing changed. Always check the file after editing it (`grep`, `tail`, or `ls -l` for the modification time).

A second attempt that went through PowerShell mangled the nested quotes. That broke the XML and the agent failed to start. It was restored from the backup in seconds. Lesson: back up config files before editing them, and avoid nested quoting across shells.

## 3. Suricata

Ubuntu repository package (no extra repo needed):

```bash
sudo apt-get install -y suricata suricata-update
# This is Suricata version 7.0.3 RELEASE
```

### Troubleshooting: service failed right after install

```
Error: af-packet: eth0: failed to find interface: No such device
Warning: 1 rule files specified, but no rules were loaded!
```

There were two causes:
- The default config captures on `eth0`, which does not exist on this VM. The interfaces are `enp0s3` (NAT) and `enp0s8` (lab).
- The package ships no rules.

This is why the lab rules say not to assume Suricata sees all traffic.

### Configuration

Changes in `/etc/suricata/suricata.yaml` (backup `suricata.yaml.bak`):

| Setting | Default | Lab value | Why |
|---|---|---|---|
| `HOME_NET` | `[192.168.0.0/16,10.0.0.0/8,172.16.0.0/12]` | `[192.168.56.0/24]` | many rules match "outside -> HOME_NET" |
| af-packet `interface` | `eth0` | `enp0s8` | capture the lab network, where Kali will attack from |

```bash
sudo sed -i 's|^\(\s*HOME_NET:\).*|\1 "[192.168.56.0/24]"|' /etc/suricata/suricata.yaml
sudo sed -i 's|^  - interface: eth0|  - interface: enp0s8|' /etc/suricata/suricata.yaml
```

`diff` against the backup showed that the second `sed` also changed the `pcap` and `pfring` sections. Those capture modes are not used, so the change is harmless. Still check `sed` edits with `diff`, because it changes every matching line.

### Rules

```bash
sudo suricata-update
```

`suricata-update` downloads detection rules. It does not update the Suricata program. The source is the free ET Open set, written to `/var/lib/suricata/rules/suricata.rules`, which matches `default-rule-path` in the config.

```
53677 rules successfully loaded, 0 rules failed
enp0s8: creating 2 threads ... Engine started.
```

Memory: Suricata uses about 550 MB RSS on the 2 GB VM, leaving about 1 GB free.

Within minutes `eve.json` already showed lab traffic, for example the SSH session from the host:

```json
{"in_iface":"enp0s8","event_type":"ssh","src_ip":"192.168.56.1", ...}
```

## 4. Suricata into Wazuh

A new block was appended to the end of the agent's `ossec.conf` (backup `ossec.conf.bak-before-suricata`). `ossec.conf` may hold several `<ossec_config>` blocks, so no existing lines had to be edited:

```xml
<ossec_config>
  <localfile>
    <log_format>json</log_format>
    <location>/var/log/suricata/eve.json</location>
  </localfile>
</ossec_config>
```

```
wazuh-logcollector: INFO: (1950): Analyzing file: '/var/log/suricata/eve.json'.
```

### Test

The test traffic had to cross `enp0s8`. A request to the internet goes out through NAT (`enp0s3`) and Suricata would never see it.

Rule used, present and enabled in the ET Open set:

```
alert ip any any -> any any (msg:"GPL ATTACK_RESPONSE id check returned root"; content:"uid=0|28|root|29|"; sid:2100498; ...)
```

`uid=0(root)` is what the `id` command prints for root. An attacker who just got a shell often runs `id` first, so seeing it on the wire is suspicious.

```bash
# on Ubuntu: a web file that looks like root's `id` output
echo "uid=0(root) gid=0(root) groups=0(root)" | sudo tee /var/www/html/id-test.txt
```

```powershell
# on the host, over the lab network
curl.exe http://192.168.56.10/id-test.txt
```

Timeline (UTC):

| Time | Source | Event |
|---|---|---|
| 14:23:23 | Wazuh FIM | 554 File added: `id-test.txt` |
| 14:23:23 | Wazuh auth | 5402 sudo to root |
| 14:31:46 | nginx | `192.168.56.1 GET /id-test.txt 200` |
| 14:31:46 | Suricata | `GPL ATTACK_RESPONSE id check returned root` on `enp0s8` |
| 14:31:46 | Wazuh | **86601** `Suricata: Alert - GPL ATTACK_RESPONSE id check returned root`, agent `ubuntu-target` |

![Suricata alert in Wazuh](../screenshots/phase3-suricata-alert-in-wazuh.jpg)

### Suricata log vs Wazuh alert

| | Suricata `eve.json` | Wazuh alert |
|---|---|---|
| Content | every network event (flow, dns, http, ssh) plus IDS alerts | only events that match a Wazuh rule, with a level |
| Location | one file on the sensor | central, searchable, alongside FIM and auth logs from the same host |
| Use | raw detail for deep investigation | triage and correlation across sources |

Note: in the dashboard, typing a query is not enough. Press Enter or Refresh, or the results area stays empty.

## Known limitations

- Suricata runs in IDS mode (alert only), not IPS. It does not block traffic.
- Rules are updated manually with `suricata-update`. In production this would run on a daily schedule.
- Suricata sees only the Host-Only lab interface. Traffic through NAT (`enp0s3`) is not inspected.
- `/var/www/html/id-test.txt` was left in the web root as a test artifact. It was removed after Phase 4 (FIM 553).
