# Configs

Only the **changes** made to default configs are kept here, not full files. Full files would hold certificates, passwords and host-specific values.

| File | Applies to | Phase |
|---|---|---|
| [`wazuh/docker-compose-ports.yml`](wazuh/docker-compose-ports.yml) | port bindings in `wazuh-docker` single-node compose | 2 |
| [`wazuh/agent-ossec-additions.xml`](wazuh/agent-ossec-additions.xml) | FIM, Suricata and nginx log collection on the agent | 3, 5 |
| [`suricata/suricata-changes.md`](suricata/suricata-changes.md) | `HOME_NET`, capture interface, rule update | 3 |

Not here on purpose: `.env`, `internal_users.yml`, certificates, `wazuh.yml`. They stay outside any repository.
