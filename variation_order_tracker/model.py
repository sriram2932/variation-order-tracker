"""The variation order model: one record per variation, and the register totals.

A variation order is a change to the contract after it is signed. It can add
cost or take cost away, and it can add days or save days. The register keeps
a running total against the original contract sum, so the QS always knows
where the final account is heading before the job is finished.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta

CATEGORIES = (
    "Design",
    "Client instruction",
    "Site condition",
    "Authority requirement",
    "Omission",
    "Provisional sum",
    "Other",
)

STATUSES = (
    "Proposed",
    "Submitted",
    "Approved",
    "Rejected",
    "Withdrawn",
    "Implemented",
)

# Statuses that count towards the revised contract sum and completion date.
APPROVED_STATUSES = ("Approved", "Implemented")

# Statuses that are still waiting for a decision.
PENDING_STATUSES = ("Proposed", "Submitted")

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def parse_date(value: str) -> date:
    """Parse a YYYY-MM-DD date, raising ValueError with a plain message."""
    if not isinstance(value, str) or not _DATE_RE.match(value):
        raise ValueError(f"date must be YYYY-MM-DD, got {value!r}")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"not a real calendar date: {value!r}") from None


def money(value: float) -> str:
    """Format a SGD amount with a sign, commas and two decimals."""
    sign = "-" if value < 0 else ""
    return f"{sign}SGD {abs(value):,.2f}"


@dataclass
class VariationOrder:
    """One variation order on the register."""

    id: str
    title: str
    category: str
    raised_by: str
    date_raised: str
    status: str = "Proposed"
    cost_impact: float = 0.0
    time_impact_days: int = 0
    description: str = ""
    reason: str = ""
    contract_ref: str = ""
    decided_by: str = ""
    date_decided: str = ""
    notes: str = ""

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("id is required")
        if not self.title.strip():
            raise ValueError("title is required")
        if self.category not in CATEGORIES:
            raise ValueError(
                f"category must be one of {', '.join(CATEGORIES)}, got {self.category!r}"
            )
        if self.status not in STATUSES:
            raise ValueError(
                f"status must be one of {', '.join(STATUSES)}, got {self.status!r}"
            )
        if not self.raised_by.strip():
            raise ValueError("raised_by is required")
        parse_date(self.date_raised)
        if not isinstance(self.cost_impact, (int, float)) or isinstance(
            self.cost_impact, bool
        ):
            raise ValueError("cost_impact must be a number")
        if not isinstance(self.time_impact_days, int) or isinstance(
            self.time_impact_days, bool
        ):
            raise ValueError("time_impact_days must be a whole number of days")
        if self.date_decided:
            decided = parse_date(self.date_decided)
            if decided < parse_date(self.date_raised):
                raise ValueError("date_decided cannot be before date_raised")
        if self.status in ("Approved", "Rejected") and not self.decided_by.strip():
            raise ValueError("decided_by is required once a variation is decided")
        if self.status == "Implemented" and not self.decided_by.strip():
            raise ValueError("decided_by is required for an implemented variation")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "category": self.category,
            "raised_by": self.raised_by,
            "date_raised": self.date_raised,
            "status": self.status,
            "cost_impact": self.cost_impact,
            "time_impact_days": self.time_impact_days,
            "description": self.description,
            "reason": self.reason,
            "contract_ref": self.contract_ref,
            "decided_by": self.decided_by,
            "date_decided": self.date_decided,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "VariationOrder":
        return cls(
            id=data["id"],
            title=data["title"],
            category=data["category"],
            raised_by=data["raised_by"],
            date_raised=data["date_raised"],
            status=data.get("status", "Proposed"),
            cost_impact=data.get("cost_impact", 0.0),
            time_impact_days=data.get("time_impact_days", 0),
            description=data.get("description", ""),
            reason=data.get("reason", ""),
            contract_ref=data.get("contract_ref", ""),
            decided_by=data.get("decided_by", ""),
            date_decided=data.get("date_decided", ""),
            notes=data.get("notes", ""),
        )


def next_id(variations: list[VariationOrder]) -> str:
    """Next id in sequence: VO-01, VO-02, and so on."""
    highest = 0
    for vo in variations:
        match = re.match(r"^VO-(\d+)$", vo.id)
        if match:
            highest = max(highest, int(match.group(1)))
    return f"VO-{highest + 1:02d}"


def decide(vo: VariationOrder, approve: bool, decided_by: str,
           date_decided: str | None = None) -> VariationOrder:
    """Record a decision on a variation. Only a proposed or submitted one
    can be decided, and the decision maker must be named."""
    if vo.status not in PENDING_STATUSES:
        raise ValueError(
            f"cannot decide {vo.id}: status is {vo.status}, "
            "only Proposed or Submitted can be decided"
        )
    if not decided_by.strip():
        raise ValueError("decided_by is required to decide a variation")
    decided = date_decided or date.today().isoformat()
    parse_date(decided)
    if parse_date(decided) < parse_date(vo.date_raised):
        raise ValueError("date_decided cannot be before date_raised")
    vo.status = "Approved" if approve else "Rejected"
    vo.decided_by = decided_by
    vo.date_decided = decided
    return vo


def implement(vo: VariationOrder) -> VariationOrder:
    """Mark an approved variation as implemented, meaning the work is done
    and valued. Only an approved variation can move to implemented."""
    if vo.status != "Approved":
        raise ValueError(
            f"cannot implement {vo.id}: status is {vo.status}, "
            "only Approved can be implemented"
        )
    vo.status = "Implemented"
    return vo


def withdraw(vo: VariationOrder) -> VariationOrder:
    """Pull a variation back. Only a proposed or submitted one can be
    withdrawn; a decided variation stays on the record."""
    if vo.status not in PENDING_STATUSES:
        raise ValueError(
            f"cannot withdraw {vo.id}: status is {vo.status}, "
            "only Proposed or Submitted can be withdrawn"
        )
    vo.status = "Withdrawn"
    return vo


@dataclass
class RegisterSummary:
    """Totals for a register, worked out from the variations on it."""

    project: str
    contract_sum: float
    original_completion: str
    total_variations: int
    counts_by_status: dict[str, int] = field(default_factory=dict)
    counts_by_category: dict[str, int] = field(default_factory=dict)
    approved_cost: float = 0.0
    approved_time_days: int = 0
    pending_cost: float = 0.0
    pending_time_days: int = 0
    rejected_cost: float = 0.0
    implemented_cost: float = 0.0
    revised_contract_sum: float = 0.0
    percent_change: float = 0.0
    revised_completion: str = ""

    def to_dict(self) -> dict:
        return {
            "project": self.project,
            "contract_sum": self.contract_sum,
            "original_completion": self.original_completion,
            "total_variations": self.total_variations,
            "counts_by_status": self.counts_by_status,
            "counts_by_category": self.counts_by_category,
            "approved_cost": self.approved_cost,
            "approved_time_days": self.approved_time_days,
            "pending_cost": self.pending_cost,
            "pending_time_days": self.pending_time_days,
            "rejected_cost": self.rejected_cost,
            "implemented_cost": self.implemented_cost,
            "revised_contract_sum": self.revised_contract_sum,
            "percent_change": self.percent_change,
            "revised_completion": self.revised_completion,
        }


def summarise(project: str, contract_sum: float, original_completion: str,
              variations: list[VariationOrder]) -> RegisterSummary:
    """Work out the register totals. Approved and implemented variations
    count towards the revised contract sum and completion date. Proposed
    and submitted ones are shown separately as the exposure still to come.
    Rejected and withdrawn variations count for nothing except the record."""
    parse_date(original_completion)
    summary = RegisterSummary(
        project=project,
        contract_sum=contract_sum,
        original_completion=original_completion,
        total_variations=len(variations),
        counts_by_status={s: 0 for s in STATUSES},
        counts_by_category={c: 0 for c in CATEGORIES},
    )
    for vo in variations:
        summary.counts_by_status[vo.status] += 1
        summary.counts_by_category[vo.category] += 1
        if vo.status in APPROVED_STATUSES:
            summary.approved_cost += vo.cost_impact
            summary.approved_time_days += vo.time_impact_days
        if vo.status in PENDING_STATUSES:
            summary.pending_cost += vo.cost_impact
            summary.pending_time_days += vo.time_impact_days
        if vo.status == "Rejected":
            summary.rejected_cost += vo.cost_impact
        if vo.status == "Implemented":
            summary.implemented_cost += vo.cost_impact
    summary.revised_contract_sum = contract_sum + summary.approved_cost
    summary.percent_change = (
        (summary.approved_cost / contract_sum * 100) if contract_sum else 0.0
    )
    revised = parse_date(original_completion) + timedelta(
        days=summary.approved_time_days
    )
    summary.revised_completion = revised.isoformat()
    return summary


def top_cost_impacts(variations: list[VariationOrder],
                     n: int = 5) -> list[VariationOrder]:
    """The variations with the largest absolute cost impact, biggest first.
    A saving counts just as much as an addition, so the sort uses the
    absolute value and the sign is kept in the result."""
    return sorted(variations, key=lambda vo: abs(vo.cost_impact),
                  reverse=True)[:n]
