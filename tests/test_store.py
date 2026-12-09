"""Tests for the register store: load, save, and error handling."""

from __future__ import annotations

import json

import pytest

from variation_order_tracker.store import (find_variation, load_register,
                                           save_register)


def test_save_and_load_round_trip(register_path, sample_vos):
    reg = load_register(register_path)
    assert reg["project"] == "Test project"
    assert reg["contract_sum"] == 1_000_000.0
    assert reg["original_completion"] == "2026-12-28"
    assert len(reg["variations"]) == len(sample_vos)
    assert reg["variations"][0].title == "Extra piles"


def test_save_orders_by_id(register_path):
    reg = load_register(register_path)
    reg["variations"] = list(reversed(reg["variations"]))
    save_register(register_path, reg["project"], reg["contract_sum"],
                  reg["original_completion"], reg["variations"])
    loaded = load_register(register_path)
    ids = [vo.id for vo in loaded["variations"]]
    assert ids == sorted(ids)


def test_load_missing_file(tmp_path):
    with pytest.raises(ValueError, match="not found"):
        load_register(tmp_path / "nope.json")


def test_load_bad_json(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="not valid JSON"):
        load_register(path)


def test_load_missing_variations(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"project": "X"}), encoding="utf-8")
    with pytest.raises(ValueError, match="variations"):
        load_register(path)


def test_load_duplicate_ids(tmp_path, sample_vos):
    path = tmp_path / "dup.json"
    dup = sample_vos + [sample_vos[0]]
    save_register(path, "Test", 1.0, "2026-12-28", dup)
    with pytest.raises(ValueError, match="duplicate"):
        load_register(path)


def test_find_variation(sample_vos):
    assert find_variation(sample_vos, "VO-03").title == "Roof waterproofing"
    with pytest.raises(ValueError, match="VO-99"):
        find_variation(sample_vos, "VO-99")
