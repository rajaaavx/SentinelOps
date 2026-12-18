# Troubleshooting index

Problems hit while building the lab, with the cause and the fix. Details are in the linked phase notes.

| Symptom | Cause | Fix | Where |
|---|---|---|---|
| VirtualBox: "same UUID as an existing virtual machine" | imported disk kept the UUID of a registered one | give the disk a new UUID | [phase-1](notes/phase-1.md#troubleshooting-same-uuid-as-an-existing-virtual-machine) |
| `ssh-keyscan` returned nothing | Windows OpenSSH 9.5 cannot negotiate Kali's newest key exchange | use the full `ssh` client to trust the host key | [phase-1](notes/phase-1.md#troubleshooting-ssh-keyscan-returned-nothing) |
| terminal stuck at `dquote>` | unclosed quote in a pasted command | Ctrl+C, then retype with matching quotes | [phase-1](notes/phase-1.md#troubleshooting-terminal-stuck-at-dquote) |
| Ubuntu installer hung at "Loading essential drivers" | VM disk never written | change VM settings and reinstall | [phase-1](notes/phase-1.md#troubleshooting-installer-hung-at-loading-essential-drivers) |
| Docker Desktop would not start | engine pipe missing | start Docker Desktop, wait for the engine | [phase-2](notes/phase-2.md#troubleshooting-docker-desktop-would-not-start) |
| config change had no effect | file edited in the editor but never saved | check `diff` against the backup before restarting | [phase-3](notes/phase-3.md#troubleshooting-config-edit-not-saved) |
| Suricata failed right after install | default config listens on `eth0`, which does not exist | set the af-packet interface to `enp0s8` | [phase-3](notes/phase-3.md#troubleshooting-service-failed-right-after-install) |
| Wazuh agent would not start after an edit | shell quoting broke the XML in `ossec.conf` | restore the backup, redo the edit without nested quotes | phase 3 |
| evidence file blocked by Windows Defender | file contained a literal PHP webshell sample | describe payloads instead of pasting them | [test-results](../evidence/test-results.md) |
| Kali clock days behind after resume | VM restored from saved state | `sudo systemctl restart systemd-timesyncd` | phase 4 |
| dashboard showed no events | query typed but not submitted | press Enter or Refresh | phase 3 |

## General lessons

- Back up every config file before editing it, and `diff` after.
- Validate before restarting: `wazuh-analysisd -t` for Wazuh, `suricata -T` for Suricata.
- After resuming VMs, check the clocks first. Timelines depend on them.
