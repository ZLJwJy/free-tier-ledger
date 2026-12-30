# Free Tier Ledger

[简体中文](README.zh-CN.md) · MIT License · Python 3.10+ · Zero dependencies

**Stop counting free resources you don't actually have.**

Indie developers collect free tiers the way browsers collect tabs: a GPU
notebook here, some API credits there, an always-free VM that still needs
card verification, a coupon expiring next week. The list grows, but half
of it was never claimed, is blocked on one annoying step, or quietly
expired months ago.

Free Tier Ledger is a tiny CLI that keeps the list honest. Every item is
in exactly one of three states:

| State | Meaning |
|---|---|
| `verified` | Claimed, checked, and usable right now (requires the date you last verified it) |
| `waiting` | Claimed or applied for, but blocked on a specific next action |
| `lead` | Just a tip, a post, or a plan. Nothing claimed yet. Not inventory. |

Every report shows all three counts **with the total as denominator**, so
"11 free resources" can never quietly mean "4 usable, 7 imaginary".

## Quick start

```sh
git clone https://github.com/ZLJwJy/free-tier-ledger
cd free-tier-ledger

python -m free_tier_ledger init ledger.json
python -m free_tier_ledger list ledger.json
python -m free_tier_ledger check ledger.json
python -m free_tier_ledger report ledger.json -o REPORT.md
```

Or install it:

```sh
pip install .
free-tier-ledger --help
```

## Adding your own resources

```sh
# A lead you saw in a post (not claimed yet -- and that's fine, as a lead)
python -m free_tier_ledger add ledger.json "Some API credits program" \
  --status lead --provider "Example AI" --category api-credits \
  --next-action "Read the official terms and check eligibility"

# Blocked on one step
python -m free_tier_ledger add ledger.json "Always-free VM" \
  --status waiting --quota "2 OCPU / 12 GB" \
  --next-action "Finish card verification, then create the instance"

# Actually claimed and checked today
python -m free_tier_ledger add ledger.json "GPU notebook hours" \
  --status verified --quota "36 GPU-hours" \
  --notes "Deducts time on launch; batch jobs before starting"
```

The ledger is plain JSON (`examples/ledger.example.json` shows the
format), so it diffs well in git and is easy to edit by hand.
`validate` checks it: a `verified` item without a `last_verified` date
or a `waiting` item without a `next_action` is rejected on purpose.

## Health checks

`check` flags four ways a free resource silently stops being real:

- **expired** -- the expiry date has passed (exit code 2, for cron/CI alerts)
- **expiring** -- expires within N days (default 14)
- **stuck** -- `waiting` for over N days (default 30): act on it, or
  demote it back to a lead. A month-old bookmark is not inventory.
- **stale** -- `verified` but not re-checked in over N days (default 30):
  free tiers get revoked, quotas get reset, regions fill up.

```sh
python -m free_tier_ledger check ledger.json --expiring-within 30
```

## Report

`report` renders Markdown grouped by state, with counts like
`Verified in use (4/11)` and a "Needs attention" section from the health
check -- handy for a weekly review or a repo you keep for your own
infrastructure notes.

## Why this exists

This started as a personal ledger for juggling free compute (GPU
notebooks, always-free VMs, cloud coupons, API credit programs) across a
dozen providers. The three-state rule came from repeatedly discovering
that "resources I have" and "resources I once read about" had merged
into one optimistic list. The tool is deliberately boring: one JSON
file, no accounts, no telemetry, no network calls.

## Development

```sh
python -m unittest discover -s tests -v
```

Issues and pull requests welcome. If a provider's free tier changed and
your ledger caught it, that's exactly the kind of report this project
wants to hear about.

## License

MIT
