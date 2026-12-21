# Phase 6 — Active Response (not implemented)

**Status:** not done. The lab was removed before this phase. This page records the planned design so it can be built later. **Nothing here was tested.**

## Detection vs response

Detection raises an alert. Response acts on it, for example by blocking the source IP. A wrong response can lock out the admin, so it needs more care than a rule.

## Planned design

| Decision | Plan | Reason |
|---|---|---|
| Command | `firewall-drop` (built into the Wazuh agent on Linux) | adds an iptables/nftables drop for the source IP |
| Trigger | rule 5712 (SSH brute force) and custom 100110 | clear attacker behaviour, low false-positive rate |
| Where it runs | `local`, on the Ubuntu agent only | never on the Windows host |
| Timeout | 120 s at first | a mistake fixes itself quickly |
| Allow list | `192.168.56.1` (host and Wazuh manager), `127.0.0.1` | must never block the admin or the manager |

Planned manager config (untested):

```xml
<ossec_config>
  <active-response>
    <command>firewall-drop</command>
    <location>local</location>
    <rules_id>5712,100110</rules_id>
    <timeout>120</timeout>
  </active-response>
</ossec_config>
```

## Planned test

1. Snapshot the Ubuntu VM.
2. From Kali, trigger the rule at small scale.
3. Check from Kali that SSH and HTTP to `.10` now time out.
4. Record time from triggering event to verified block.
5. Check from the host that admin SSH still works.
6. Wait for the timeout and check that Kali can connect again.

## Rollback

- Remove the `<active-response>` block and restart the manager.
- On the agent, list and delete leftover drop rules (`sudo iptables -L INPUT -n --line-numbers`, then `sudo iptables -D INPUT <n>`).
- Worst case: restore the VM snapshot from the VirtualBox console, which does not depend on SSH.
