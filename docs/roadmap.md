# Roadmap

Work that would come next if the lab is rebuilt. Each item comes from a gap found in testing.

| Priority | Item | Why | Found in |
|---|---|---|---|
| 1 | Active Response: `firewall-drop` for the attacker IP on rule 100110 / 5712, short timeout | containment was only described, never tested | incident report §7 |
| 2 | Plain SYN port scan detection (Suricata threshold rule or flow-based rule) | `nmap -sS` raised nothing | P1 |
| 3 | Extend 100100 to `.phtml`, `.php5`, `.phar` and test it | webshells with other extensions are missed | phase 5 §6 |
| 4 | Rule for repeated pre-auth disconnects of a valid user | attempts on `socadmin` were silent | P2 |
| 5 | Correlation rule: many Suricata alerts from one IP in a short window | 30 separate alerts, no single incident | P3 |
| 6 | Rule for requests to `.php` files in the web root that return 200 | the webshell request raised nothing | P4 |
| 7 | Agent enrollment password on port 1515 | any lab host could enroll | phase 2 limitations |
| 8 | Re-run P1 and P4 after tuning | their after-state is not measured yet | re-test section |

Every item must be tested positive and negative before it is marked done, same as Phase 5.
