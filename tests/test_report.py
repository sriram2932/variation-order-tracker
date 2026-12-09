"""Tests for the reports: summary text, Markdown report, list and detail."""

from __future__ import annotations

from variation_order_tracker.model import summarise
from variation_order_tracker.report import (detail_text, list_text,
                                            markdown_report, summary_text)


def test_summary_text_shows_revised_totals(sample_vos):
    summary = summarise("Test project", 1_000_000.0, "2026-12-28", sample_vos)
    text = summary_text(summary)
    assert "SGD 1,035,850.00" in text
    assert "Revised completion: 2027-01-02" in text
    assert "Pending cost exposure: SGD 43,300.00" in text
    assert "Approved: 2" in text


def test_markdown_report_has_all_sections(sample_vos):
    text = markdown_report("Test project", 1_000_000.0, "2026-12-28",
                           sample_vos)
    assert "# Variation Order Report: Test project" in text
    assert "## Headline" in text
    assert "## By status" in text
    assert "## By category" in text
    assert "## Largest cost impacts" in text
    assert "## Full register" in text
    assert "| VO-01 | Extra piles |" in text
    assert "SGD 1,035,850.00" in text
    assert "Approved and implemented variations count" in text


def test_markdown_report_by_status_totals(sample_vos):
    text = markdown_report("Test project", 1_000_000.0, "2026-12-28",
                           sample_vos)
    assert "| Approved | 2 | +26,100.00 | +4 |" in text
    assert "| Implemented | 1 | +9,750.00 | +1 |" in text


def test_list_text_orders_by_absolute_cost(sample_vos):
    text = list_text(sample_vos)
    lines = text.strip().splitlines()
    assert lines[0].startswith("VO-01")
    assert "No variations" not in text


def test_list_text_empty():
    assert list_text([]) == "No variations match.\n"


def test_detail_text_shows_decision(sample_vos):
    text = detail_text(sample_vos[0])
    assert "VO-01: Extra piles" in text
    assert "SGD 48,500.00" in text
    assert "Decided by Contract Administrator on 2026-06-18" in text


def test_detail_text_omits_empty_decision(sample_vos):
    text = detail_text(sample_vos[3])
    assert "Decided by" not in text
