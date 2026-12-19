# Custom Wazuh rules

`local_rules.xml` holds the custom rules from Phase 5. IDs 100100–100199 are used, inside the 100000+ range Wazuh reserves for local rules.

| ID | Level | Parent | Purpose |
|---|---|---|---|
| 100100 | 12 | 554 | new `.php` file under `/var/www` |
| 100101 | 10 | 550 | `.php` file under `/var/www` modified |
| 100110 | 10 | 5715 + 5710 | SSH login after a non-existent-user attempt from the same IP within 300 s |
| 100120 | 10 | 86601 | Suricata alert with signature severity 1 |

## Deploy

```bash
M=single-node-wazuh.manager-1
docker exec $M cp -p /var/ossec/etc/rules/local_rules.xml /var/ossec/etc/rules/local_rules.xml.bak
docker cp rules/local_rules.xml $M:/var/ossec/etc/rules/local_rules.xml
docker exec $M chown wazuh:wazuh /var/ossec/etc/rules/local_rules.xml
docker exec $M /var/ossec/bin/wazuh-analysisd -t      # must exit 0
docker exec $M /var/ossec/bin/wazuh-control restart
```

Rollback: copy `local_rules.xml.bak` back and restart.

## Test

Dry run with [`tests/logtest-samples.txt`](tests/README.md), then live tests as in [phase-5 notes](../docs/notes/phase-5.md#5-live-tests-2026-12-17-1506-1508-utc).
