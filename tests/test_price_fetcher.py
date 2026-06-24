# -*- coding: utf-8 -*-
"""Tests for the price fetcher (offline paths and seed-library fallback)."""
from __future__ import annotations

from tools.price_fetcher import SeedLibraryProvider, UserSuppliedProvider, fetch_prices


def test_user_supplied_provider():
    p = UserSuppliedProvider({"maize": 0.25})
    assert p.fetch(["maize", "soybean_meal_44"]) == {"maize": 0.25, "soybean_meal_44": None}


def test_seed_library_fallback():
    p = SeedLibraryProvider()
    out = p.fetch(["maize"])
    assert out["maize"] is not None


def test_fetch_prices_with_user_prices():
    result = fetch_prices(["maize", "soybean_meal_44"], user_prices={"maize": 0.25})
    assert result["maize"] == 0.25
    assert result["soybean_meal_44"] is not None
