# -*- coding: utf-8 -*-
"""Regression tests for the LP backends."""
from __future__ import annotations

import pytest

from tools.linprog import linprog


class TestFallbackSimplex:
    def test_two_variable_minimum(self):
        res = linprog([1, 2], A_ub=[[1, 0], [0, 1]], b_ub=[1, 1],
                      A_eq=[[1, 1]], b_eq=[1], method="fallback")
        assert res.success
        assert res.x is not None
        assert pytest.approx(res.x, abs=1e-6) == [1.0, 0.0]
        assert pytest.approx(res.fun, abs=1e-6) == 1.0

    def test_infeasible(self):
        res = linprog([1], A_ub=[[-1]], b_ub=[-1], A_eq=[[1]], b_eq=[0.5],
                      method="fallback")
        assert not res.success
        assert res.status == 2

    def test_bounds(self):
        res = linprog([1, 1], bounds=[(0.2, 0.5), (0.3, 0.7)],
                      A_eq=[[1, 1]], b_eq=[1.0], method="fallback")
        assert res.success
        assert res.x is not None
        assert 0.2 <= res.x[0] <= 0.5
        assert 0.3 <= res.x[1] <= 0.7

    def test_feed_like_constraint(self):
        # Minimize cost while meeting crude protein >= 20% from two ingredients.
        # Ingredient A: CP=10%, cost=0.2; B: CP=50%, cost=0.8
        res = linprog([0.2, 0.8], A_ub=[[-10, -50]], b_ub=[-2000],
                      A_eq=[[1, 1]], b_eq=[100], bounds=[(0, 100), (0, 100)],
                      method="fallback")
        assert res.success
        # Sum=100, so B fraction = (20 - 10*A)/50. Minimum cost => use as much cheap A as possible.
        # B = 25, A = 75 => cost = 0.2*0.75 + 0.8*0.25 = 0.35 USD/kg of blend.
        assert pytest.approx(sum(res.x), abs=1e-3) == 100.0
        assert pytest.approx(res.x[1], abs=1e-3) == 25.0

