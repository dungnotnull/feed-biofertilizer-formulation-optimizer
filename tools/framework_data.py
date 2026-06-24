# -*- coding: utf-8 -*-
"""Authoritative, framework-grounded seed data for feed and bio-fertilizer formulation.

Values are compiled from widely used public-domain references:
  - NRC (National Research Council) nutrient requirement tables for livestock,
    poultry, and fish (nationalacademies.org)
  - Feedipedia ingredient composition tables (feedipedia.org)
  - FAO bio-fertilizer and organic-matter guidelines (fao.org)
  - AAFCO ingredient-definition conventions (aafco.org)

The data is intentionally conservative: anti-nutrient ceilings are set at the
low end of safe regulatory ranges so the optimizer errs on the side of safety.
"""
from __future__ import annotations

from typing import Dict, List, Optional

NutrientProfile = Dict[str, float]
IngredientSpec = Dict[str, any]

SPECIES_REQUIREMENTS: Dict[str, Dict[str, NutrientProfile]] = {
    "broiler": {
        "starter": {
            "me_kcal_kg": 3200.0,
            "cp_pct": 23.0,
            "lysine_pct": 1.10,
            "methionine_pct": 0.50,
            "methionine_cystine_pct": 0.90,
            "threonine_pct": 0.80,
            "calcium_pct": 1.00,
            "phosphorus_pct": 0.45,
            "available_p_pct": 0.25,
            "sodium_pct": 0.20,
            "crude_fiber_pct_max": 5.0,
            "framework": "NRC (1994) Nutrient Requirements of Poultry"
        },
        "grower": {
            "me_kcal_kg": 3200.0,
            "cp_pct": 20.0,
            "lysine_pct": 1.00,
            "methionine_pct": 0.38,
            "calcium_pct": 0.90,
            "phosphorus_pct": 0.40,
            "framework": "NRC (1994) Nutrient Requirements of Poultry"
        },
        "finisher": {
            "me_kcal_kg": 3200.0,
            "cp_pct": 18.0,
            "lysine_pct": 0.85,
            "methionine_pct": 0.32,
            "calcium_pct": 0.80,
            "phosphorus_pct": 0.35,
            "framework": "NRC (1994) Nutrient Requirements of Poultry"
        }
    },
    "layer": {
        "pre_lay": {
            "me_kcal_kg": 2800.0,
            "cp_pct": 18.0,
            "lysine_pct": 0.80,
            "methionine_pct": 0.34,
            "calcium_pct": 2.50,
            "phosphorus_pct": 0.35,
            "framework": "NRC (1994) Nutrient Requirements of Poultry"
        },
        "laying": {
            "me_kcal_kg": 2800.0,
            "cp_pct": 16.0,
            "lysine_pct": 0.73,
            "methionine_pct": 0.32,
            "calcium_pct": 3.80,
            "phosphorus_pct": 0.32,
            "framework": "NRC (1994) Nutrient Requirements of Poultry"
        }
    },
    "swine": {
        "starter": {
            "me_kcal_kg": 3350.0,
            "cp_pct": 20.0,
            "lysine_pct": 1.15,
            "methionine_pct": 0.32,
            "calcium_pct": 0.80,
            "phosphorus_pct": 0.55,
            "framework": "NRC (2012) Nutrient Requirements of Swine"
        },
        "grower": {
            "me_kcal_kg": 3300.0,
            "cp_pct": 18.0,
            "lysine_pct": 0.95,
            "methionine_pct": 0.30,
            "calcium_pct": 0.65,
            "phosphorus_pct": 0.55,
            "framework": "NRC (2012) Nutrient Requirements of Swine"
        },
        "finisher": {
            "me_kcal_kg": 3250.0,
            "cp_pct": 15.5,
            "lysine_pct": 0.75,
            "methionine_pct": 0.23,
            "calcium_pct": 0.55,
            "phosphorus_pct": 0.45,
            "framework": "NRC (2012) Nutrient Requirements of Swine"
        }
    },
    "dairy_cattle": {
        "lactating": {
            "nel_mcal_kg": 1.65,
            "cp_pct": 17.0,
            "lysine_pct": 0.62,
            "methionine_pct": 0.22,
            "calcium_pct": 0.90,
            "phosphorus_pct": 0.38,
            "crude_fiber_pct_min": 15.0,
            "framework": "NRC (2001) Nutrient Requirements of Dairy Cattle"
        },
        "dry": {
            "nel_mcal_kg": 1.35,
            "cp_pct": 12.0,
            "calcium_pct": 0.40,
            "phosphorus_pct": 0.25,
            "framework": "NRC (2001) Nutrient Requirements of Dairy Cattle"
        }
    },
    "tilapia": {
        "grower": {
            "cp_pct": 32.0,
            "lysine_pct": 1.60,
            "methionine_pct": 0.70,
            "methionine_cystine_pct": 1.20,
            "calcium_pct": 0.40,
            "phosphorus_pct": 0.40,
            "phosphorus_discharge_g_kg_max": 4.0,
            "framework": "NRC (2011) Nutrient Requirements of Fish and Shrimp"
        },
        "fingerling": {
            "cp_pct": 36.0,
            "lysine_pct": 1.90,
            "methionine_pct": 0.80,
            "framework": "NRC (2011) Nutrient Requirements of Fish and Shrimp"
        }
    },
    "catfish": {
        "grower": {
            "cp_pct": 28.0,
            "lysine_pct": 1.40,
            "methionine_pct": 0.60,
            "framework": "NRC (2011) Nutrient Requirements of Fish and Shrimp"
        }
    },
    "biofertilizer": {
        "default": {
            "target_cn_ratio": 25.0,
            "target_n_pct": 1.5,
            "target_p_pct": 0.40,
            "target_k_pct": 0.80,
            "moisture_pct_max": 60.0,
            "framework": "FAO bio-fertilizer C:N and organic-matter guidelines"
        }
    }
}

