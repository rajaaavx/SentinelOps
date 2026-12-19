# Glossary

Short definitions of the terms used in this repository.

| Term | Meaning here |
|---|---|
| **SOC** | Security Operations Center: the team and tools that watch systems for attacks |
| **SIEM** | collects logs from many machines, matches rules, raises alerts. Here: Wazuh |
| **IDS** | Intrusion Detection System: inspects network traffic for known attack patterns. Here: Suricata. Alerts only, does not block |
| **FIM** | File Integrity Monitoring: reports when watched files are added, changed or deleted |
| **Agent** | Wazuh program on the monitored server that ships logs and FIM events to the manager |
| **Decoder** | Wazuh step that splits a raw log line into fields (user, source IP, ...) |
| **Rule / rule ID** | condition on decoded fields. When it matches, Wazuh creates an alert with that ID |
| **Rule level** | severity 0–15. 0 = never alert, 12+ = high |
| **Parent / child rule** | a child (`if_sid`) is checked only after its parent matched, and replaces it in the alert |
| **Correlation** | a rule that needs an earlier event too (`if_matched_sid`, `timeframe`, `same_source_ip`) |
| **ET Open** | free Suricata signature set from Emerging Threats |
| **eve.json** | Suricata's JSON event log, read by the Wazuh agent |
| **False positive** | alert on harmless activity |
| **False negative** | attack that raised no alert |
| **MITRE ATT&CK** | public catalogue of attacker techniques, e.g. T1046 Network Service Discovery |
| **Active Response** | Wazuh feature that runs an action, such as a firewall block, when a rule fires. Not implemented in this lab |
| **Host-Only network** | VirtualBox network only the host and the VMs can reach, no internet |
