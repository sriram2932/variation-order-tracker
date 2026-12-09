"""Tests for the CLI: every command end to end on a temp register."""

from __future__ import annotations

import json

import pytest

from variation_order_tracker.cli import main, sample_variations
from variation_order_tracker.store import load_register


def test_init_sample_creates_14_variations(tmp_path):
    path = tmp_path / "register.json"
    assert main(["init", str(path), "--sample"]) == 0
    reg = load_register(path)
    assert reg["project"] == "Block D, 4-storey residential, 48 units"
    assert reg["contract_sum"] == 12_400_000.0
    assert len(reg["variations"]) == 14


def test_sample_totals_are_real():
    from variation_order_tracker.model import summarise

    variations = sample_variations()
    summary = summarise("Block D", 12_400_000.0, "2026-12-28", variations)
    # Approved 110150 + implemented 13600 = 123750, time 17 + 1 = 18 days.
    assert summary.approved_cost == pytest.approx(123_750.0)
    assert summary.approved_time_days == 18
    assert summary.revised_contract_sum == pytest.approx(12_523_750.0)
    assert summary.percent_change == pytest.approx(0.998, abs=0.001)
    assert summary.revised_completion == "2027-01-15"
    assert summary.pending_cost == pytest.approx(62_400.0)
    assert summary.pending_time_days == 11
    assert summary.rejected_cost == pytest.approx(33_400.0)
    assert summary.counts_by_status["Approved"] == 6
    assert summary.counts_by_status["Implemented"] == 2
    assert summary.counts_by_status["Submitted"] == 2
    assert summary.counts_by_status["Proposed"] == 2
    assert summary.counts_by_status["Rejected"] == 2


def test_init_empty_then_add(register_path):
    assert main(["add", str(register_path), "--title", "New lights",
                 "--category", "Client instruction", "--raised-by", "Architect",
                 "--date-raised", "2026-11-02", "--cost", "5000",
                 "--time", "1"]) == 0
    reg = load_register(register_path)
    assert len(reg["variations"]) == 7
    added = reg["variations"][-1]
    assert added.id == "VO-07"
    assert added.title == "New lights"
    assert added.status == "Proposed"


def test_add_bad_category_fails(capsys):
    with pytest.raises(SystemExit):
        main(["add", "x.json", "--title", "T", "--category", "Nope",
              "--raised-by", "A"])


def test_list_filters_by_status(register_path, capsys):
    assert main(["list", str(register_path), "--status", "Approved"]) == 0
    out = capsys.readouterr().out
    assert "VO-01" in out and "VO-02" in out
    assert "VO-04" not in out


def test_show_missing_id_returns_error(register_path, capsys):
    assert main(["show", str(register_path), "VO-99"]) == 1
    assert "no variation with id VO-99" in capsys.readouterr().err


def test_update_changes_cost(register_path):
    assert main(["update", str(register_path), "VO-04", "--cost", "20000",
                 "--time", "3"]) == 0
    reg = load_register(register_path)
    vo = [item for item in reg["variations"] if item.id == "VO-04"][0]
    assert vo.cost_impact == 20000.0
    assert vo.time_impact_days == 3


def test_update_with_bad_date_returns_error(register_path, capsys):
    assert main(["update", str(register_path), "VO-04",
                 "--date-raised", "2026-13-01"]) == 1
    assert "Error" in capsys.readouterr().err


def test_update_nothing_to_change(register_path, capsys):
    assert main(["update", str(register_path), "VO-04"]) == 0
    assert "Nothing to update" in capsys.readouterr().out


def test_decide_approve_then_implement(register_path):
    assert main(["decide", str(register_path), "VO-04", "--approve",
                 "--decided-by", "Contract Administrator",
                 "--date-decided", "2026-10-20"]) == 0
    assert main(["implement", str(register_path), "VO-04"]) == 0
    reg = load_register(register_path)
    vo = [item for item in reg["variations"] if item.id == "VO-04"][0]
    assert vo.status == "Implemented"


def test_decide_reject(register_path):
    assert main(["decide", str(register_path), "VO-06", "--reject",
                 "--decided-by", "Contract Administrator"]) == 0
    reg = load_register(register_path)
    vo = [item for item in reg["variations"] if item.id == "VO-06"][0]
    assert vo.status == "Rejected"


def test_decide_already_decided_returns_error(register_path, capsys):
    assert main(["decide", str(register_path), "VO-01", "--approve",
                 "--decided-by", "CA"]) == 1
    assert "cannot decide" in capsys.readouterr().err


def test_implement_submitted_returns_error(register_path, capsys):
    assert main(["implement", str(register_path), "VO-04"]) == 1
    assert "cannot implement" in capsys.readouterr().err


def test_withdraw_proposed(register_path):
    assert main(["withdraw", str(register_path), "VO-06"]) == 0
    reg = load_register(register_path)
    vo = [item for item in reg["variations"] if item.id == "VO-06"][0]
    assert vo.status == "Withdrawn"


def test_summary_text_and_json(register_path, capsys):
    assert main(["summary", str(register_path)]) == 0
    out = capsys.readouterr().out
    assert "Revised contract sum: SGD 1,035,850.00" in out
    assert main(["summary", str(register_path), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["revised_contract_sum"] == pytest.approx(1_035_850.0)


def test_report_writes_markdown_json_csv(register_path, tmp_path):
    md = tmp_path / "report.md"
    js = tmp_path / "totals.json"
    csv_path = tmp_path / "register.csv"
    assert main(["report", str(register_path), "--markdown", str(md),
                 "--json", str(js), "--csv", str(csv_path)]) == 0
    assert "Variation Order Report" in md.read_text(encoding="utf-8")
    assert json.loads(js.read_text(encoding="utf-8"))["total_variations"] == 6
    rows = csv_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(rows) == 7  # header + 6 variations
    assert rows[0].startswith("id,title,category")


def test_report_needs_an_output_flag(register_path):
    with pytest.raises(SystemExit):
        main(["report", str(register_path)])


def test_export_csv(register_path, tmp_path):
    csv_path = tmp_path / "out.csv"
    assert main(["export", str(register_path), "--csv", str(csv_path)]) == 0
    rows = csv_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(rows) == 7
    assert "Extra piles" in rows[1]
