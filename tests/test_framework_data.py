# -*- coding: utf-8 -*-
"""Regression tests for framework seed data."""
from __future__ import annotations

from tools.framework_data import get_ingredient, get_species_requirements, get_safety_limit


def test_broiler_starter_framework():
    req = get_species_requirements("broiler", "starter")
    assert req["framework"] == "NRC (1994) Nutrient Requirements of Poultry"
    assert 22 <= req["cp_pct"] <= 24


def test_maize_ingredient():
    maize = get_ingredient("maize")
    assert maize["category"] == "feed_energy"
    assert 3300 <= maize["me_kcal_kg"] <= 3400


def test_cottonseed_gossypol():
    csm = get_ingredient("cottonseed_meal")
    assert csm["gossypol_mg_kg"] > 0
    assert get_safety_limit("gossypol_mg_kg_max", "dairy_cattle") < get_safety_limit("gossypol_mg_kg_max", "default")


def test_biofertilizer_default():
    bio = get_species_requirements("biofertilizer")
    assert bio["target_cn_ratio"] > 0
