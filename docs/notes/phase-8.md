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
