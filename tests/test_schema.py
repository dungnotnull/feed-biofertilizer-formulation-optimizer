# -*- coding: utf-8 -*-
"""Tests for the schema validator."""
from __future__ import annotations

from tools.schema import validate, validate_or_raise, ValidationError


def test_intake_valid():
    ok, errs = validate({
        "problem_type": "feed",
        "species_or_crop": "broiler",
        "ingredients": ["maize", "soybean_meal_44"]
    }, "intake")
    assert ok and not errs


def test_intake_missing_required():
    ok, errs = validate({"problem_type": "feed"}, "intake")
    assert not ok
    assert "species_or_crop" in errs[0]


def test_formulation_schema_valid():
    ok, errs = validate({
        "success": True,
        "blend": {"maize": 60.0},
        "cost_usd_per_kg": 0.3,
        "nutrients": {"cp_pct": 20.0},
        "scores": {"overall": 0.9}
    }, "formulation")
    assert ok and not errs


def test_or_raise_invalid():
    try:
        validate_or_raise({}, "intake")
    except ValidationError:
        return
    raise AssertionError("expected ValidationError")
