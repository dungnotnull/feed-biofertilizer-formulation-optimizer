# -*- coding: utf-8 -*-
"""Linear programming backend for least-cost feed / bio-fertilizer formulation.

Design:
  1. Try ``scipy.optimize.linprog`` (industry standard, HiGHS/simplex).
  2. Try ``pulp`` with the bundled CBC solver.
  3. Fall back to a pure-Python two-phase simplex that handles bounds,
     inequality and equality constraints. The fallback is fully deterministic
     and dependency-free.

All public functions accept the same interface as ``scipy.optimize.linprog``
and return a small result namespace with ``x``, ``fun``, ``success``,
``status``, and ``message``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

Method = str
Array = List[float]
Matrix = List[List[float]]
Bounds = List[Tuple[Optional[float], Optional[float]]]


@dataclass
class OptimizeResult:
    x: Optional[Array]
    fun: Optional[float]
    success: bool
    status: int
    message: str


def _is_installed(module: str) -> bool:
    try:
        __import__(module)
        return True
    except Exception:
        return False


def _with_scipy(c: Array, A_ub: Optional[Matrix], b_ub: Optional[Array],
                A_eq: Optional[Matrix], b_eq: Optional[Array],
                bounds: Optional[Bounds]) -> OptimizeResult:
    from scipy.optimize import linprog as scipy_linprog
    res = scipy_linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                        bounds=bounds, method="highs")
    return OptimizeResult(
        x=list(res.x) if res.x is not None else None,
        fun=float(res.fun) if res.fun is not None else None,
        success=res.success,
        status=res.status,
        message=res.message
    )


def _with_pulp(c: Array, A_ub: Optional[Matrix], b_ub: Optional[Array],
               A_eq: Optional[Matrix], b_eq: Optional[Array],
               bounds: Optional[Bounds]) -> OptimizeResult:
    import pulp
    n = len(c)
    prob = pulp.LpProblem("formulation", pulp.LpMinimize)
    xs: List[pulp.LpVariable] = []
    for i, (lb, ub) in enumerate(bounds or [(0, None)] * n):
        xs.append(pulp.LpVariable(f"x_{i}", lowBound=lb, upBound=ub))
    prob += pulp.lpSum(c[i] * xs[i] for i in range(n))
    if A_ub is not None and b_ub is not None:
        for row, rhs in zip(A_ub, b_ub):
            prob += pulp.lpSum(row[i] * xs[i] for i in range(n)) <= rhs
    if A_eq is not None and b_eq is not None:
        for row, rhs in zip(A_eq, b_eq):
            prob += pulp.lpSum(row[i] * xs[i] for i in range(n)) == rhs
    solver = pulp.PULP_CBC_CMD(msg=False, timeLimit=30)
    result = prob.solve(solver)
    status_map = {
        pulp.LpStatusOptimal: (1, "Optimization terminated successfully."),
        pulp.LpStatusInfeasible: (2, "The problem is infeasible."),
        pulp.LpStatusUnbounded: (3, "The problem is unbounded."),
        pulp.LpStatusNotSolved: (4, "Numerical difficulties.")
    }
    status, msg = status_map.get(result, (4, "Unknown solver status."))
    x = [float(v.varValue) for v in xs] if result == pulp.LpStatusOptimal else None
    fun = float(pulp.value(prob.objective)) if result == pulp.LpStatusOptimal else None
    return OptimizeResult(x=x, fun=fun, success=status == 1, status=status, message=msg)


# ---------------------------------------------------------------------------
# Pure-Python two-phase simplex fallback (minimization)
# ---------------------------------------------------------------------------

def _shift_bounds(c: Array, A_ub: Optional[Matrix], b_ub: Optional[Array],
                  A_eq: Optional[Matrix], b_eq: Optional[Array],
                  bounds: Bounds) -> Tuple[Array, Optional[Matrix], Optional[Array],
                                           Optional[Matrix], Optional[Array],
                                           List[float], Bounds]:
    """Shift non-zero lower bounds and convert finite upper bounds to <= rows."""
    n = len(c)
    offset = [0.0] * n
    for i, (lb, _) in enumerate(bounds):
        if lb is not None and abs(lb) > 1e-12:
            offset[i] = lb

    def adjust_rhs(A: Optional[Matrix], b: Optional[Array]) -> Optional[Array]:
        if A is None or b is None:
            return b
        return [float(bv) - sum(float(A[r][i]) * offset[i] for i in range(n))
                for r, bv in enumerate(b)]

    b_ub_adj = adjust_rhs(A_ub, b_ub)
    b_eq_adj = adjust_rhs(A_eq, b_eq)

    ub_A: List[List[float]] = []
    ub_b: List[float] = []
    for i, (lb, ub) in enumerate(bounds):
        if ub is not None:
            row = [0.0] * n
            row[i] = 1.0
            ub_A.append(row)
            ub_b.append(ub - offset[i])

    if ub_A:
        A_ub = (A_ub or []) + ub_A
        b_ub = (b_ub_adj or []) + ub_b
    else:
        b_ub = b_ub_adj

    return list(c), A_ub, b_ub, A_eq, b_eq_adj, offset, [(0.0, None) for _ in range(n)]


def _build_tableau(n: int, A_ub: Optional[Matrix], b_ub: Optional[Array],
                   A_eq: Optional[Matrix], b_eq: Optional[Array]) -> Tuple[List[List[float]], List[int], List[int], List[int], List[int]]:
    """Return (tableau, basis, slack_cols, surplus_cols, artificial_cols)."""
    rows: List[List[float]] = []
    basis: List[int] = []
    slack_cols: List[int] = []
    surplus_cols: List[int] = []
    artificial_cols: List[int] = []
    next_col = n

    def add_constraint(row_dict: Dict[int, float], rhs: float, sense: str):
        nonlocal next_col
        if rhs < -1e-12:
            row_dict = {k: -v for k, v in row_dict.items()}
            rhs = -rhs
            if sense == "<=":
                sense = ">="
            elif sense == ">=":
                sense = "<="
        coeff = [0.0] * (next_col + 1)
        for col, val in row_dict.items():
            coeff[col] = float(val)
        coeff[-1] = float(rhs)

        if sense == "<=":
            slack = next_col
            next_col += 1
            coeff.insert(slack, 1.0)
            slack_cols.append(slack)
            basis.append(slack)
        elif sense == ">=":
            surplus = next_col
            next_col += 1
            coeff.insert(surplus, -1.0)
            surplus_cols.append(surplus)
            artificial = next_col
            next_col += 1
            coeff.insert(artificial, 1.0)
            artificial_cols.append(artificial)
            basis.append(artificial)
        else:  # ==
            artificial = next_col
            next_col += 1
            coeff.insert(artificial, 1.0)
            artificial_cols.append(artificial)
            basis.append(artificial)

        for r in rows:
            while len(r) < next_col + 1:
                r.insert(len(r) - 1, 0.0)
        while len(coeff) < next_col + 1:
            coeff.insert(len(coeff) - 1, 0.0)
        rows.append(coeff)

    if A_ub is not None and b_ub is not None:
        for row, rhs in zip(A_ub, b_ub):
            rd = {i: row[i] for i in range(n) if abs(row[i]) > 1e-15}
            add_constraint(rd, float(rhs), "<=")

    if A_eq is not None and b_eq is not None:
        for row, rhs in zip(A_eq, b_eq):
            rd = {i: row[i] for i in range(n) if abs(row[i]) > 1e-15}
            add_constraint(rd, float(rhs), "==")

    return rows, basis, slack_cols, surplus_cols, artificial_cols


def _simplex_pivot(T: List[List[float]], z: List[float], basis: List[int],
                   tol: float = 1e-9, max_iter: int = 2000) -> Tuple[bool, int, str]:
    """Minimization simplex. Enter most-negative column; optimal when all >= -tol."""
    m = len(T)
    ncols = len(z) - 1
    for it in range(max_iter):
        enter = -1
        best = -tol
        for j in range(ncols):
            if z[j] < best:
                best = z[j]
                enter = j
        if enter == -1:
            return True, it, "Optimization terminated successfully."

        leave = -1
        min_ratio = None
        for i in range(m):
            a = T[i][enter]
            if a > tol:
                ratio = T[i][-1] / a
                if min_ratio is None or ratio < min_ratio - tol or (
                        abs(ratio - min_ratio) <= tol and basis[i] > basis[leave]):
                    min_ratio = ratio
                    leave = i
        if leave == -1:
            return False, it, "The problem is unbounded."

        piv = T[leave][enter]
        T[leave] = [v / piv for v in T[leave]]
        factor = z[enter]
        if abs(factor) > tol:
            z[:] = [z[j] - factor * T[leave][j] for j in range(ncols + 1)]
        for i in range(m):
            if i == leave:
                continue
            factor = T[i][enter]
            if abs(factor) > tol:
                T[i] = [T[i][j] - factor * T[leave][j] for j in range(ncols + 1)]
        basis[leave] = enter

    return False, max_iter, "Iteration limit exceeded."


def _remove_cols(T: List[List[float]], z: List[float], basis: List[int],
                 remove_cols: List[int]) -> Tuple[List[List[float]], List[float], List[int]]:
    remove_set = set(remove_cols)
    new_T = []
    for r in T:
        new_T.append([v for j, v in enumerate(r[:-1]) if j not in remove_set] + [r[-1]])
    new_z = [v for j, v in enumerate(z[:-1]) if j not in remove_set] + [z[-1]]
    basis_map = {}
    new_idx = 0
    for j in range(len(z) - 1):
        if j not in remove_set:
            basis_map[j] = new_idx
            new_idx += 1
    new_basis = [basis_map[b] for b in basis]
    return new_T, new_z, new_basis


def _simplex_fallback(c: Array, A_ub: Optional[Matrix], b_ub: Optional[Array],
                      A_eq: Optional[Matrix], b_eq: Optional[Array],
                      bounds: Bounds, tol: float = 1e-9) -> OptimizeResult:
    """Dependency-free two-phase simplex for minimization."""
    c, A_ub, b_ub, A_eq, b_eq, offset, bounds = _shift_bounds(
        list(c), A_ub, b_ub, A_eq, b_eq, bounds)
    n = len(c)
    T, basis, slack_cols, surplus_cols, artificial_cols = _build_tableau(
        n, A_ub, b_ub, A_eq, b_eq)
    if not T:
        x = [max(0.0, lb) if lb is not None else 0.0 for (lb, _) in bounds]
        return OptimizeResult(x=x, fun=0.0, success=True, status=0,
                              message="No constraints; trivial optimum.")

    ncols = len(T[0]) - 1
    # Phase 1: minimize sum(artificials). Objective row = cost coeffs, RHS = 0.
    z1 = [0.0] * (ncols + 1)
    for col in artificial_cols:
        z1[col] = 1.0
    for i, bvar in enumerate(basis):
        if bvar in artificial_cols:
            for j in range(ncols + 1):
                z1[j] -= T[i][j]

    ok, _, msg = _simplex_pivot(T, z1, basis, tol=tol)
    if not ok:
        return OptimizeResult(x=None, fun=None, success=False, status=4, message=msg)

    artificial_sum = -z1[-1]
    if artificial_sum > tol:
        return OptimizeResult(x=None, fun=None, success=False, status=2,
                              message="The problem is infeasible.")

    # Drive any remaining artificials out of the basis.
    for i, bvar in enumerate(basis):
        if bvar in artificial_cols:
            row = T[i]
            replacement = -1
            for j in range(ncols):
                if j in artificial_cols:
                    continue
                if abs(row[j]) > tol:
                    replacement = j
                    break
            if replacement == -1:
                continue
            piv = row[replacement]
            row_norm = [v / piv for v in row]
            T[i] = row_norm
            for k in range(len(T)):
                if k == i:
                    continue
                factor = T[k][replacement]
                if abs(factor) > tol:
                    T[k] = [T[k][j] - factor * row_norm[j] for j in range(ncols + 1)]
            factor = z1[replacement]
            if abs(factor) > tol:
                z1 = [z1[j] - factor * row_norm[j] for j in range(ncols + 1)]
            basis[i] = replacement

    # Drop artificial columns.
    T, z2, basis = _remove_cols(T, z1, basis, artificial_cols)
    ncols = len(z2) - 1

    # Phase 2: minimize c^T x.
    z2 = [0.0] * (ncols + 1)
    for i in range(n):
        z2[i] = c[i]
    for i, bvar in enumerate(basis):
        if bvar < n and abs(c[bvar]) > tol:
            factor = c[bvar]
            for j in range(ncols + 1):
                z2[j] -= factor * T[i][j]

    ok, _, msg = _simplex_pivot(T, z2, basis, tol=tol)
    if not ok:
        return OptimizeResult(x=None, fun=None, success=False, status=4, message=msg)

    x = [0.0] * n
    for i, bvar in enumerate(basis):
        if bvar < n:
            x[bvar] = max(0.0, T[i][-1])
    for i in range(n):
        x[i] += offset[i]
    fun = sum(c[i] * (x[i] - offset[i]) for i in range(n))
    return OptimizeResult(x=x, fun=float(fun), success=True, status=0,
                          message="Optimization terminated successfully.")


def linprog(c: Array, A_ub: Optional[Matrix] = None, b_ub: Optional[Array] = None,
            A_eq: Optional[Matrix] = None, b_eq: Optional[Array] = None,
            bounds: Optional[Bounds] = None, method: Method = "auto",
            fallback_if_unbounded: bool = True) -> OptimizeResult:
    """Solve a linear program and return an ``OptimizeResult``."""
    if not c:
        return OptimizeResult(x=[], fun=0.0, success=True, status=0,
                              message="Empty problem.")
    n = len(c)
    bounds = bounds or [(0.0, None)] * n
    bounds = [(lb if lb is not None else 0.0, ub) for (lb, ub) in bounds]

    engines: List[Tuple[str, Callable[..., OptimizeResult]]] = []
    if method in ("auto", "scipy") and _is_installed("scipy"):
        engines.append(("scipy", _with_scipy))
    if method in ("auto", "pulp") and _is_installed("pulp"):
        engines.append(("pulp", _with_pulp))
    if method in ("auto", "fallback"):
        engines.append(("fallback", _simplex_fallback))

    last_error = "No LP engine available. Install scipy or pulp, or use method='fallback'."
    for name, engine in engines:
        try:
            res = engine(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds)
            if res.success:
                return res
            if res.status == 3 and fallback_if_unbounded and name != "fallback":
                continue
            if name == "fallback":
                return res
            last_error = res.message
        except Exception as exc:
            last_error = f"{name} solver failed: {exc}"

    return OptimizeResult(x=None, fun=None, success=False, status=4, message=last_error)

