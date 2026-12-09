# Variation Order Tracker

Every job I have worked on had variations piling up in emails, site instructions and meeting notes, and nobody knew the running total until the final account meeting. That is too late. This tool is the register I wish those jobs had: one list of every variation, what it costs, how many days it adds or saves, and whether it has been decided yet, with a running total against the contract sum that is always up to date.

Give it a JSON register file. Each variation has a title, a category, who raised it, the date it was raised, a cost impact in SGD and a time impact in days. Both impacts can be negative: an omission saves money and can save days too. A variation moves through Proposed, Submitted, Approved or Rejected, and an approved one becomes Implemented once the work is done and valued. Only approved and implemented variations count towards the revised contract sum and the revised completion date. Proposed and submitted ones are shown separately as the exposure still to come, and rejected ones stay on the record but count for nothing.

## What it does

- **Adds variations**: title, category, who raised it, date raised, cost and time impact, description, reason and contract reference, with the id assigned for you (VO-01, VO-02, and so on).
- **Decides them properly**: approve or reject only works on a proposed or submitted variation, and the decision maker must be named, so a decision can never be recorded without someone owning it. A decision date before the raised date is refused.
- **Tracks implementation**: an approved variation moves to Implemented once the work is done. It still counts towards the revised totals, because the money is spent either way.
- **Withdraws cleanly**: a proposed or submitted variation can be pulled back. A decided variation stays on the record.
- **Lists them biggest first**: sorted by absolute cost impact, so a big saving sits next to a big addition. Filter by status or category.
- **Totals the register**: approved cost and time, pending exposure, rejected cost, the revised contract sum with the percentage change, and the revised completion date.
- **Writes a Markdown report**: headline totals, by status, by category, the five largest cost impacts in full, and the whole register as a table. The same totals as JSON, or the full register as CSV, with `--json` and `--csv`.

## The results

These are the real numbers from the sample register in this repo: a made up 4-storey residential block with 48 units, contract sum SGD 12,400,000.00, original completion 28 December 2026, with 14 variations on the register.

### The headline

Approved variations add SGD 123,750.00 to the contract sum, which is 1.00% on top of the original sum, and 18 days to the programme. The revised contract sum is SGD 12,523,750.00 and the revised completion date is 15 January 2027. Of the approved cost, SGD 13,600.00 is already implemented, the rest is approved but not yet done. That split matters: the implemented part is spent, the approved part is committed but can still slip.

### The exposure still to come

Two proposed and two submitted variations are still waiting for a decision, worth SGD 62,400.00 and 11 days if they are all approved. The biggest of these is the kitchen joinery upgrade at SGD 28,000.00 and 5 days, still only proposed because the client asked for a price before deciding. If that one is approved, the revised sum moves to SGD 12,551,750.00. The register shows this plainly instead of letting it surprise the final account.

### The largest cost impacts

| ID | Variation | Status | Cost | Time |
| --- | --- | --- | --- | --- |
| VO-01 | Additional pile length after soft ground found | Approved | +SGD 48,500.00 | +6 days |
| VO-12 | Upgrade to smart home wiring in all units | Rejected | +SGD 42,000.00 | +7 days |
| VO-02 | Upgrade facade tiles to porcelain | Approved | +SGD 36,800.00 | +4 days |
| VO-09 | Kitchen joinery upgrade to solid surface tops | Proposed | +SGD 28,000.00 | +5 days |
| VO-03 | Omit basement car park ventilation louvres | Approved | -SGD 22,400.00 | -2 days |

Two things in this table are worth a second look. The smart home upgrade is the second largest item on the whole register and it was rejected, which is exactly why it stays listed: the client asked for it, the price came back at SGD 42,000.00, and the decision is on the record instead of coming back as a surprise in six months. And the louvre omission is a genuine saving, SGD 22,400.00 and 2 days back, because the ventilation was overprovided. A register that only lists additions would miss half the story.

### By category

Client instructions carry the most cost at SGD 105,300.00 across 4 variations, and the most time at 14 days. Site conditions are next at SGD 60,250.00 across 3 variations, which is the pattern on this job: the ground and the neighbours caused more change than the design did. Omissions are the only category in the negative, saving SGD 31,000.00 across 2 variations.

## Sample data

- `data/sample_register.json` holds the 14 sample variations for the made up 4-storey block.
- `examples/variation_report.md` is the Markdown report the tool writes for that register.
- `examples/variation_summary.json` is the same totals as JSON.
- `scripts/make_sample_data.py` is the script that built the sample register. It is only used to build the sample data, it is not part of the tool.
- The project, the variations, the people and the figures are all made up, to show the tool working. Nothing here is a real project or a real variation.

## How to run it

```bash
pip install -r requirements-dev.txt
python -m variation_order_tracker init my-register.json --sample
python -m variation_order_tracker summary my-register.json
python -m variation_order_tracker list my-register.json
python -m variation_order_tracker report my-register.json --markdown report.md
```

Start from an empty register instead of the sample with `--project`, `--contract-sum` and `--completion`:

```bash
python -m variation_order_tracker init my-register.json --project "Block C, 24 units" --contract-sum 6800000 --completion 2027-03-31
python -m variation_order_tracker add my-register.json --title "Extra drainage run" --category "Site condition" --raised-by "Site Engineer" --date-raised 2026-11-10 --cost 8400 --time 2 --reason "Found an uncharted drain under the access road."
python -m variation_order_tracker decide my-register.json VO-01 --approve --decided-by "Contract Administrator"
python -m variation_order_tracker implement my-register.json VO-01
python -m variation_order_tracker list my-register.json --status Approved
python -m variation_order_tracker export my-register.json --csv register.csv
```

## How the totals work

Approved and Implemented variations count towards the revised contract sum and the revised completion date. Proposed and Submitted variations are exposure only: they are listed in the pending totals and not in the revised totals. Rejected and Withdrawn variations count for nothing except the record. The percentage change is the approved cost divided by the original contract sum. The revised completion date is the original completion date plus the approved time impact in days, and it can move earlier if the approved variations save more days than they add.

## Scope and limits

- This is a register, not a contract. It does not decide whether a variation is valid under the contract, and it does not write the claim letter. It keeps the numbers straight so the claim can be written from a true position.
- Cost and time impacts are single figures per variation. A variation with a range of possible costs should be entered at the best estimate and updated when the figure firms up.
- Dates are plain YYYY-MM-DD. The tool checks that a decision date is not before the raised date, but it does not check notice periods or contractual deadlines.
- The register is one JSON file per project. There is no multi-user locking, so two people editing the same file at the same time will overwrite each other. Keep it in version control and commit after each change.
