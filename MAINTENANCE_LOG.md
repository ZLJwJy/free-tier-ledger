# Maintenance log

Real-world usage notes from maintaining a private free-tier ledger with this
tool. Entries are anonymized: no account names, emails, account IDs, or
private ledger contents are published here — only aggregate counts and
lessons that apply to any user.

## 2026-12-31

- Ran the ledger against a real private inventory of 13 free resources:
  **5 verified in use, 6 waiting on an action, 2 lead only** (13 total).
- `check` reported nothing expired, expiring, stale, or stuck.
- Two newly verified items were promoted from `waiting`/`lead` to `verified`
  only after an actual end-to-end run, not on signup alone. This is the
  three-state rule working as intended: claimed is not verified.
- One item whose re-verification could not be completed kept its previous
  `last_verified` date instead of being silently refreshed. A failed check
  must never masquerade as a fresh verification.
- Test suite re-run before publishing this entry: 8 tests, all passing.

## 2026-12-30

- Initial release (0.1.0) published after building the tool from a real
  personal workflow: tracking free compute tiers, credits, and trials
  across multiple providers in one plain-JSON ledger.
- First real inventory recorded the same day: 11 items
  (4 verified / 5 waiting / 2 lead), reported with the denominator so
  "how much is actually usable" stays honest.
