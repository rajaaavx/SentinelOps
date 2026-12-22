# Phase 8 — Documentation and portfolio

**Status:** done.

## Repository checklist

| Check | How it was done |
|---|---|
| No secrets | `.env`, certificates and keys stay outside the repo. `.gitignore` blocks `*.env`, `*.pem`, `*.key`, SSH keys |
| No personal data | grep for names, paths and email before every push |
| No large files | VM disks, ISOs and archives ignored |
| Screenshots | all from this lab |
| Numbers | every count and time comes from logs or alerts. Nothing estimated is presented as measured |
| Setup can be followed | README "Setup in short" links to the detailed phase notes and config snippets |
| Limitations stated | README "Limitations", phase notes "Known limitations", roadmap |

## Commit style

One small change per commit, conventional prefixes (`docs:`, `feat:`, `test:`, `chore:`), pushed right away.

## Automated checks

Added after the project ended, so the checklist above does not depend on memory:

| Check | Script | Self-tested with |
|---|---|---|
| broken relative links and headings | `scripts/check_links.py` | a file with one missing file and one missing heading → both reported |
| rule file validity | `scripts/check_rules.py` | duplicate ID, level 20, ID outside local range, missing description/parent, broken XML → all reported |
| secrets in tracked files | `scripts/check_secrets.py` | `.env`, a private key header, `db_password = "..."` → reported; `${ADMIN_PASSWORD}` placeholder → not reported |

GitHub Actions runs all three on every push (`.github/workflows/checks.yml`). First run: passed in 16 s.
