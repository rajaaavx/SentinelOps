# Data flow

How an event on the target becomes an alert on the dashboard.

```mermaid
flowchart LR
    subgraph ubuntu["ubuntu-target"]
        sshd["sshd → journald"]
        nginx["nginx access/error.log"]
        fim["FIM realtime /var/www"]
        sur["Suricata (enp0s8) → eve.json"]
        agent["Wazuh agent"]
        sshd --> agent
        nginx --> agent
        fim --> agent
        sur --> agent
    end
    subgraph host["Wazuh in Docker (host)"]
        mgr["manager<br/>decoders → rules → alerts"]
        idx["indexer<br/>wazuh-alerts-*"]
        dash["dashboard<br/>https://127.0.0.1"]
        mgr --> idx --> dash
    end
    agent -- "1514/tcp (encrypted)" --> mgr
```

| Step | Example |
|---|---|
| Log line | `Invalid user admin from 192.168.56.20 port 49306` |
| Decoder | program `sshd`, `srcuser=admin`, `srcip=192.168.56.20` |
| Rule | 5710 "Attempt to login using a non-existent user", level 5 |
| Custom child rule (if it matches) | e.g. 100110 when a login from the same IP follows |
| Indexer | stored in `wazuh-alerts-4.x-YYYY.MM.DD` |
| Dashboard | Threat Hunting → Events |
