"""Tests for the variation order model: validation, decisions, totals."""

from __future__ import annotations

import pytest

from variation_order_tracker.model import (VariationOrder, decide, implement,
                                           money, next_id, parse_date,
                                           summarise, top_cost_impacts,
                                           withdraw)


def _vo(**kwargs):
    defaults = dict(id="VO-01", title="Extra piles",
                    category="Site condition", raised_by="Site Engineer",
                    date_raised="2026-06-02")
    defaults.update(kwargs)
    return VariationOrder(**defaults)


def test_valid_variation_with_negative_cost_and_time():
    vo = _vo(cost_impact=-22400.0, time_impact_days=-2)
    assert vo.cost_impact == -22400.0
    assert vo.time_impact_days == -2


def test_bad_category_rejected():
    with pytest.raises(ValueError, match="category"):
        _vo(category="Not a category")


def test_bad_status_rejected():
    with pytest.raises(ValueError, match="status"):
        _vo(status="Done")


def test_bad_date_rejected():
    with pytest.raises(ValueError, match="date"):
        _vo(date_raised="02-06-2026")


def test_impossible_date_rejected():
    with pytest.raises(ValueError):
        _vo(date_raised="2026-02-30")


def test_decided_before_raised_rejected():
    with pytest.raises(ValueError, match="date_decided"):
        _vo(status="Approved", decided_by="CA",
            date_decided="2026-06-01")


def test_approved_without_decider_rejected():
    with pytest.raises(ValueError, match="decided_by"):
        _vo(status="Approved")


def test_non_integer_time_rejected():
    with pytest.raises(ValueError, match="time_impact_days"):
        _vo(time_impact_days=2.5)


def test_parse_date_valid():
    assert parse_date("2026-12-28").isoformat() == "2026-12-28"


def test_money_formats_negative():
    assert money(-22400.0) == "-SGD 22,400.00"
    assert money(48500.0) == "SGD 48,500.00"


def test_next_id_empty():
    assert next_id([]) == "VO-01"


def test_next_id_continues_sequence(sample_vos):
    assert next_id(sample_vos) == "VO-07"


def test_decide_approve():
    vo = _vo(status="Submitted")
    decide(vo, approve=True, decided_by="Contract Administrator",
           date_decided="2026-06-18")
    assert vo.status == "Approved"
    assert vo.decided_by == "Contract Administrator"
    assert vo.date_decided == "2026-06-18"


def test_decide_reject():
    vo = _vo(status="Proposed")
    decide(vo, approve=False, decided_by="Contract Administrator",
           date_decided="2026-06-18")
    assert vo.status == "Rejected"


def test_decide_needs_decider():
    with pytest.raises(ValueError, match="decided_by"):
        decide(_vo(status="Submitted"), approve=True, decided_by="  ")


def test_decide_approved_again_refused():
    vo = _vo(status="Approved", decided_by="CA", date_decided="2026-06-18")
    with pytest.raises(ValueError, match="cannot decide"):
        decide(vo, approve=True, decided_by="CA")


def test_implement_only_from_approved():
    vo = _vo(status="Approved", decided_by="CA", date_decided="2026-06-18")
    implement(vo)
    assert vo.status == "Implemented"
    with pytest.raises(ValueError, match="cannot implement"):
        implement(_vo(status="Submitted"))


def test_withdraw_only_from_pending():
    vo = _vo(status="Proposed")
    withdraw(vo)
    assert vo.status == "Withdrawn"
    with pytest.raises(ValueError, match="cannot withdraw"):
        withdraw(_vo(status="Approved", decided_by="CA",
                     date_decided="2026-06-18"))


def test_round_trip_through_dict(sample_vos):
    for vo in sample_vos:
        restored = VariationOrder.from_dict(vo.to_dict())
        assert restored == vo


def test_summarise_counts_approved_and_implemented(sample_vos):
    summary = summarise("Test project", 1_000_000.0, "2026-12-28", sample_vos)
    # Approved: 48500 - 22400 = 26100. Implemented: 9750. Total 35850.
    assert summary.approved_cost == pytest.approx(35850.0)
    assert summary.implemented_cost == pytest.approx(9750.0)
    # Approved time: 6 - 2 = 4. Implemented: 1. Total 5 days.
    assert summary.approved_time_days == 5
    # Pending: Submitted 15300 + Proposed 28000 = 43300, 7 days.
    assert summary.pending_cost == pytest.approx(43300.0)
    assert summary.pending_time_days == 7
    # Rejected: 42000, not counted in the revised sum.
    assert summary.rejected_cost == pytest.approx(42000.0)
    assert summary.revised_contract_sum == pytest.approx(1_035_850.0)
    assert summary.percent_change == pytest.approx(3.585)
    assert summary.revised_completion == "2027-01-02"
    assert summary.counts_by_status["Approved"] == 2
    assert summary.counts_by_status["Implemented"] == 1
    assert summary.counts_by_status["Rejected"] == 1
    assert summary.counts_by_category["Client instruction"] == 2


def test_summarise_empty_register():
    summary = summarise("Empty", 500_000.0, "2026-12-28", [])
    assert summary.approved_cost == 0.0
    assert summary.revised_contract_sum == 500_000.0
    assert summary.revised_completion == "2026-12-28"
    assert summary.total_variations == 0


def test_top_cost_impacts_uses_absolute_value(sample_vos):
    top = top_cost_impacts(sample_vos, n=3)
    assert [vo.id for vo in top] == ["VO-01", "VO-05", "VO-06"]
