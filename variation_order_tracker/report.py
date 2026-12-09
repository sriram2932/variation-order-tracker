"""Reports: a plain text summary, a Markdown report, and JSON output."""

from __future__ import annotations

from .model import (APPROVED_STATUSES, PENDING_STATUSES, RegisterSummary,
                    VariationOrder, money, summarise, top_cost_impacts)


def summary_text(summary: RegisterSummary) -> str:
    """One screen of text: contract, approved totals, pending exposure,
    and the revised contract sum and completion date."""
    lines = [
        f"Project: {summary.project}",
        f"Contract sum: {money(summary.contract_sum)}",
        f"Original completion: {summary.original_completion}",
        f"Variations on the register: {summary.total_variations}",
        "",
        "By status:",
    ]
    for status, count in summary.counts_by_status.items():
        if count:
            lines.append(f"  {status}: {count}")
    lines += [
        "",
        f"Approved cost impact: {money(summary.approved_cost)}",
        f"  of which implemented: {money(summary.implemented_cost)}",
        f"Approved time impact: {summary.approved_time_days:+d} days",
        f"Pending cost exposure: {money(summary.pending_cost)}",
        f"Pending time exposure: {summary.pending_time_days:+d} days",
        f"Rejected cost (not proceeding): {money(summary.rejected_cost)}",
        "",
        f"Revised contract sum: {money(summary.revised_contract_sum)}",
        f"Change on contract sum: {summary.percent_change:+.2f}%",
        f"Revised completion: {summary.revised_completion}",
    ]
    return "\n".join(lines) + "\n"


def _table_row(vo: VariationOrder) -> str:
    cost = f"{vo.cost_impact:+,.2f}"
    time = f"{vo.time_impact_days:+d}"
    return (
        f"| {vo.id} | {vo.title} | {vo.category} | {vo.status} | "
        f"{cost} | {time} | {vo.date_raised} |"
    )


def markdown_report(project: str, contract_sum: float,
                    original_completion: str,
                    variations: list[VariationOrder]) -> str:
    """Full Markdown report: headline totals, by status, by category, the
    five biggest cost impacts in full, and the whole register as a table."""
    summary = summarise(project, contract_sum, original_completion, variations)
    lines = [
        f"# Variation Order Report: {project}",
        "",
        "## Contract",
        "",
        f"- Contract sum: {money(contract_sum)}",
        f"- Original completion: {original_completion}",
        f"- Variations on the register: {summary.total_variations}",
        "",
        "## Headline",
        "",
        f"- Approved cost impact: {money(summary.approved_cost)}",
        f"  - of which implemented: {money(summary.implemented_cost)}",
        f"- Approved time impact: {summary.approved_time_days:+d} days",
        f"- Pending cost exposure: {money(summary.pending_cost)}",
        f"- Pending time exposure: {summary.pending_time_days:+d} days",
        f"- Rejected cost (not proceeding): {money(summary.rejected_cost)}",
        f"- Revised contract sum: {money(summary.revised_contract_sum)}",
        f"  ({summary.percent_change:+.2f}% on the contract sum)",
        f"- Revised completion: {summary.revised_completion}",
        "",
        "## By status",
        "",
        "| Status | Count | Cost impact | Time impact |",
        "| --- | ---: | ---: | ---: |",
    ]
    for status in summary.counts_by_status:
        count = summary.counts_by_status[status]
        if not count:
            continue
        group = [vo for vo in variations if vo.status == status]
        cost = sum(vo.cost_impact for vo in group)
        days = sum(vo.time_impact_days for vo in group)
        lines.append(
            f"| {status} | {count} | {cost:+,.2f} | {days:+d} |"
        )
    lines += [
        "",
        "## By category",
        "",
        "| Category | Count | Cost impact | Time impact |",
        "| --- | ---: | ---: | ---: |",
    ]
    for category in summary.counts_by_category:
        count = summary.counts_by_category[category]
        if not count:
            continue
        group = [vo for vo in variations if vo.category == category]
        cost = sum(vo.cost_impact for vo in group)
        days = sum(vo.time_impact_days for vo in group)
        lines.append(
            f"| {category} | {count} | {cost:+,.2f} | {days:+d} |"
        )
    lines += [
        "",
        "## Largest cost impacts",
        "",
    ]
    for vo in top_cost_impacts(variations):
        lines += [
            f"### {vo.id}: {vo.title}",
            "",
            f"- Category: {vo.category}",
            f"- Status: {vo.status}",
            f"- Cost impact: {money(vo.cost_impact)}",
            f"- Time impact: {vo.time_impact_days:+d} days",
            f"- Raised by {vo.raised_by} on {vo.date_raised}",
        ]
        if vo.decided_by:
            lines.append(f"- Decided by {vo.decided_by} on {vo.date_decided}")
        if vo.reason:
            lines.append(f"- Reason: {vo.reason}")
        if vo.description:
            lines.append(f"- {vo.description}")
        lines.append("")
    lines += [
        "## Full register",
        "",
        "| ID | Title | Category | Status | Cost (SGD) | Time (days) | Raised |",
        "| --- | --- | --- | --- | ---: | ---: | --- |",
    ]
    for vo in sorted(variations, key=lambda item: item.id):
        lines.append(_table_row(vo))
    lines.append("")
    lines.append(
        "Approved and implemented variations count towards the revised "
        "contract sum and completion date. Proposed and submitted ones are "
        "exposure only, until they are decided."
    )
    lines.append("")
    return "\n".join(lines)


def list_text(variations: list[VariationOrder]) -> str:
    """One line per variation, for the list command."""
    if not variations:
        return "No variations match.\n"
    lines = []
    for vo in variations:
        lines.append(
            f"{vo.id}  {vo.title}  [{vo.category}]  {vo.status}  "
            f"{vo.cost_impact:+,.2f} SGD  {vo.time_impact_days:+d} days  "
            f"raised {vo.date_raised}"
        )
    return "\n".join(lines) + "\n"


def detail_text(vo: VariationOrder) -> str:
    """Every field of one variation, for the show command."""
    lines = [
        f"{vo.id}: {vo.title}",
        f"Category: {vo.category}",
        f"Status: {vo.status}",
        f"Raised by {vo.raised_by} on {vo.date_raised}",
        f"Cost impact: {money(vo.cost_impact)}",
        f"Time impact: {vo.time_impact_days:+d} days",
    ]
    if vo.description:
        lines.append(f"Description: {vo.description}")
    if vo.reason:
        lines.append(f"Reason: {vo.reason}")
    if vo.contract_ref:
        lines.append(f"Contract ref: {vo.contract_ref}")
    if vo.decided_by:
        lines.append(f"Decided by {vo.decided_by} on {vo.date_decided}")
    if vo.notes:
        lines.append(f"Notes: {vo.notes}")
    return "\n".join(lines) + "\n"
