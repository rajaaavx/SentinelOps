# Phase 7 — Incident analysis method

**Status:** done. Report: [docs/incident-report.md](../incident-report.md).

## How the report was built

1. **Pick the scope.** All activity from `192.168.56.20` on 2026-12-17, 14:53:50 – 14:59:22 UTC.
2. **Collect evidence** from each source separately: Wazuh alerts, Suricata `eve.json`, sshd log, FIM, nginx `access.log`.
3. **Build the timeline** from actual timestamps only. Where a time was derived (e.g. from the attempt interval) it is marked `≈`.
4. **Map to ATT&CK** only where the evidence shows the technique. Attempts that could not succeed are marked "attempt", with a confidence level.
5. **Separate** observations (facts in the data), interpretations (what they likely mean) and assumptions (what cannot be proven).
6. **Review detection:** for every step, was there an alert, at what level, and why not if missing.
7. **Recommend** fixes that follow from the findings, and list what the data cannot answer.

## Decisions worth noting

- The webshell file was planted by an admin session, not by the attacker IP. The report says so instead of implying an upload happened.
- T1078 Valid Accounts was **not** mapped: no login from the attacker succeeded.
- Severity was set to Medium: active attempts, no confirmed impact.