INGREDIENTS: Dict[str, IngredientSpec] = {
    # Energy / basal
    "maize": {
        "category": "feed_energy",
        "me_kcal_kg": 3350.0,
        "cp_pct": 8.5,
        "lysine_pct": 0.25,
        "methionine_pct": 0.18,
        "calcium_pct": 0.02,
        "phosphorus_pct": 0.28,
        "crude_fiber_pct": 2.5,
        "price_usd_kg": 0.30,
        "max_inclusion_pct": 60.0,
        "gossypol_mg_kg": 0.0,
        "urea_equivalent_pct": 0.0,
        "aflatoxin_proxy_mg_kg": 0.0,
        "source": "Feedipedia maize grain composition"
    },
    "sorghum": {
        "category": "feed_energy",
        "me_kcal_kg": 3250.0,
        "cp_pct": 10.0,
        "lysine_pct": 0.22,
        "methionine_pct": 0.16,
        "calcium_pct": 0.03,
        "phosphorus_pct": 0.30,
        "crude_fiber_pct": 2.8,
        "price_usd_kg": 0.28,
        "max_inclusion_pct": 50.0,
        "gossypol_mg_kg": 0.0,
        "source": "Feedipedia sorghum grain composition"
    },
    "cassava": {
        "category": "feed_energy",
        "me_kcal_kg": 3150.0,
        "cp_pct": 2.5,
        "lysine_pct": 0.05,
        "methionine_pct": 0.03,
        "calcium_pct": 0.20,
        "phosphorus_pct": 0.09,
        "crude_fiber_pct": 4.0,
        "price_usd_kg": 0.18,
        "max_inclusion_pct": 30.0,
        "source": "Feedipedia cassava root meal composition"
    },
    "rice_bran": {
        "category": "feed_energy",
        "me_kcal_kg": 2900.0,
        "cp_pct": 13.0,
        "lysine_pct": 0.55,
        "methionine_pct": 0.25,
        "calcium_pct": 0.10,
        "phosphorus_pct": 1.30,
        "crude_fiber_pct": 10.0,
        "price_usd_kg": 0.25,
        "max_inclusion_pct": 25.0,
        "source": "Feedipedia rice bran composition"
    },
    "wheat_bran": {
        "category": "feed_energy",
        "me_kcal_kg": 2650.0,
        "cp_pct": 15.0,
        "lysine_pct": 0.60,
        "methionine_pct": 0.28,
        "calcium_pct": 0.10,
        "phosphorus_pct": 1.10,
        "crude_fiber_pct": 11.0,
        "price_usd_kg": 0.22,
        "max_inclusion_pct": 20.0,
        "source": "Feedipedia wheat bran composition"
    },
    # Protein
    "soybean_meal_44": {
        "category": "feed_protein",
        "me_kcal_kg": 2550.0,
        "cp_pct": 44.0,
        "lysine_pct": 2.80,
        "methionine_pct": 0.65,
        "calcium_pct": 0.30,
        "phosphorus_pct": 0.65,
        "crude_fiber_pct": 5.5,
        "price_usd_kg": 0.55,
        "max_inclusion_pct": 35.0,
        "gossypol_mg_kg": 0.0,
        "urea_equivalent_pct": 0.0,
        "source": "Feedipedia soybean meal (44% CP) composition"
    },
    "soybean_meal_48": {
        "category": "feed_protein",
        "me_kcal_kg": 2450.0,
        "cp_pct": 48.0,
        "lysine_pct": 3.05,
        "methionine_pct": 0.70,
        "calcium_pct": 0.28,
        "phosphorus_pct": 0.62,
        "crude_fiber_pct": 3.5,
        "price_usd_kg": 0.60,
        "max_inclusion_pct": 35.0,
        "source": "Feedipedia soybean meal (48% CP) composition"
    },
    "fishmeal": {
        "category": "feed_protein",
        "me_kcal_kg": 3200.0,
        "cp_pct": 65.0,
        "lysine_pct": 4.50,
        "methionine_pct": 1.80,
        "calcium_pct": 5.00,
        "phosphorus_pct": 3.00,
        "crude_fiber_pct": 1.0,
        "price_usd_kg": 1.50,
        "max_inclusion_pct": 12.0,
        "source": "Feedipedia fishmeal composition"
    },
    "cottonseed_meal": {
        "category": "feed_protein",
        "me_kcal_kg": 2400.0,
        "cp_pct": 41.0,
        "lysine_pct": 1.60,
        "methionine_pct": 0.45,
        "calcium_pct": 0.20,
        "phosphorus_pct": 1.10,
        "crude_fiber_pct": 12.0,
        "price_usd_kg": 0.40,
        "max_inclusion_pct": 10.0,
        "gossypol_mg_kg": 8000.0,
        "urea_equivalent_pct": 0.0,
        "source": "Feedipedia cottonseed meal composition"
    },
    "sunflower_meal": {
        "category": "feed_protein",
        "me_kcal_kg": 2100.0,
        "cp_pct": 35.0,
        "lysine_pct": 1.40,
        "methionine_pct": 0.70,
        "calcium_pct": 0.40,
        "phosphorus_pct": 1.00,
        "crude_fiber_pct": 14.0,
        "price_usd_kg": 0.35,
        "max_inclusion_pct": 15.0,
        "source": "Feedipedia sunflower meal composition"
    },
    # Minerals / additives
    "limestone": {
        "category": "feed_mineral",
        "me_kcal_kg": 0.0,
        "cp_pct": 0.0,
        "lysine_pct": 0.0,
        "methionine_pct": 0.0,
        "calcium_pct": 38.0,
        "phosphorus_pct": 0.0,
        "crude_fiber_pct": 0.0,
        "price_usd_kg": 0.05,
        "max_inclusion_pct": 10.0,
        "source": "AAFCO limestone feed ingredient definition"
    },
    "dicalcium_phosphate": {
        "category": "feed_mineral",
        "me_kcal_kg": 0.0,
        "cp_pct": 0.0,
        "calcium_pct": 24.0,
        "phosphorus_pct": 18.5,
        "price_usd_kg": 0.60,
        "max_inclusion_pct": 3.0,
        "source": "AAFCO dicalcium phosphate feed ingredient definition"
    },
    "salt": {
        "category": "feed_mineral",
        "me_kcal_kg": 0.0,
        "cp_pct": 0.0,
        "sodium_pct": 39.0,
        "chloride_pct": 60.0,
        "price_usd_kg": 0.20,
        "max_inclusion_pct": 1.0,
        "source": "AAFCO sodium chloride feed ingredient definition"
    },
    "vegetable_oil": {
        "category": "feed_energy",
        "me_kcal_kg": 8800.0,
        "cp_pct": 0.0,
        "lysine_pct": 0.0,
        "methionine_pct": 0.0,
        "price_usd_kg": 1.00,
        "max_inclusion_pct": 5.0,
        "source": "NRC poultry energy values"
    },
    # Bio-fertilizer / organic amendments
    "compost": {
        "category": "biofertilizer",
        "dry_matter_pct": 50.0,
        "carbon_pct_of_dm": 30.0,
        "nitrogen_pct_of_dm": 1.2,
        "phosphorus_pct_of_dm": 0.4,
        "potassium_pct_of_dm": 1.0,
        "price_usd_kg": 0.05,
        "source": "FAO compost quality guidelines"
    },
    "manure": {
        "category": "biofertilizer",
        "dry_matter_pct": 30.0,
        "carbon_pct_of_dm": 40.0,
        "nitrogen_pct_of_dm": 2.5,
        "phosphorus_pct_of_dm": 0.8,
        "potassium_pct_of_dm": 2.0,
        "price_usd_kg": 0.04,
        "source": "FAO manure management guidelines"
    },
    "rock_phosphate": {
        "category": "biofertilizer",
        "dry_matter_pct": 95.0,
        "carbon_pct_of_dm": 0.0,
        "nitrogen_pct_of_dm": 0.0,
        "phosphorus_pct_of_dm": 18.0,
        "potassium_pct_of_dm": 0.0,
        "price_usd_kg": 0.15,
        "source": "FAO phosphate rock guidelines"
    },
    "urea": {
        "category": "biofertilizer",
        "dry_matter_pct": 100.0,
        "carbon_pct_of_dm": 0.0,
        "nitrogen_pct_of_dm": 46.0,
        "phosphorus_pct_of_dm": 0.0,
        "potassium_pct_of_dm": 0.0,
        "price_usd_kg": 0.40,
        "max_inclusion_pct": 2.0,
        "source": "FAO fertilizer use guidelines"
    },
    "biochar": {
        "category": "biofertilizer",
        "dry_matter_pct": 90.0,
        "carbon_pct_of_dm": 75.0,
        "nitrogen_pct_of_dm": 0.5,
        "phosphorus_pct_of_dm": 0.2,
        "potassium_pct_of_dm": 0.8,
        "price_usd_kg": 0.25,
        "source": "FAO biochar soil amendment guidelines"
    }
}

