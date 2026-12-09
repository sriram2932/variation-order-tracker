"""Command line interface for the variation order tracker."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date

from .model import (CATEGORIES, STATUSES, VariationOrder, decide, implement,
                    money, next_id, parse_date, summarise, withdraw)
from .report import detail_text, list_text, markdown_report, summary_text
from .store import find_variation, load_register, save_register

SAMPLE_PROJECT = "Block D, 4-storey residential, 48 units"
SAMPLE_CONTRACT_SUM = 12_400_000.0
SAMPLE_COMPLETION = "2026-12-28"


def sample_variations() -> list[VariationOrder]:
    """The sample register: a made up 4-storey block, 14 variations across
    every status, with cost and time impacts that add up to a real answer."""
    rows = [
        ("Additional pile length after soft ground found",
         "Site condition", "Site Engineer", "2026-06-02", "Approved",
         48500.0, 6,
         "Bored piles lengthened by 3 m on 12 piles after the founding level "
         "came in below the design level.",
         "Ground conditions differ from the site investigation report.",
         "Clause 12.2", "Contract Administrator", "2026-06-18"),
        ("Upgrade facade tiles to porcelain",
         "Client instruction", "Architect", "2026-06-20", "Approved",
         36800.0, 4,
         "Facade tiles changed from ceramic to porcelain on all elevations.",
         "Client instruction AI-014.",
         "Clause 13.1", "Contract Administrator", "2026-07-03"),
        ("Omit basement car park ventilation louvres",
         "Omission", "Services Engineer", "2026-07-01", "Approved",
         -22400.0, -2,
         "Louvres omitted after the ventilation design was rechecked and "
         "found to be overprovided.",
         "Value engineering, agreed with the client.",
         "Clause 13.2", "Contract Administrator", "2026-07-15"),
        ("Relocate main switch room to ground floor",
         "Design", "Architect", "2026-07-08", "Approved",
         18250.0, 3,
         "Switch room moved from the basement to the ground floor to keep it "
         "above flood level.",
         "Design coordination with the structural engineer.",
         "Clause 13.1", "Contract Administrator", "2026-07-22"),
        ("Additional fire stopping at service risers",
         "Authority requirement", "Fire Engineer", "2026-07-14", "Approved",
         12600.0, 2,
         "Fire stopping added at every riser penetration after the fire "
         "authority inspection.",
         "Fire authority requirement.",
         "Clause 13.1", "Contract Administrator", "2026-08-05"),
        ("Extra waterproofing at roof planters",
         "Design", "Architect", "2026-08-03", "Implemented",
         9750.0, 1,
         "Second waterproofing layer added to the roof planters after a "
         "leak at the mock-up.",
         "Defect found at the mock-up, fixed before the main roof works.",
         "Clause 13.1", "Contract Administrator", "2026-08-19"),
        ("Change lift car finishes to stainless steel",
         "Client instruction", "Architect", "2026-09-02", "Submitted",
         15300.0, 2,
         "Lift car walls and doors changed to brushed stainless steel.",
         "Client instruction AI-021, awaiting the contract administrator.",
         "Clause 13.1", "", ""),
        ("Additional soil investigation after soft spots",
         "Site condition", "Site Engineer", "2026-09-11", "Submitted",
         7900.0, 3,
         "Six extra boreholes after soft spots appeared under the driveway.",
         "Soft spots found during earthworks.",
         "Clause 12.2", "", ""),
        ("Kitchen joinery upgrade to solid surface tops",
         "Provisional sum", "Interior Designer", "2026-10-05", "Proposed",
         28000.0, 5,
         "Kitchen worktops upgraded from laminate to solid surface in all "
         "48 units, against the provisional sum.",
         "Client asked for a price before deciding.",
         "Clause 13.4", "", ""),
        ("Additional external lighting to the car park",
         "Client instruction", "Architect", "2026-10-12", "Proposed",
         11200.0, 1,
         "Eight extra lamp posts and cabling to the visitor car park.",
         "Client request after the night walkaround.",
         "Clause 13.1", "", ""),
        ("Omit feature wall at the lobby",
         "Omission", "Architect", "2026-08-17", "Rejected",
         -8600.0, 0,
         "Feature wall at the lobby omitted to save cost.",
         "Rejected: the client wants the wall kept as designed.",
         "Clause 13.2", "Contract Administrator", "2026-09-01"),
        ("Upgrade to smart home wiring in all units",
         "Client instruction", "Architect", "2026-09-25", "Rejected",
         42000.0, 7,
         "Smart home wiring, hubs and switches in all 48 units.",
         "Cost too high for the benefit, deferred to a later phase.",
         "Clause 13.1", "Contract Administrator", "2026-10-14"),
        ("Additional drainage connection to the public sewer",
         "Authority requirement", "Civil Engineer", "2026-08-24", "Approved",
         16400.0, 4,
         "Second connection to the public sewer after the authority refused "
         "the single connection layout.",
         "Public sewer authority requirement.",
         "Clause 13.1", "Contract Administrator", "2026-09-09"),
        ("Extra hoarding after a neighbour complaint",
         "Site condition", "Site Manager", "2026-10-20", "Implemented",
         3850.0, 0,
         "Hoarding raised and extended along the north boundary after dust "
         "and noise complaints from the neighbour.",
         "Neighbour complaint, agreed on site.",
         "Clause 13.1", "Contract Administrator", "2026-10-28"),
    ]
    variations = []
    for i, row in enumerate(rows, start=1):
        (title, category, raised_by, date_raised, status, cost, days,
         description, reason, ref, decided_by, date_decided) = row
        variations.append(VariationOrder(
            id=f"VO-{i:02d}", title=title, category=category,
            raised_by=raised_by, date_raised=date_raised, status=status,
            cost_impact=cost, time_impact_days=days, description=description,
            reason=reason, contract_ref=ref, decided_by=decided_by,
            date_decided=date_decided,
        ))
    return variations


def _parse_cost(value: str) -> float:
    try:
        return float(value)
    except ValueError:
        raise ValueError(f"cost must be a number, got {value!r}") from None


def _parse_days(value: str) -> int:
    try:
        return int(value)
    except ValueError:
        raise ValueError(
            f"time impact must be a whole number of days, got {value!r}"
        ) from None


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="variation-order-tracker",
        description="Track variation orders: cost and time impact against "
                    "the contract sum.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="Create a new register.")
    p.add_argument("path", help="Path to the register JSON file.")
    p.add_argument("--project", default="New project",
                   help="Project name.")
    p.add_argument("--contract-sum", type=_parse_cost, default=0.0,
                   help="Original contract sum in SGD.")
    p.add_argument("--completion", default=date.today().isoformat(),
                   help="Original completion date, YYYY-MM-DD.")
    p.add_argument("--sample", action="store_true",
                   help="Fill the register with the sample project.")

    p = sub.add_parser("add", help="Add a variation to the register.")
    p.add_argument("path", help="Path to the register JSON file.")
    p.add_argument("--title", required=True)
    p.add_argument("--category", required=True, choices=CATEGORIES)
    p.add_argument("--raised-by", required=True)
    p.add_argument("--date-raised", default=date.today().isoformat())
    p.add_argument("--cost", type=_parse_cost, default=0.0,
                   help="Cost impact in SGD. Negative for a saving.")
    p.add_argument("--time", type=_parse_days, default=0,
                   help="Time impact in days. Negative for time saved.")
    p.add_argument("--description", default="")
    p.add_argument("--reason", default="")
    p.add_argument("--contract-ref", default="")
    p.add_argument("--notes", default="")

    p = sub.add_parser("list", help="List variations, worst cost first.")
    p.add_argument("path", help="Path to the register JSON file.")
    p.add_argument("--status", choices=STATUSES,
                   help="Only show this status.")
    p.add_argument("--category", choices=CATEGORIES,
                   help="Only show this category.")

    p = sub.add_parser("show", help="Show one variation in full.")
    p.add_argument("path", help="Path to the register JSON file.")
    p.add_argument("vo_id", help="Variation id, for example VO-03.")

    p = sub.add_parser("update", help="Change a variation's details.")
    p.add_argument("path", help="Path to the register JSON file.")
    p.add_argument("vo_id", help="Variation id, for example VO-03.")
    p.add_argument("--title")
    p.add_argument("--category", choices=CATEGORIES)
    p.add_argument("--raised-by")
    p.add_argument("--date-raised")
    p.add_argument("--cost", type=_parse_cost)
    p.add_argument("--time", type=_parse_days)
    p.add_argument("--description")
    p.add_argument("--reason")
    p.add_argument("--contract-ref")
    p.add_argument("--notes")

    p = sub.add_parser("decide", help="Approve or reject a variation.")
    p.add_argument("path", help="Path to the register JSON file.")
    p.add_argument("vo_id", help="Variation id, for example VO-03.")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--approve", action="store_true")
    group.add_argument("--reject", action="store_true")
    p.add_argument("--decided-by", required=True,
                   help="Who made the decision.")
    p.add_argument("--date-decided", default=None,
                   help="Decision date, YYYY-MM-DD. Defaults to today.")

    p = sub.add_parser("implement",
                       help="Mark an approved variation as implemented.")
    p.add_argument("path", help="Path to the register JSON file.")
    p.add_argument("vo_id", help="Variation id, for example VO-03.")

    p = sub.add_parser("withdraw", help="Withdraw a proposed or submitted "
                       "variation.")
    p.add_argument("path", help="Path to the register JSON file.")
    p.add_argument("vo_id", help="Variation id, for example VO-03.")

    p = sub.add_parser("summary", help="Print the register totals.")
    p.add_argument("path", help="Path to the register JSON file.")
    p.add_argument("--json", action="store_true",
                   help="Print the totals as JSON.")

    p = sub.add_parser("report", help="Write a Markdown report.")
    p.add_argument("path", help="Path to the register JSON file.")
    p.add_argument("--markdown", help="Write the Markdown report here.")
    p.add_argument("--json", help="Write the totals as JSON here.")
    p.add_argument("--csv", help="Write the full register as CSV here.")

    p = sub.add_parser("export", help="Export the register as CSV.")
    p.add_argument("path", help="Path to the register JSON file.")
    p.add_argument("--csv", required=True, help="CSV file to write.")
    return parser


def _save(reg: dict, path: str) -> None:
    save_register(path, reg["project"], reg["contract_sum"],
                  reg["original_completion"], reg["variations"])


def _export_csv(path: str, variations: list[VariationOrder]) -> None:
    fields = ["id", "title", "category", "status", "raised_by",
              "date_raised", "cost_impact", "time_impact_days",
              "description", "reason", "contract_ref", "decided_by",
              "date_decided", "notes"]
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for vo in sorted(variations, key=lambda item: item.id):
            writer.writerow(vo.to_dict())


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            if args.sample:
                project = SAMPLE_PROJECT
                contract_sum = SAMPLE_CONTRACT_SUM
                completion = SAMPLE_COMPLETION
                variations = sample_variations()
            else:
                project = args.project
                contract_sum = args.contract_sum
                completion = args.completion
                parse_date(completion)
                variations = []
            save_register(args.path, project, contract_sum, completion,
                          variations)
            print(f"Created register for {project} at {args.path}")
            return 0

        reg = load_register(args.path)
        variations = reg["variations"]

        if args.command == "add":
            vo = VariationOrder(
                id=next_id(variations), title=args.title,
                category=args.category, raised_by=args.raised_by,
                date_raised=args.date_raised, cost_impact=args.cost,
                time_impact_days=args.time, description=args.description,
                reason=args.reason, contract_ref=args.contract_ref,
                notes=args.notes,
            )
            variations.append(vo)
            _save(reg, args.path)
            print(f"Added {vo.id}: {vo.title} "
                  f"({money(vo.cost_impact)}, {vo.time_impact_days:+d} days)")
            return 0

        if args.command == "list":
            shown = variations
            if args.status:
                shown = [vo for vo in shown if vo.status == args.status]
            if args.category:
                shown = [vo for vo in shown if vo.category == args.category]
            shown = sorted(shown, key=lambda vo: abs(vo.cost_impact),
                           reverse=True)
            print(list_text(shown), end="")
            return 0

        if args.command == "show":
            print(detail_text(find_variation(variations, args.vo_id)), end="")
            return 0

        if args.command == "update":
            vo = find_variation(variations, args.vo_id)
            updates = {}
            for field in ("title", "category", "raised_by", "date_raised",
                          "description", "reason", "contract_ref", "notes"):
                value = getattr(args, field)
                if value is not None:
                    updates[field] = value
            if args.cost is not None:
                updates["cost_impact"] = args.cost
            if args.time is not None:
                updates["time_impact_days"] = args.time
            if not updates:
                print("Nothing to update.")
                return 0
            # Validate the new values before saving anything.
            candidate = VariationOrder(**{**vo.to_dict(), **updates})
            for key, value in updates.items():
                setattr(vo, key, value)
            _save(reg, args.path)
            print(f"Updated {vo.id}: {vo.title}")
            return 0

        if args.command == "decide":
            vo = find_variation(variations, args.vo_id)
            decide(vo, approve=args.approve, decided_by=args.decided_by,
                   date_decided=args.date_decided)
            _save(reg, args.path)
            print(f"{vo.id} {vo.status} by {vo.decided_by} "
                  f"on {vo.date_decided}")
            return 0

        if args.command == "implement":
            vo = find_variation(variations, args.vo_id)
            implement(vo)
            _save(reg, args.path)
            print(f"{vo.id} marked Implemented.")
            return 0

        if args.command == "withdraw":
            vo = find_variation(variations, args.vo_id)
            withdraw(vo)
            _save(reg, args.path)
            print(f"{vo.id} withdrawn.")
            return 0

        if args.command == "summary":
            summary = summarise(reg["project"], reg["contract_sum"],
                                reg["original_completion"], variations)
            if args.json:
                print(json.dumps(summary.to_dict(), indent=2))
            else:
                print(summary_text(summary), end="")
            return 0

        if args.command == "report":
            if not (args.markdown or args.json or args.csv):
                parser.error(
                    "report needs at least one of --markdown, --json, --csv")
            summary = summarise(reg["project"], reg["contract_sum"],
                                reg["original_completion"], variations)
            if args.markdown:
                text = markdown_report(reg["project"], reg["contract_sum"],
                                       reg["original_completion"], variations)
                with open(args.markdown, "w", encoding="utf-8") as handle:
                    handle.write(text)
                print(f"Wrote Markdown report to {args.markdown}")
            if args.json:
                with open(args.json, "w", encoding="utf-8") as handle:
                    json.dump(summary.to_dict(), handle, indent=2)
                    handle.write("\n")
                print(f"Wrote JSON totals to {args.json}")
            if args.csv:
                _export_csv(args.csv, variations)
                print(f"Wrote CSV register to {args.csv}")
            return 0

        if args.command == "export":
            _export_csv(args.csv, variations)
            print(f"Wrote CSV register to {args.csv}")
            return 0

        parser.error(f"unknown command: {args.command}")
        return 2
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
