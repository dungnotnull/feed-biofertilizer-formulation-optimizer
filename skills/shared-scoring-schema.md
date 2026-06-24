---
name: shared-scoring-schema
description: Common scoring dimensions and quality gates for science-industry cluster skills
---

## Purpose

This document defines the shared scoring schema used across `science-industry` cluster skills. It ensures consistency in how formulations, analyses, and recommendations are scored, enabling cross-skill comparability and reuse.

## Core Scoring Dimensions

All science-industry skills should report scores on these dimensions where applicable. Scores range from 0.0 (fails) to 1.0 (excellent), with `overall` being the minimum of all dimension scores.

### Technical Performance Dimensions

| Dimension | Description | Calculation Framework |
|-----------|-------------|----------------------|
| `energy_score` | Achievement of energy/metabolizable targets | Ratio of achieved to required energy, capped at 1.0 |
| `protein_score` | Achievement of protein/amino acid targets | Ratio of achieved to required protein, capped at 1.0 |
| `amino_acid_score` | First-limiting amino acid (lysine, methionine) | Minimum of limiting amino acid ratios |
| `mineral_score` | Achievement of mineral (Ca, P, K) targets | Ratio of achieved to required minerals |
| `npk_score` | Bio-fertilizer NPK target achievement | Minimum of N, P, K individual ratios |

### Safety and Compliance Dimensions

| Dimension | Description | Calculation Framework |
|-----------|-------------|----------------------|
| `safety_score` | Anti-nutrient and toxin ceiling compliance | 1.0 if under ceiling, 0.0 if exceeded |
| `regulatory_score` | Regulatory framework compliance | Binary: 1.0 if compliant, 0.0 if not |
| `cn_score` | Bio-fertilizer carbon-nitrogen ratio accuracy | Inverse of deviation from target, normalized |

### Economic Dimensions

| Dimension | Description | Calculation Framework |
|-----------|-------------|----------------------|
| `cost_score` | Least-cost optimization performance | 1.0 - (actual_cost / max_reference_cost), normalized |
| `efficiency_score` | Resource utilization efficiency | Output per unit input ratio, normalized |

### Framework Dimensions

| Dimension | Description | Calculation Framework |
|-----------|-------------|----------------------|
| `framework_grounding` | Use of recognized, citable frameworks | Binary: 1.0 if grounded, 0.0 if ad-hoc |
| `evidence_quality` | Strength of supporting evidence | Tiers: Systematic Review (1.0) > Meta-Analysis (0.9) > RCT (0.8) > Cohort (0.6) > Expert Opinion (0.4) > Blog (0.2) |

### Overall Score

```
overall = min(all_applicable_dimension_scores)
```

The overall score is the minimum of all applicable dimensions because a system is only as strong as its weakest constraint. This ensures no critical failure is masked by strong performance in other areas.

## Quality Gates

### Evidence Gate

Every material claim must be traceable to a cited source or a prior step in the analysis.

**Evidence Tier Hierarchy** (highest to lowest):
1. Systematic Reviews and Meta-Analyses
2. Randomized Controlled Trials / Benchmark Studies
3. Cohort Studies / Field Trials
4. Expert Consensus / National Standards (NRC, FAO, AAFCO)
5. Expert Opinion / Technical Reports
6. Industry Blogs / Vendor Documentation

**Requirement**: Prefer the highest available evidence tier. When lower tiers are used, explicitly state the limitation.

### Framework Gate

All scoring must be grounded in named, recognized frameworks — never ad-hoc criteria.

**Recognized Frameworks** (examples):
- NRC (National Research Council) nutrient requirements
- FAO (Food and Agriculture Organization) standards
- AAFCO (Association of American Feed Control Officials) definitions
- INRAE/CVB feed evaluation systems
- Peer-reviewed research from recognized institutions

**Requirement**: Every score must cite the framework it derives from. Scores without framework grounding are invalid.

### Challenge Gate

A devil's-advocate pass must stress-test the recommendation before it is shown to the user.

**Challenge Checklist**:
- [ ] What if key assumptions are wrong?
- [ ] What if prices/requirements change by 20%?
- [ ] What are the failure modes?
- [ ] Is there a simpler approach that achieves the same goal?
- [ ] Would this recommendation hold under regulatory scrutiny?

**Requirement**: Run the challenge gate before delivering any sensitive or regulated output.

## Evidence Citation Format

All evidence citations should follow this structure:

```json
{
  "source": "Framework or institution name",
  "claim": "Specific assertion being supported",
  "url": "Direct link to source (if available)",
  "tier": "Evidence tier (systematic_review, meta_analysis, rct, cohort, expert, blog)",
  "year": "Publication year",
  "doi": "DOI identifier (if available)"
}
```

## Extension Points

Future science-industry skills can extend this schema by:

1. **Adding New Dimensions**: Follow the naming pattern `*_score`. Document the calculation framework.
2. **Adding New Evidence Tiers**: Insert at appropriate rank in the tier hierarchy.
3. **Adding New Frameworks**: Document in the recognized frameworks list.
4. **Specialized Scoring**: Add dimension-specific sub-scores (e.g., `amino_acid_score` may break down into `lysine_score`, `methionine_score`).

**Constraint**: The `overall` score must always be the minimum of all applicable dimension scores. Do not change this calculation.

## Cluster Integration

This schema is referenced by:
- `feed-biofertilizer-formulation-optimizer` (main.md)
- Future precision-agriculture skills (to be added)
- Future soil-analysis skills (to be added)

Skills implementing this schema should include a reference in their main harness:

```yaml
## Scoring
This skill uses the science-industry shared scoring schema (see `skills/shared-scoring-schema.md`).
All scores are traceable to named frameworks and pass the three quality gates: evidence, framework, and challenge.
```
