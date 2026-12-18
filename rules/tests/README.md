# Rule test samples

Sample log lines used to dry-run the custom rules with `wazuh-logtest` before restarting the manager. IPs `.98` and `.99` are fake.

```bash
docker cp rules/tests/logtest-samples.txt single-node-wazuh.manager-1:/tmp/samples.txt
docker exec single-node-wazuh.manager-1 sh -c '/var/ossec/bin/wazuh-logtest < /tmp/samples.txt'
```

| Line | Expected rule |
|---|---|
| 1. SSH success from .98, no prior failure | 5715 (negative test for 100110) |
| 2. invalid user from .99 | 5710 |
| 3. SSH success from .99 | **100110** |
| 4. Suricata alert, severity 1 | **100120** |
| 5. Suricata alert, severity 3 | 86601 (negative test for 100120) |

FIM rules 100100/100101 cannot be fed through logtest the same way, so they were tested live (see `docs/notes/phase-5.md`).
