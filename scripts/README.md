# Scripts

Repository checks. Python 3 standard library only, no install needed. They also run in GitHub Actions on every push (`.github/workflows/checks.yml`).

| Script | Checks | Run |
|---|---|---|
| `check_links.py` | every relative Markdown link points to an existing file and heading | `python scripts/check_links.py` |
| `check_rules.py` | `rules/local_rules.xml` is valid XML, IDs unique and in 100000–120000, level 0–15, each rule has a description and a parent | `python scripts/check_rules.py` |
| `check_secrets.py` | tracked files contain no private keys, tokens, password assignments or bcrypt hashes, and no `.env`/key files | `python scripts/check_secrets.py` |

Exit code 0 = clean, 1 = problems found.

Limits: `check_rules.py` does not replace `wazuh-analysisd -t` on the manager, and `check_secrets.py` is pattern based, so it can miss a secret that matches no pattern.
