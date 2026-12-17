# Suricata 7.0.3 changes on ubuntu-target

File: `/etc/suricata/suricata.yaml` (Ubuntu package default otherwise).

| Setting | Default | Lab value |
|---|---|---|
| `vars.address-groups.HOME_NET` | `[192.168.0.0/16,10.0.0.0/8,172.16.0.0/12]` | `"[192.168.56.0/24]"` |
| `af-packet[0].interface` | `eth0` | `enp0s8` (lab NIC, promiscuous in VirtualBox) |

```bash
sudo sed -i 's|^\(\s*HOME_NET:\).*|\1 "[192.168.56.0/24]"|' /etc/suricata/suricata.yaml
sudo sed -i 's|^  - interface: eth0|  - interface: enp0s8|' /etc/suricata/suricata.yaml
sudo suricata-update            # ET Open, 53,677 rules loaded
sudo systemctl restart suricata
```

Output `eve.json` is read by the Wazuh agent (see `../wazuh/agent-ossec-additions.xml`).
