"""Shared fixtures for the variation order tracker tests."""

from __future__ import annotations

import pytest

from variation_order_tracker.model import VariationOrder


@pytest.fixture
def sample_vos() -> list[VariationOrder]:
    return [
        VariationOrder(id="VO-01", title="Extra piles", category="Site condition",
                       raised_by="Site Engineer", date_raised="2026-06-02",
                       status="Approved", cost_impact=48500.0,
                       time_impact_days=6, decided_by="Contract Administrator",
                       date_decided="2026-06-18"),
        VariationOrder(id="VO-02", title="Omit louvres", category="Omission",
                       raised_by="Services Engineer", date_raised="2026-07-01",
                       status="Approved", cost_impact=-22400.0,
                       time_impact_days=-2, decided_by="Contract Administrator",
                       date_decided="2026-07-15"),
        VariationOrder(id="VO-03", title="Roof waterproofing",
                       category="Design", raised_by="Architect",
                       date_raised="2026-08-03", status="Implemented",
                       cost_impact=9750.0, time_impact_days=1,
                       decided_by="Contract Administrator",
                       date_decided="2026-08-19"),
        VariationOrder(id="VO-04", title="Lift finishes",
                       category="Client instruction", raised_by="Architect",
                       date_raised="2026-09-02", status="Submitted",
                       cost_impact=15300.0, time_impact_days=2),
        VariationOrder(id="VO-05", title="Smart home wiring",
                       category="Client instruction", raised_by="Architect",
                       date_raised="2026-09-25", status="Rejected",
                       cost_impact=42000.0, time_impact_days=7,
                       decided_by="Contract Administrator",
                       date_decided="2026-10-14"),
        VariationOrder(id="VO-06", title="Joinery upgrade",
                       category="Provisional sum", raised_by="Interior Designer",
                       date_raised="2026-10-05", status="Proposed",
                       cost_impact=28000.0, time_impact_days=5),
    ]


@pytest.fixture
def register_path(tmp_path, sample_vos):
    from variation_order_tracker.store import save_register

    path = tmp_path / "register.json"
    save_register(path, "Test project", 1_000_000.0, "2026-12-28", sample_vos)
    return path
