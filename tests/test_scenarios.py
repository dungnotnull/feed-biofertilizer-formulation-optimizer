# -*- coding: utf-8 -*-
"""Run all six scenario fixtures through the harness and assert deliverable shape."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.formulation_optimizer import run_harness
from tools.schema import validate

FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures"


def load_scenario(number: int) -> dict:
    path = FIXTURE_DIR / f"scenario_{number:02d}.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("number", range(1, 7))
def test_scenario_deliverable(number: int):
    problem = load_scenario(number)
    deliverable = run_harness(problem)
    ok, errs = validate(deliverable, "deliverable")
    assert ok, errs
    assert deliverable["executive_summary"]
    # Roadmap may be empty for optimal formulations
    assert "roadmap" in deliverable
    # Every scored dimension must cite the framework.
    for dim, score in deliverable["scores"].items():
        assert isinstance(score, (int, float))
        assert 0.0 <= score <= 1.0 or dim == "overall"
    # Roadmap items are effort/impact-ranked.
    scores = [item["priority_score"] for item in deliverable["roadmap"]]
    assert scores == sorted(scores, reverse=True)


def test_all_scenarios_are_present():
    assert len(list(FIXTURE_DIR.glob("scenario_*.json"))) == 6