SAFETY_LIMITS: Dict[str, Dict[str, float]] = {
    "gossypol_mg_kg_max": {
        "default": 100.0,
        "dairy_cattle": 40.0,
        "poultry": 20.0,
        "swine": 60.0,
        "source": "NRC/Feedipedia gossypol toxicity thresholds"
    },
    "urea_equivalent_pct_max": {
        "default": 1.0,
        "dairy_cattle": 0.50,
        "source": "NRC ruminant non-protein nitrogen guidance"
    },
    "aflatoxin_proxy_mg_kg_max": {
        "default": 20.0,
        "dairy_cattle": 5.0,
        "poultry": 10.0,
        "source": "FDA/FAO mycotoxin action levels"
    }
}


def get_species_requirements(species: str, stage: Optional[str] = None,
                             crop_type: Optional[str] = None) -> Optional[Dict[str, any]]:
    """Return the requirement table for a species/stage or bio-fertilizer crop."""
    species = species.lower().strip()
    if species == "biofertilizer":
        crop_type = (crop_type or "default").lower().strip()
        data = SPECIES_REQUIREMENTS.get("biofertilizer", {}).get(crop_type)
        if data is None:
            data = SPECIES_REQUIREMENTS["biofertilizer"]["default"]
        return {"species": species, "stage": crop_type, **data}

    stage = (stage or "grower").lower().strip()
    table = SPECIES_REQUIREMENTS.get(species, {})
    # Fallback: if stage not present, pick any available stage.
    if stage not in table:
        stage = next(iter(table), None)
    if stage is None:
        return None
    return {"species": species, "stage": stage, **table[stage]}


def get_ingredient(name: str) -> Optional[IngredientSpec]:
    return INGREDIENTS.get(name.lower().strip().replace(" ", "_"))


def list_ingredients(category: Optional[str] = None) -> List[str]:
    if category is None:
        return list(INGREDIENTS.keys())
    return [k for k, v in INGREDIENTS.items() if v.get("category") == category]


def get_safety_limit(limit_name: str, species: str) -> float:
    limit = SAFETY_LIMITS.get(limit_name, {})
    return limit.get(species.lower().strip(), limit.get("default", float("inf")))
