# -*- coding: utf-8 -*-
"""Core formulation optimizer: least-cost feed / bio-fertilizer blends with framework-grounded scoring.

Public API
----------
- select_framework(species, stage, crop_type)
- build_feed_formulation(ingredients, species, stage, prices, custom_requirements)
- score_existing_ration(ration, species, stage, prices)
- pearson_square(ingredient_a, ingredient_b, target_nutrient, target_value)
- build_biofertilizer_blend(ingredients, target_cn_ratio, target_n, target_p, target_k)
- price_volatility_substitution(base_blend, price_changes, alternatives, species, stage)
- build_improvement_roadmap(formulation_result, price_changes)
- run_harness(problem) -> deliverable dict
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

from . import framework_data as fd
from . import linprog
from . import schema


def _percent(value: float) -> float:
    """Convert 0-1 fraction to percentage."""
    return value * 100.0


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def _price_vector(ingredients: List[str], prices: Optional[Dict[str, float]]) -> List[float]:
    out = []
    for name in ingredients:
        spec = fd.get_ingredient(name)
        if prices and name in prices:
            out.append(float(prices[name]))
        elif spec and "price_usd_kg" in spec:
            out.append(float(spec["price_usd_kg"]))
        else:
            out.append(0.0)
    return out


def _ingredient_matrix(ingredients: List[str], nutrient_keys: List[str]) -> Dict[str, List[float]]:
    matrix: Dict[str, List[float]] = {k: [] for k in nutrient_keys}
    for name in ingredients:
        spec = fd.get_ingredient(name)
        for k in nutrient_keys:
            matrix[k].append(float(spec.get(k, 0.0)) if spec else 0.0)
    return matrix


def select_framework(species: str, stage: Optional[str] = None,
                     crop_type: Optional[str] = None) -> Dict[str, Any]:
    """Select the governing requirement table and return a framework-selection record."""
    req = fd.get_species_requirements(species, stage, crop_type)
    if req is None:
        return {
            "framework": "unknown",
            "framework_citation": "No matching framework in the seed library.",
            "requirements": {},
            "species": species,
            "stage": stage or "unspecified",
            "crop_type": crop_type,
            "evidence": [],
            "scope": "out_of_scope",
            "disclaimer": "No recognized species/stage combination. Provide a known species or custom requirements."
        }

    framework = req.get("framework", "NRC/FAO/Feedipedia")
    evidence = [{
        "source": framework,
        "claim": f"{species} {stage or 'default'} nutrient requirements",
        "url": "https://nap.edu" if "NRC" in framework else "https://fao.org"
    }]
    return {
        "framework": framework,
        "framework_citation": framework,
        "requirements": {k: v for k, v in req.items()
                         if k not in ("framework", "species", "stage", "crop_type")},
        "species": species,
        "stage": stage or "unspecified",
        "crop_type": crop_type,
        "evidence": evidence,
        "scope": "in_scope",
        "disclaimer": ""
    }



def _max_achievable(values, max_inclusion):
    """Best-case nutrient delivery from one kg of blend under per-ingredient maxima."""
    remaining = 1.0
    total = 0.0
    for i in sorted(range(len(values)), key=lambda k: values[k], reverse=True):
        use = min(max_inclusion[i], remaining)
        total += values[i] * use
        remaining -= use
        if remaining <= 1e-12:
            break
    return total
def _feed_constraint_system(ingredients: List[str], requirements: Dict[str, float],
                            prices: List[float], species: str,
                            enforce_anti_nutrients: bool = True) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """Build the LP and solve it. Returns (result_dict, warnings)."""
    warnings: List[str] = []
    nutrient_keys = ["me_kcal_kg", "cp_pct", "lysine_pct", "methionine_pct",
                     "calcium_pct", "phosphorus_pct", "sodium_pct", "crude_fiber_pct"]
    matrix = _ingredient_matrix(ingredients, nutrient_keys)

    n = len(ingredients)
    A_ub: List[List[float]] = []
    b_ub: List[float] = []
    A_eq: List[List[float]] = []
    b_eq: List[float] = []
    bounds: List[Tuple[Optional[float], Optional[float]]] = []

    # Sum of inclusion rates = 100% (we work in fractions).
    A_eq.append([1.0] * n)
    b_eq.append(1.0)

    # Per-ingredient maximum inclusion from seed library.
    for i, name in enumerate(ingredients):
        spec = fd.get_ingredient(name)
        max_pct = spec.get("max_inclusion_pct", 100.0) if spec else 100.0
        bounds.append((0.0, min(1.0, max_pct / 100.0)))

    # Nutrient requirements: lower bounds.
    lower_nutrients = ["me_kcal_kg", "cp_pct", "lysine_pct", "methionine_pct",
                       "calcium_pct", "phosphorus_pct", "sodium_pct"]
    for key in lower_nutrients:
        if key not in requirements:
            continue
        target = float(requirements[key])
        if target <= 0:
            continue
        if not any(matrix[key][i] > 0 for i in range(n)):
            warnings.append(f"No ingredient supplies {key}; constraint relaxed and flagged as a gap.")
            continue
        # If even the maximum legal inclusion cannot hit the target, relax the
        # hard constraint and flag the gap rather than returning infeasible.
        max_achievable = _max_achievable(matrix[key], [b[1] for b in bounds])
        if max_achievable < target:
            warnings.append(f"Max inclusion cannot supply {key} target {target}; constraint relaxed.")
            continue
        # Allow a tiny engineering tolerance so the LP is not artificially infeasible.
        tol = 0.01 if key == "me_kcal_kg" else 0.005
        row = [float(-matrix[key][i]) for i in range(n)]
        A_ub.append(row)
        b_ub.append(-target * (1.0 - tol))

    # Upper-bound nutrients / anti-quality constraints.
    if "crude_fiber_pct_max" in requirements:
        target = float(requirements["crude_fiber_pct_max"])
        A_ub.append([float(matrix["crude_fiber_pct"][i]) for i in range(n)])
        b_ub.append(target)

    # Anti-nutrient ceilings.
    if enforce_anti_nutrients:
        anti_keys = [("gossypol_mg_kg", "gossypol_mg_kg_max"),
                     ("urea_equivalent_pct", "urea_equivalent_pct_max"),
                     ("aflatoxin_proxy_mg_kg", "aflatoxin_proxy_mg_kg_max")]
        for ing_key, limit_key in anti_keys:
            ceiling = fd.get_safety_limit(limit_key, species)
            if math.isinf(ceiling):
                continue
            row = []
            present = False
            for name in ingredients:
                spec = fd.get_ingredient(name)
                val = float(spec.get(ing_key, 0.0)) if spec else 0.0
                row.append(val)
                if val > 0:
                    present = True
            if present:
                A_ub.append(row)
                b_ub.append(ceiling)

    # Aquaculture phosphorus discharge ceiling.
    if "phosphorus_discharge_g_kg_max" in requirements:
        ceiling = float(requirements["phosphorus_discharge_g_kg_max"])
        A_ub.append([float(matrix["phosphorus_pct"][i]) * 10.0 for i in range(n)])
        b_ub.append(ceiling)

    result = linprog.linprog(prices, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                             bounds=bounds, method="auto")
    if not result.success:
        return None, [f"LP solver failed: {result.message} (status {result.status})"]

    x = result.x
    if x is None:
        return None, ["Solver returned no allocation."]

    blend = {name: _percent(x[i]) for i, name in enumerate(ingredients)}
    achieved: Dict[str, float] = {}
    for key in nutrient_keys:
        achieved[key] = sum(matrix[key][i] * x[i] for i in range(n))

    total_cost = sum(prices[i] * x[i] for i in range(n))
    anti_total = 0.0
    for ing_key, limit_key in [("gossypol_mg_kg", "gossypol_mg_kg_max"),
                                ("urea_equivalent_pct", "urea_equivalent_pct_max"),
                                ("aflatoxin_proxy_mg_kg", "aflatoxin_proxy_mg_kg_max")]:
        if math.isinf(fd.get_safety_limit(limit_key, species)):
            continue
        for i, name in enumerate(ingredients):
            spec = fd.get_ingredient(name)
            anti_total += float(spec.get(ing_key, 0.0)) * x[i]
        break  # report the first tracked anti-nutrient sum if any.

    nutrient_gaps: List[Dict[str, Any]] = []
    for key in lower_nutrients:
        if key not in requirements:
            continue
        target = float(requirements[key])
        val = achieved.get(key, 0.0)
        if val < target * 0.995:
            nutrient_gaps.append({
                "nutrient": key,
                "target": target,
                "achieved": val,
                "shortfall_pct": (target - val) / target * 100.0
            })

    return {
        "success": True,
        "message": result.message,
        "blend": blend,
        "cost_usd_per_kg": total_cost,
        "nutrients": achieved,
        "nutrient_gaps": nutrient_gaps,
        "anti_nutrient_mg_kg": anti_total,
        "x": x
    }, warnings


def build_feed_formulation(ingredients: List[str], species: str,
                           stage: Optional[str] = None,
                           prices: Optional[Dict[str, float]] = None,
                           custom_requirements: Optional[Dict[str, float]] = None,
                           enforce_anti_nutrients: bool = True) -> Dict[str, Any]:
    """Run a least-cost feed formulation and score it against the selected framework."""
    framework = select_framework(species, stage)
    if framework["scope"] == "out_of_scope" and not custom_requirements:
        out = {
            "success": False,
            "message": framework["disclaimer"],
            "blend": {},
            "cost_usd_per_kg": 0.0,
            "nutrients": {},
            "nutrient_gaps": [],
            "anti_nutrient_mg_kg": 0.0,
            "scores": {}
        }
        schema.validate_or_raise(out, "formulation")
        return out

    requirements = dict(framework["requirements"])
    if custom_requirements:
        requirements.update(custom_requirements)

    price_vec = _price_vector(ingredients, prices)
    lp_result, warnings = _feed_constraint_system(
        ingredients, requirements, price_vec, species, enforce_anti_nutrients)

    if lp_result is None:
        out = {
            "success": False,
            "message": "; ".join(warnings) or "Could not find a feasible blend.",
            "blend": {},
            "cost_usd_per_kg": 0.0,
            "nutrients": {},
            "nutrient_gaps": [],
            "anti_nutrient_mg_kg": 0.0,
            "scores": {}
        }
        schema.validate_or_raise(out, "formulation")
        return out

    scores = _score_formulation(lp_result, requirements, species)
    lp_result["scores"] = scores
    evidence_objs = framework.get("evidence", [])
    for w in warnings:
        evidence_objs.append({"source": "formulation optimizer", "claim": w})
    lp_result["evidence"] = evidence_objs
    schema.validate_or_raise(lp_result, "formulation")
    return lp_result


def _score_formulation(result: Dict[str, Any], requirements: Dict[str, float],
                       species: str) -> Dict[str, float]:
    achieved = result.get("nutrients", {})
    cost = result.get("cost_usd_per_kg", 0.0)

    def nutrient_score(key: str) -> float:
        target = requirements.get(key)
        if target is None or target <= 0:
            return 1.0
        val = achieved.get(key, 0.0)
        if val >= target:
            return 1.0
        # Penalty proportional to shortfall; 20% shortfall = zero.
        return _clamp(1.0 - (target - val) / (target * 0.2))

    score = {
        "energy_score": nutrient_score("me_kcal_kg"),
        "protein_score": nutrient_score("cp_pct"),
        "amino_acid_score": min(nutrient_score("lysine_pct"),
                                  nutrient_score("methionine_pct")) if species != "dairy_cattle" else 1.0,
        "mineral_score": min(nutrient_score("calcium_pct"),
                             nutrient_score("phosphorus_pct")) if species != "dairy_cattle" else nutrient_score("phosphorus_pct"),
        "framework_grounding": 1.0,
        "safety_score": 1.0 if result.get("anti_nutrient_mg_kg", 0.0) <= fd.get_safety_limit("gossypol_mg_kg_max", species) else 0.0
    }

    # Cost score: lower cost is better, scaled against the most expensive ingredient.
    max_price = 1.0
    for name in result.get("blend", {}):
        spec = fd.get_ingredient(name)
        if spec:
            max_price = max(max_price, float(spec.get("price_usd_kg", 1.0)))
    score["cost_score"] = _clamp(1.0 - cost / max_price)

    # Overall score is the minimum dimension score because the blend is only as good as its weakest constraint.
    score["overall"] = min(score.values())
    return score


def score_existing_ration(ration: Dict[str, float], species: str,
                          stage: Optional[str] = None,
                          prices: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """Score a user-supplied ration against the framework and estimate reformulation savings."""
    framework = select_framework(species, stage)
    if framework["scope"] == "out_of_scope":
        return {
            "success": False,
            "message": framework["disclaimer"],
            "blend": ration,
            "cost_usd_per_kg": 0.0,
            "nutrients": {},
            "scores": {},
            "evidence": framework.get("evidence", []) + [{"source": "user ration", "claim": "existing ingredient percentages"}]
        }
    requirements = framework["requirements"]
    ingredients = list(ration.keys())
    pct = [ration.get(name, 0.0) / 100.0 for name in ingredients]

    nutrient_keys = ["me_kcal_kg", "cp_pct", "lysine_pct", "methionine_pct",
                     "calcium_pct", "phosphorus_pct"]
    matrix = _ingredient_matrix(ingredients, nutrient_keys)
    achieved = {k: sum(matrix[k][i] * pct[i] for i in range(len(ingredients))) for k in nutrient_keys}

    price_vec = _price_vector(ingredients, prices)
    current_cost = sum(price_vec[i] * pct[i] for i in range(len(ingredients)))

    # Compute the least-cost reformulation for comparison.
    optimized = build_feed_formulation(ingredients, species, stage, prices,
                                       custom_requirements=None,
                                       enforce_anti_nutrients=True)
    savings = max(0.0, current_cost - optimized.get("cost_usd_per_kg", current_cost))

    synthetic = {
        "success": True,
        "message": "Existing ration scored against framework; reformulation savings estimated.",
        "blend": ration,
        "cost_usd_per_kg": current_cost,
        "nutrients": achieved,
        "nutrient_gaps": [
            {"nutrient": k, "target": requirements[k], "achieved": achieved[k],
             "shortfall_pct": max(0.0, (requirements[k] - achieved[k]) / requirements[k] * 100.0)}
            for k in requirements if k in achieved and achieved[k] < requirements[k] * 0.995
        ],
        "anti_nutrient_mg_kg": 0.0,
        "scores": _score_formulation({"nutrients": achieved, "cost_usd_per_kg": current_cost,
                                     "anti_nutrient_mg_kg": 0.0, "blend": ration}, requirements, species),
        "optimized_cost_usd_per_kg": optimized.get("cost_usd_per_kg", current_cost),
        "potential_savings_usd_kg": savings,
        "evidence": framework.get("evidence", []) + [{"source": "user ration", "claim": "existing ingredient percentages"}]
    }
    schema.validate_or_raise(synthetic, "formulation")
    return synthetic


def pearson_square(ingredient_a: str, ingredient_b: str,
                   target_value: float, nutrient: str = "cp_pct") -> Dict[str, Any]:
    """Closed-form two-ingredient Pearson-square blend to hit a single nutrient target."""
    spec_a = fd.get_ingredient(ingredient_a)
    spec_b = fd.get_ingredient(ingredient_b)
    if spec_a is None or spec_b is None:
        raise ValueError("Unknown ingredient.")
    a = float(spec_a.get(nutrient, 0.0))
    b = float(spec_b.get(nutrient, 0.0))
    if abs(b - a) < 1e-9:
        raise ValueError("Ingredients have identical nutrient values; no unique blend.")
    share_a = (b - target_value) / (b - a)
    share_a = _clamp(share_a, 0.0, 1.0)
    share_b = 1.0 - share_a
    return {
        "ingredient_a": ingredient_a,
        "ingredient_b": ingredient_b,
        "target_value": target_value,
        "share_a_pct": _percent(share_a),
        "share_b_pct": _percent(share_b),
        "achieved_value": a * share_a + b * share_b,
        "framework": "Pearson Square (standard two-ingredient algebra)"
    }


def build_biofertilizer_blend(ingredients: List[str],
                              target_cn_ratio: float,
                              target_n_pct: Optional[float] = None,
                              target_p_pct: Optional[float] = None,
                              target_k_pct: Optional[float] = None,
                              prices: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """Least-cost bio-fertilizer blend meeting C:N ratio and optional NPK targets."""
    n = len(ingredients)
    price_vec = _price_vector(ingredients, prices)

    A_eq: List[List[float]] = []
    b_eq: List[float] = []
    A_ub: List[List[float]] = []
    b_ub: List[float] = []
    bounds: List[Tuple[Optional[float], Optional[float]]] = []

    # Sum of as-is inclusion rates = 100%.
    A_eq.append([1.0] * n)
    b_eq.append(1.0)

    # C:N equality: sum(dm_i * (C_i - target * N_i) * x_i) = 0
    cn_row = []
    for name in ingredients:
        spec = fd.get_ingredient(name)
        dm = float(spec.get("dry_matter_pct", 100.0)) / 100.0 if spec else 1.0
        c = float(spec.get("carbon_pct_of_dm", 0.0)) if spec else 0.0
        nt = float(spec.get("nitrogen_pct_of_dm", 0.0)) if spec else 0.0
        cn_row.append(dm * (c - target_cn_ratio * nt) / 100.0)
    A_eq.append(cn_row)
    b_eq.append(0.0)

    # Optional NPK lower bounds.
    def add_min(key: str, target: Optional[float]):
        if target is None:
            return
        row = []
        for name in ingredients:
            spec = fd.get_ingredient(name)
            dm = float(spec.get("dry_matter_pct", 100.0)) / 100.0 if spec else 1.0
            val = float(spec.get(key, 0.0)) if spec else 0.0
            row.append(-dm * val / 100.0)
        A_ub.append(row)
        b_ub.append(-target / 100.0)

    add_min("nitrogen_pct_of_dm", target_n_pct)
    add_min("phosphorus_pct_of_dm", target_p_pct)
    add_min("potassium_pct_of_dm", target_k_pct)

    # Moisture ceiling (default 60%).
    moisture_max = 60.0
    row = []
    for name in ingredients:
        spec = fd.get_ingredient(name)
        mois = float(spec.get("dry_matter_pct", 100.0)) if spec else 0.0
        row.append(100.0 - mois)
    A_ub.append(row)
    b_ub.append(moisture_max)

    for name in ingredients:
        spec = fd.get_ingredient(name)
        max_pct = spec.get("max_inclusion_pct", 100.0) if spec else 100.0
        bounds.append((0.0, min(1.0, max_pct / 100.0)))

    result = linprog.linprog(price_vec, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                             bounds=bounds, method="auto")
    relaxed_note = ""
    if not result.success or result.x is None:
        # Retry without optional NPK lower bounds; keep C:N and moisture constraints.
        A_ub_retry = A_ub[(-len(A_ub) + (0 if target_n_pct is None else 1) +
                           (0 if target_p_pct is None else 1) +
                           (0 if target_k_pct is None else 1) + 1):]
        if len(A_ub_retry) < len(A_ub):
            result = linprog.linprog(price_vec, A_ub=A_ub_retry, b_ub=b_ub[-len(A_ub_retry):],
                                     A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="auto")
            relaxed_note = " Optional NPK targets were relaxed to achieve feasibility."
        if not result.success or result.x is None:
            return {
                "success": False,
                "message": f"Bio-fertilizer LP failed: {result.message}{relaxed_note}",
                "blend": {},
                "cost_usd_per_kg": 0.0,
                "nutrients": {},
                "scores": {}
            }

    x = result.x
    blend = {name: _percent(x[i]) for i, name in enumerate(ingredients)}
    total_dm = 0.0
    total_c = 0.0
    total_n = 0.0
    total_p = 0.0
    total_k = 0.0
    for i, name in enumerate(ingredients):
        spec = fd.get_ingredient(name)
        dm = float(spec.get("dry_matter_pct", 100.0)) / 100.0 if spec else 1.0
        w = x[i] * dm
        total_dm += w
        total_c += w * float(spec.get("carbon_pct_of_dm", 0.0)) / 100.0 if spec else 0.0
        total_n += w * float(spec.get("nitrogen_pct_of_dm", 0.0)) / 100.0 if spec else 0.0
        total_p += w * float(spec.get("phosphorus_pct_of_dm", 0.0)) / 100.0 if spec else 0.0
        total_k += w * float(spec.get("potassium_pct_of_dm", 0.0)) / 100.0 if spec else 0.0

    cn_achieved = (total_c / total_n) if total_n > 1e-9 else float("inf")
    dm_pct = total_dm * 100.0
    nutrients = {
        "dry_matter_pct": dm_pct,
        "carbon_pct_of_dm": (total_c / total_dm * 100.0) if total_dm > 0 else 0.0,
        "nitrogen_pct_of_dm": (total_n / total_dm * 100.0) if total_dm > 0 else 0.0,
        "phosphorus_pct_of_dm": (total_p / total_dm * 100.0) if total_dm > 0 else 0.0,
        "potassium_pct_of_dm": (total_k / total_dm * 100.0) if total_dm > 0 else 0.0,
        "cn_ratio": cn_achieved
    }

    score = {
        "cn_score": _clamp(1.0 - abs(cn_achieved - target_cn_ratio) / max(target_cn_ratio, 1.0)),
        "npk_score": _clamp(min([
            1.0 if target_n_pct is None or nutrients["nitrogen_pct_of_dm"] >= target_n_pct else
            _clamp(1.0 - (target_n_pct - nutrients["nitrogen_pct_of_dm"]) / target_n_pct),
            1.0 if target_p_pct is None or nutrients["phosphorus_pct_of_dm"] >= target_p_pct else
            _clamp(1.0 - (target_p_pct - nutrients["phosphorus_pct_of_dm"]) / target_p_pct),
            1.0 if target_k_pct is None or nutrients["potassium_pct_of_dm"] >= target_k_pct else
            _clamp(1.0 - (target_k_pct - nutrients["potassium_pct_of_dm"]) / target_k_pct)
        ]) if any(v is not None for v in (target_n_pct, target_p_pct, target_k_pct)) else 1.0),
        "cost_score": _clamp(1.0 - sum(price_vec[i] * x[i] for i in range(n)) / max(1.0, max(price_vec))),
        "framework_grounding": 1.0,
        "overall": 0.0
    }
    score["overall"] = min(score["cn_score"], score["npk_score"], score["cost_score"], score["framework_grounding"])

    out = {
        "success": True,
        "message": result.message,
        "blend": blend,
        "cost_usd_per_kg": sum(price_vec[i] * x[i] for i in range(n)),
        "nutrients": nutrients,
        "nutrient_gaps": [],
        "anti_nutrient_mg_kg": 0.0,
        "scores": score,
        "evidence": [{"source": "FAO", "claim": "FAO bio-fertilizer C:N and organic-matter guidelines", "tier": "expert"}]
    }
    schema.validate_or_raise(out, "formulation")
    return out


def price_volatility_substitution(base_blend: Dict[str, float],
                                  price_changes: Dict[str, float],
                                  alternatives: List[str],
                                  species: str,
                                  stage: Optional[str] = None,
                                  prices: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """Re-optimize after price shocks and return substitution candidates."""
    base_ingredients = list(base_blend.keys())
    all_ingredients = list(dict.fromkeys(base_ingredients + alternatives))
    merged_prices: Dict[str, float] = {}
    if prices:
        merged_prices.update(prices)
    for name in all_ingredients:
        if name not in merged_prices:
            spec = fd.get_ingredient(name)
            if spec:
                merged_prices[name] = float(spec.get("price_usd_kg", 0.0))
    merged_prices.update(price_changes)

    optimized = build_feed_formulation(all_ingredients, species, stage, merged_prices,
                                       custom_requirements=None,
                                       enforce_anti_nutrients=True)
    new_blend = optimized.get("blend", {})
    candidates: List[Dict[str, Any]] = []
    for name in all_ingredients:
        old_pct = base_blend.get(name, 0.0)
        new_pct = new_blend.get(name, 0.0)
        if abs(new_pct - old_pct) > 1.0:
            direction = "increase" if new_pct > old_pct else "decrease"
            candidates.append({
                "ingredient": name,
                "old_pct": old_pct,
                "new_pct": new_pct,
                "price_usd_kg": merged_prices.get(name),
                "direction": direction,
                "impact": abs(new_pct - old_pct)
            })
    candidates.sort(key=lambda d: d["impact"], reverse=True)

    return {
        "success": optimized.get("success", False),
        "base_cost_usd_per_kg": sum(_price_vector(base_ingredients, prices)[i] *
                                     base_blend.get(name, 0.0) / 100.0
                                     for i, name in enumerate(base_ingredients)),
        "new_cost_usd_per_kg": optimized.get("cost_usd_per_kg", 0.0),
        "savings_usd_per_kg": 0.0,
        "optimized_blend": new_blend,
        "substitution_candidates": candidates,
        "scores": optimized.get("scores", {}),
        "evidence": optimized.get("evidence", [])
    }


def build_improvement_roadmap(formulation_result: Dict[str, Any],
                              price_changes: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """Generate a prioritized, effort/impact-ranked reformulation roadmap."""
    items: List[Dict[str, Any]] = []
    blend = formulation_result.get("blend", {})
    gaps = formulation_result.get("nutrient_gaps", [])
    scores = formulation_result.get("scores", {})

    for gap in gaps:
        nutrient = gap.get("nutrient", "")
        shortfall = gap.get("shortfall_pct", 0.0)
        if shortfall <= 0:
            continue
        # Find the cheapest ingredient that supplies this nutrient.
        best_source: Optional[str] = None
        best_value = 0.0
        for name, spec in fd.INGREDIENTS.items():
            val = float(spec.get(nutrient, 0.0))
            if val > best_value:
                best_value = val
                best_source = name
        if best_source:
            items.append({
                "action": f"Increase {best_source} to close {nutrient} shortfall ({shortfall:.2f}%)",
                "impact": _clamp(shortfall / 100.0),
                "effort": 0.3,
                "priority_score": _clamp((shortfall / 100.0) / 0.3)
            })

    if scores.get("cost_score", 1.0) < 0.8:
        items.append({
            "action": "Re-optimize blend when raw-material prices update; consider energy/protein substitutions.",
            "impact": 1.0 - scores.get("cost_score", 0.0),
            "effort": 0.5,
            "priority_score": _clamp((1.0 - scores.get("cost_score", 0.0)) / 0.5)
        })

    if scores.get("safety_score", 1.0) < 1.0:
        items.append({
            "action": "Reduce anti-nutrient contributors below species-specific ceiling before feeding.",
            "impact": 0.95,
            "effort": 0.7,
            "priority_score": _clamp(0.95 / 0.7)
        })

    # Seasonal substitution candidates based on seed-library price volatility proxies.
    seasonal = []
    for name in blend:
        spec = fd.get_ingredient(name)
        if spec and spec.get("category") == "feed_energy" and name != "maize":
            seasonal.append({
                "action": f"Seasonal: evaluate {name} vs maize at harvest lows for cost arbitrage.",
                "impact": 0.4,
                "effort": 0.2,
                "priority_score": 2.0
            })
    items.extend(seasonal)

    # Sort by priority_score descending, then by impact descending for ties.
    items.sort(key=lambda d: (-d["priority_score"], -d["impact"]))
    return {"items": items, "evidence": formulation_result.get("evidence", [])}


def run_harness(problem: Dict[str, Any]) -> Dict[str, Any]:
    """End-to-end harness entry point. Validates, selects framework, optimizes, prices, roadmaps, and synthesizes."""
    schema.validate_or_raise(problem, "intake")
    problem_type = problem.get("problem_type")
    species = problem.get("species_or_crop")
    stage = problem.get("growth_stage")
    ingredients = problem.get("ingredients", [])
    prices = problem.get("prices_usd_kg")
    limitations: List[str] = []

    if problem_type == "feed":
        result = build_feed_formulation(ingredients, species, stage, prices)
    elif problem_type == "biofertilizer":
        result = build_biofertilizer_blend(
            ingredients,
            target_cn_ratio=problem.get("target_cn_ratio", 25.0),
            target_n_pct=problem.get("target_nutrients", {}).get("nitrogen_pct_of_dm"),
            target_p_pct=problem.get("target_nutrients", {}).get("phosphorus_pct_of_dm"),
            target_k_pct=problem.get("target_nutrients", {}).get("potassium_pct_of_dm"),
            prices=prices)
    elif problem_type == "score_existing":
        result = score_existing_ration(problem.get("existing_ration", {}), species, stage, prices)
    elif problem_type == "substitution":
        result = price_volatility_substitution(
            problem.get("existing_ration", {}),
            problem.get("price_changes", {}),
            problem.get("alternatives", []),
            species, stage, prices)
    else:
        raise schema.ValidationError(f"Unknown problem_type {problem_type!r}")

    if not result.get("success"):
        limitations.append(result.get("message", "Optimization failed."))

    roadmap = build_improvement_roadmap(result, problem.get("price_changes"))

    deliverable = {
        "executive_summary": _executive_summary(result, roadmap),
        "inputs": problem,
        "scores": result.get("scores", {}),
        "findings": _findings(result),
        "roadmap": roadmap.get("items", []),
        "sources": result.get("evidence", []),
        "limitations": limitations
    }
    schema.validate_or_raise(deliverable, "deliverable")
    return deliverable


def _executive_summary(result: Dict[str, Any], roadmap: Dict[str, Any]) -> str:
    scores = result.get("scores", {})
    overall = scores.get("overall", 0.0)
    cost = result.get("cost_usd_per_kg", 0.0)
    verdict = "passes" if overall >= 0.9 else "needs attention" if overall >= 0.6 else "fails"
    items = roadmap.get("items", [])
    top_action = items[0].get("action", "No actions required.") if items else "No actions required."
    return (f"Blend {verdict} framework gates with overall score {overall:.2f}. "
            f"Cost {cost:.3f} USD/kg. Top priority: {top_action}")


def _findings(result: Dict[str, Any]) -> List[Dict[str, Any]]:
    out = []
    for gap in result.get("nutrient_gaps", []):
        out.append({"type": "risk", "text": f"{gap['nutrient']} shortfall: {gap['shortfall_pct']:.2f}%"})
    if result.get("anti_nutrient_mg_kg", 0.0) > 0:
        out.append({"type": "risk", "text": f"Anti-nutrient load: {result['anti_nutrient_mg_kg']:.2f} mg/kg"})
    scores = result.get("scores", {})
    for dim, val in scores.items():
        if val >= 0.95:
            out.append({"type": "strength", "text": f"{dim} is within target."})
        elif dim not in ("overall", "framework_grounding"):
            out.append({"type": "gap", "text": f"{dim} scored {val:.2f}; consider reformulation."})
    return out
