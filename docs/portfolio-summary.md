# Portfolio summary

Short descriptions of the project for a CV or profile. All numbers come from this lab.

**One line**

Built a home SOC lab with Wazuh SIEM, Suricata IDS and file integrity monitoring, simulated 4 attack techniques from Kali, found 5 detection gaps, and closed 3 of them with a log source fix and 4 custom rules.

**Bullet points**

- Deployed Wazuh 4.14.11 (manager, indexer, dashboard) in Docker and hardened it: ports bound to loopback or the lab network only, all default credentials replaced.
- Integrated Suricata 7.0.3 (53,677 ET Open rules) and realtime FIM into Wazuh on an Ubuntu web server.
- Ran port scan, SSH login attempts, web vulnerability scan and webshell scenarios mapped to MITRE ATT&CK (T1046, T1110, T1595.002, T1505.003), and documented both detections and misses.
- Wrote 4 custom Wazuh rules (webshell in web root, login after username guessing, Suricata severity mapping), validated with positive/negative live tests, plus `wazuh-logtest` for the SSH and Suricata rules. A re-run web scan went from 30 alerts at level 3 to alerts at level 10 and 15.
- Wrote an incident report with timeline, ATT&CK mapping and a clear split between observation, interpretation and assumption.

**Not claimed:** Active Response was designed but not implemented.
