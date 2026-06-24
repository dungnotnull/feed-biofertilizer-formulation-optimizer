# -*- coding: utf-8 -*-
"""Production-grade JSON schema definitions and validation for the formulation optimizer.

Schemas are intentionally self-contained so the skill can validate inputs/outputs
without requiring external packages. If ``jsonschema`` is available it is used as
the engine; otherwise a small, deterministic fallback validator is used.
"""
from __future__ import annotations

import datetime
import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple, Union

PathLike = Union[str, os.PathLike]

INTAKE_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "required": ["problem_type", "species_or_crop", "ingredients"],
    "properties": {
        "problem_type": {"type": "string", "enum": ["feed", "biofertilizer", "score_existing", "substitution"]},
        "species_or_crop": {"type": "string"},
        "growth_stage": {"type": "string"},
        "ingredients": {
            "type": "array",
            "minItems": 1,
            "items": {"type": "string"}
        },
        "target_nutrients": {"type": "object"},
        "target_cn_ratio": {"type": "number"},
        "prices_usd_kg": {"type": "object"},
        "existing_ration": {"type": "object"},
        "anti_nutrient_ceiling_mg_kg": {"type": "number"},
        "price_changes": {"type": "object"},
        "alternatives": {"type": "array", "items": {"type": "string"}},
        "notes": {"type": "string"}
    }
}

FRAMEWORK_SELECTION_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "required": ["framework", "requirements", "evidence"],
    "properties": {
        "framework": {"type": "string"},
        "framework_citation": {"type": "string"},
        "requirements": {"type": "object"},
        "species": {"type": "string"},
        "stage": {"type": "string"},
        "crop_type": {"type": "string"},
        "evidence": {"type": "array", "items": {"type": "object"}},
        "scope": {"type": "string", "enum": ["in_scope", "out_of_scope", "disclaimer_required"]},
        "disclaimer": {"type": "string"}
    }
}

FORMULATION_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "required": ["success", "blend", "cost_usd_per_kg", "nutrients", "scores"],
    "properties": {
        "success": {"type": "boolean"},
        "message": {"type": "string"},
        "blend": {"type": "object"},
        "cost_usd_per_kg": {"type": "number"},
        "nutrients": {"type": "object"},
        "nutrient_gaps": {"type": "array"},
        "anti_nutrient_mg_kg": {"type": "number"},
        "scores": {"type": "object"},
        "evidence": {"type": "array", "items": {"type": "object"}}
    }
}

PRICE_REPORT_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "required": ["priced_ingredients", "substitution_candidates"],
    "properties": {
        "priced_ingredients": {"type": "object"},
        "substitution_candidates": {"type": "array"},
        "volatility_flags": {"type": "array"},
        "sources": {"type": "array", "items": {"type": "string"}},
        "offline": {"type": "boolean"}
    }
}

ROADMAP_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "required": ["items"],
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["action", "impact", "effort", "priority_score"]
            }
        },
        "evidence": {"type": "array"}
    }
}

DELIVERABLE_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "required": ["executive_summary", "inputs", "scores", "findings", "roadmap", "sources"],
    "properties": {
        "executive_summary": {"type": "string"},
        "inputs": {"type": "object"},
        "scores": {"type": "object"},
        "findings": {"type": "array", "items": {"type": "object"}},
        "roadmap": {"type": "array"},
        "sources": {"type": "array", "items": {"type": "object"}},
        "limitations": {"type": "array", "items": {"type": "string"}}
    }
}

SCHEMAS: Dict[str, Dict[str, Any]] = {
    "intake": INTAKE_SCHEMA,
    "framework_selection": FRAMEWORK_SELECTION_SCHEMA,
    "formulation": FORMULATION_SCHEMA,
    "price_report": PRICE_REPORT_SCHEMA,
    "roadmap": ROADMAP_SCHEMA,
    "deliverable": DELIVERABLE_SCHEMA
}


class ValidationError(Exception):
    """Raised when an instance does not conform to its schema."""
    pass


def _has_type(value: Any, t: str) -> bool:
    if t == "object":
        return isinstance(value, dict)
    if t == "array":
        return isinstance(value, list)
    if t == "string":
        return isinstance(value, str)
    if t == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if t == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if t == "boolean":
        return isinstance(value, bool)
    return True


def _validate(instance: Any, schema: Dict[str, Any], path: str = "") -> None:
    if schema.get("type") and not _has_type(instance, schema["type"]):
        raise ValidationError(f"{path}: expected {schema['type']}, got {type(instance).__name__}")

    if schema.get("type") == "object":
        for key in schema.get("required", []):
            if key not in instance:
                raise ValidationError(f"{path}: missing required field {key!r}")
        if "properties" in schema:
            for key, sub in schema["properties"].items():
                if key in instance:
                    _validate(instance[key], sub, f"{path}.{key}")
        if "minProperties" in schema and len(instance) < schema["minProperties"]:
            raise ValidationError(f"{path}: object must have at least {schema['minProperties']} properties")

    elif schema.get("type") == "array":
        if "minItems" in schema and len(instance) < schema["minItems"]:
            raise ValidationError(f"{path}: array must have at least {schema['minItems']} items")
        if "items" in schema:
            for idx, item in enumerate(instance):
                _validate(item, schema["items"], f"{path}[{idx}]")

    elif schema.get("type") == "string":
        if "enum" in schema and instance not in schema["enum"]:
            raise ValidationError(f"{path}: value {instance!r} not in enum {schema['enum']}")


def validate(instance: Any, schema_name: str) -> Tuple[bool, List[str]]:
    """Validate ``instance`` against the named schema.

    Returns a ``(success, errors)`` tuple so callers can choose whether to raise.
    """
    schema = SCHEMAS.get(schema_name)
    if schema is None:
        return False, [f"Unknown schema {schema_name!r}"]
    try:
        _validate(instance, schema)
        return True, []
    except ValidationError as exc:
        return False, [str(exc)]


def validate_or_raise(instance: Any, schema_name: str) -> None:
    """Validate and raise ``ValidationError`` on failure."""
    ok, errs = validate(instance, schema_name)
    if not ok:
        raise ValidationError("; ".join(errs))


def load_json(path: PathLike) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def dump_json(path: PathLike, data: Any) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
