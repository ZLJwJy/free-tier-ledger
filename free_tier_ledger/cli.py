"""Command line interface for Free Tier Ledger (zero dependencies)."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from . import __version__
from .core import STATUSES, Item, Ledger, LedgerError, health_check, render_markdown

SAMPLE = {
    "items": [
        {
            "name": "Example GPU notebook",
            "provider": "Example Cloud",
            "category": "compute",
            "status": "verified",
            "quota": "36 GPU-hours",
            "expires_at": "",
            "last_verified": "2026-01-01",
            "waiting_since": "",
            "next_action": "",
            "url": "https://example.com/notebooks",
            "notes": "Starts deducting time on launch; batch jobs first.",
        },
        {
            "name": "Example always-free VM",
            "provider": "Example Cloud",
            "category": "compute",
            "status": "waiting",
            "quota": "2 OCPU / 12 GB",
            "expires_at": "",
            "last_verified": "",
            "waiting_since": "2026-01-01",
            "next_action": "Finish card verification, then create the instance",
            "url": "",
            "notes": "",
        },
        {
            "name": "Example API credits program",
            "provider": "Example AI",
            "category": "api-credits",
            "status": "lead",
            "quota": "unknown",
            "expires_at": "",
            "last_verified": "",
            "waiting_since": "",
            "next_action": "Read the official terms and check eligibility",
            "url": "",
            "notes": "Saw it in a post; not claimed, do not count as inventory.",
        },
    ]
}


def _load(path: str) -> Ledger:
    return Ledger.load(path)


def cmd_init(args: argparse.Namespace) -> int:
    path = Path(args.file)
    if path.exists() and not args.force:
        print(f"{path} already exists (use --force to overwrite)", file=sys.stderr)
        return 1
    ledger = Ledger(items=[Item.from_dict(r, i + 1) for i, r in enumerate(SAMPLE["items"])])
    ledger.save(path)
    print(f"Wrote sample ledger to {path}")
    print(ledger.summary_line())
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    path = Path(args.file)
    ledger = _load(args.file) if path.exists() else Ledger()
    today = date.today().isoformat()
    item = Item.from_dict(
        {
            "name": args.name,
            "provider": args.provider,
            "category": args.category,
            "status": args.status,
            "quota": args.quota,
            "expires_at": args.expires_at,
            "last_verified": args.last_verified or (today if args.status == "verified" else ""),
            "waiting_since": today if args.status == "waiting" else "",
            "next_action": args.next_action,
            "url": args.url,
            "notes": args.notes,
        },
        len(ledger.items) + 1,
    )
    if any(i.name.lower() == item.name.lower() for i in ledger.items):
        print(f"an item named {item.name!r} already exists", file=sys.stderr)
        return 1
    ledger.items.append(item)
    ledger.save(path)
    print(f"Added {item.name!r} ({item.status})")
    print(ledger.summary_line())
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    ledger = _load(args.file)
    print(ledger.summary_line())
    for item in ledger.items:
        if args.status and item.status != args.status:
            continue
        extra = f" [{item.quota}]" if item.quota else ""
        print(f"- ({item.status}) {item.name}{extra}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    ledger = _load(args.file)
    text = render_markdown(ledger)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"Wrote report to {args.output}")
    else:
        print(text)
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    ledger = _load(args.file)
    findings = health_check(
        ledger,
        expiring_within_days=args.expiring_within,
        stale_after_days=args.stale_after,
        stuck_after_days=args.stuck_after,
    )
    print(ledger.summary_line())
    if not findings:
        print("Nothing expired, expiring, stale or stuck.")
        return 0
    for f in findings:
        print(f"[{f.level}] {f.item}: {f.message}")
    # Non-zero exit so cron/CI can alert on expired items specifically.
    return 2 if any(f.level == "expired" for f in findings) else 0


def cmd_validate(args: argparse.Namespace) -> int:
    ledger = _load(args.file)
    print(f"OK: {args.file}")
    print(ledger.summary_line())
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="free-tier-ledger",
        description=(
            "Track free tiers, credits and quotas with honest states: "
            "verified in use / waiting on an action / lead only."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="write a sample ledger")
    p.add_argument("file", nargs="?", default="ledger.json")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("add", help="add an item to a ledger")
    p.add_argument("file")
    p.add_argument("name")
    p.add_argument("--status", choices=STATUSES, default="lead")
    p.add_argument("--provider", default="")
    p.add_argument("--category", default="")
    p.add_argument("--quota", default="")
    p.add_argument("--expires-at", default="", help="YYYY-MM-DD")
    p.add_argument("--last-verified", default="", help="YYYY-MM-DD")
    p.add_argument("--next-action", default="")
    p.add_argument("--url", default="")
    p.add_argument("--notes", default="")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("list", help="list items with the three-count summary")
    p.add_argument("file")
    p.add_argument("--status", choices=STATUSES)
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("report", help="render a Markdown report")
    p.add_argument("file")
    p.add_argument("-o", "--output", default="")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("check", help="flag expired/expiring/stale/stuck items")
    p.add_argument("file")
    p.add_argument("--expiring-within", type=int, default=14)
    p.add_argument("--stale-after", type=int, default=30)
    p.add_argument("--stuck-after", type=int, default=30)
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("validate", help="validate a ledger file")
    p.add_argument("file")
    p.set_defaults(func=cmd_validate)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except LedgerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
