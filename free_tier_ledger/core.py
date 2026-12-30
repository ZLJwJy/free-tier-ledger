"""Core ledger logic: loading, validation, three-count summary, health checks.

The whole point of this tool is one rule: a free resource you merely
*heard about* or *applied for* is not a resource you *have*.  Every item
therefore carries one of three honest states:

- ``verified``  -- claimed, checked, and actually usable right now
- ``waiting``   -- claimed or applied for, but blocked on an action
                   (yours or someone else's) before it can be used
- ``lead``      -- just a tip, a post, or a plan; nothing claimed yet

Reports always show all three counts with the total as denominator, so
"11 free resources" can never quietly mean "4 usable, 7 imaginary".
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

STATUSES = ("verified", "waiting", "lead")
STATUS_LABELS = {
    "verified": "Verified in use",
    "waiting": "Waiting on an action",
    "lead": "Lead only",
}


class LedgerError(ValueError):
    """Raised when a ledger file is malformed."""


@dataclass
class Item:
    name: str
    provider: str = ""
    category: str = ""
    status: str = "lead"
    quota: str = ""
    expires_at: str = ""       # ISO date, "" = no known expiry
    last_verified: str = ""    # ISO date of last real check
    waiting_since: str = ""    # ISO date the item entered "waiting"
    next_action: str = ""
    url: str = ""
    notes: str = ""

    @classmethod
    def from_dict(cls, raw: dict[str, Any], index: int) -> "Item":
        if not isinstance(raw, dict):
            raise LedgerError(f"item #{index} is not an object")
        name = str(raw.get("name", "")).strip()
        if not name:
            raise LedgerError(f"item #{index} has no name")
        status = str(raw.get("status", "lead")).strip().lower()
        if status not in STATUSES:
            raise LedgerError(
                f"{name!r}: status must be one of {STATUSES}, got {status!r}"
            )
        item = cls(name=name, status=status)
        for key in (
            "provider", "category", "quota", "expires_at", "last_verified",
            "waiting_since", "next_action", "url", "notes",
        ):
            value = raw.get(key, "")
            if value is None:
                value = ""
            if not isinstance(value, str):
                raise LedgerError(f"{name!r}: {key} must be a string")
            setattr(item, key, value.strip())
        for key in ("expires_at", "last_verified", "waiting_since"):
            value = getattr(item, key)
            if value:
                parse_date(value, f"{name!r}: {key}")
        if status == "verified" and not item.last_verified:
            raise LedgerError(
                f"{name!r}: 'verified' items need last_verified "
                "(the date you actually checked it works)"
            )
        if status == "waiting" and not item.next_action:
            raise LedgerError(
                f"{name!r}: 'waiting' items need next_action "
                "(what exactly is it blocked on?)"
            )
        return item

    def to_dict(self) -> dict[str, str]:
        return {
            "name": self.name,
            "provider": self.provider,
            "category": self.category,
            "status": self.status,
            "quota": self.quota,
            "expires_at": self.expires_at,
            "last_verified": self.last_verified,
            "waiting_since": self.waiting_since,
            "next_action": self.next_action,
            "url": self.url,
            "notes": self.notes,
        }


def parse_date(value: str, context: str = "date") -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise LedgerError(f"{context}: expected YYYY-MM-DD, got {value!r}") from exc


@dataclass
class Ledger:
    items: list[Item] = field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path) -> "Ledger":
        path = Path(path)
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise LedgerError(f"ledger not found: {path}") from exc
        except json.JSONDecodeError as exc:
            raise LedgerError(f"{path} is not valid JSON: {exc}") from exc
        if isinstance(raw, dict):
            raw_items = raw.get("items")
            if not isinstance(raw_items, list):
                raise LedgerError('ledger object must contain an "items" list')
        elif isinstance(raw, list):
            raw_items = raw
        else:
            raise LedgerError("ledger must be a JSON object or list")
        items = [Item.from_dict(r, i + 1) for i, r in enumerate(raw_items)]
        names = [i.name.lower() for i in items]
        dupes = sorted({n for n in names if names.count(n) > 1})
        if dupes:
            raise LedgerError(f"duplicate item names: {', '.join(dupes)}")
        return cls(items=items)

    def save(self, path: str | Path) -> None:
        payload = {"items": [i.to_dict() for i in self.items]}
        Path(path).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    def counts(self) -> dict[str, int]:
        result = {status: 0 for status in STATUSES}
        for item in self.items:
            result[item.status] += 1
        result["total"] = len(self.items)
        return result

    def summary_line(self) -> str:
        c = self.counts()
        return (
            f"{c['total']} total: {c['verified']} verified in use, "
            f"{c['waiting']} waiting on an action, {c['lead']} lead only"
        )


@dataclass
class Finding:
    level: str   # "expired" | "expiring" | "stale" | "stuck"
    item: str
    message: str


def health_check(
    ledger: Ledger,
    today: date | None = None,
    expiring_within_days: int = 14,
    stale_after_days: int = 30,
    stuck_after_days: int = 30,
) -> list[Finding]:
    """Flag expired/expiring quotas, stale verifications, stuck waits.

    A ``waiting`` item blocked longer than ``stuck_after_days`` is flagged
    for demotion back to ``lead``: if nobody has acted in a month, it is
    a bookmark, not inventory.
    """
    today = today or date.today()
    findings: list[Finding] = []
    for item in ledger.items:
        if item.expires_at:
            expires = parse_date(item.expires_at)
            delta = (expires - today).days
            if delta < 0:
                findings.append(Finding(
                    "expired", item.name,
                    f"expired {-delta} day(s) ago ({item.expires_at})",
                ))
            elif delta <= expiring_within_days:
                findings.append(Finding(
                    "expiring", item.name,
                    f"expires in {delta} day(s) ({item.expires_at})",
                ))
        if item.status == "verified" and item.last_verified:
            age = (today - parse_date(item.last_verified)).days
            if age > stale_after_days:
                findings.append(Finding(
                    "stale", item.name,
                    f"last verified {age} day(s) ago; re-check before "
                    "counting on it",
                ))
        if item.status == "waiting" and item.waiting_since:
            age = (today - parse_date(item.waiting_since)).days
            if age > stuck_after_days:
                findings.append(Finding(
                    "stuck", item.name,
                    f"waiting {age} day(s) on: {item.next_action} "
                    "-- act on it or demote it back to a lead",
                ))
    order = {"expired": 0, "expiring": 1, "stuck": 2, "stale": 3}
    findings.sort(key=lambda f: (order[f.level], f.item.lower()))
    return findings


def render_markdown(ledger: Ledger, today: date | None = None) -> str:
    today = today or date.today()
    c = ledger.counts()
    lines = [
        f"# Free tier ledger ({today.isoformat()})",
        "",
        f"**{c['total']} total: {c['verified']} verified in use, "
        f"{c['waiting']} waiting on an action, {c['lead']} lead only.**",
        "",
    ]
    for status in STATUSES:
        group = [i for i in ledger.items if i.status == status]
        lines.append(f"## {STATUS_LABELS[status]} ({len(group)}/{c['total']})")
        lines.append("")
        if not group:
            lines.append("_None._")
            lines.append("")
            continue
        for item in group:
            title = f"[{item.name}]({item.url})" if item.url else item.name
            bits = [b for b in (item.provider, item.category, item.quota) if b]
            line = f"- **{title}**"
            if bits:
                line += " -- " + " · ".join(bits)
            lines.append(line)
            detail = []
            if item.expires_at:
                detail.append(f"expires {item.expires_at}")
            if item.last_verified:
                detail.append(f"last verified {item.last_verified}")
            if item.next_action:
                detail.append(f"next: {item.next_action}")
            if item.notes:
                detail.append(item.notes)
            if detail:
                lines.append(f"  - {'; '.join(detail)}")
        lines.append("")
    findings = health_check(ledger, today=today)
    lines.append("## Needs attention")
    lines.append("")
    if findings:
        for f in findings:
            lines.append(f"- [{f.level}] **{f.item}**: {f.message}")
    else:
        lines.append("_Nothing expired, expiring, stale or stuck._")
    lines.append("")
    return "\n".join(lines)
