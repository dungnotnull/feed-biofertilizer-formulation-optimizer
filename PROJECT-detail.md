# PROJECT-detail.md — Feed / Bio-fertilizer Formulation Optimizer

## Executive Summary
This skill is a full Claude harness that turns least-cost, nutrient-balanced feed and bio-fertilizer formulation with live raw-material price tracking. It operates research-first: every material judgment is grounded in a named, citable framework and, where possible, a freshly retrieved source. It produces a professional-grade deliverable: a multi-dimensional score against the chosen framework plus a prioritized, effort/impact-ranked improvement roadmap.

## Problem Statement
Small producers formulate animal feed and bio-fertilizer by rule of thumb, over-spending on raw materials while missing nutrient targets or safety limits. This skill builds nutrient-balanced, least-cost formulations against published requirement tables, validates them against safety/anti-nutrient constraints, and continuously tracks raw-material price volatility to keep input cost minimal.

## Target Users & Use Cases
Primary users are practitioners and decision-makers in the **Science, Engineering & Industry** domain. Trigger examples:
1. Broiler farmer wants a starter ration meeting NRC energy/protein at minimum cost from local maize, soybean meal, and fishmeal.
2. User asks for a bio-fertilizer blend with a target C:N ratio from compost, manure, and rock phosphate.
3. Soybean-meal price spikes; skill proposes a least-cost substitution holding lysine/methionine constraints.
4. Tilapia grower needs an aquaculture feed within a phosphorus-discharge ceiling for environmental compliance.
5. User submits an existing ration; skill scores it against NRC and shows the cost saving from reformulation.
6. Dairy cow ration must avoid an anti-nutrient ceiling (e.g., gossypol from cottonseed); skill enforces the limit.

## Harness Architecture
```
/feed-biofertilizer-formulation-optimizer (main.md harness)
  -> sub-evaluation-framework-selector              [intake / framing]
  -> sub-formulation-scoring-engine              [framework selection / risk-scope screen]
  -> knowledge refresh   [SECOND-KNOWLEDGE-BRAIN via knowledge_updater.py]
  -> sub-price-volatility-tracker              [multi-dimensional scoring]
  -> evidence + challenge gate
  -> improvement roadmap [prioritized, effort/impact]
  -> SYNTHESIZE          [final scored deliverable]
```

## Full Sub-Skill Catalog
### sub-evaluation-framework-selector
- **Purpose:** Select the right requirement table (species, growth stage, crop) and constraint set for the formulation problem.
- **Inputs:** outputs of the prior stage + user-provided context.
- **Outputs:** structured findings passed to the next stage.
- **Tools:** WebSearch, WebFetch, Read, Write, Bash
- **Quality gate:** output is schema-valid, evidence-linked, and framework-grounded before the harness proceeds.
### sub-formulation-scoring-engine
- **Purpose:** Run least-cost linear programming and score the blend against nutrient targets, anti-nutrient limits, and safety ceilings.
- **Inputs:** outputs of the prior stage + user-provided context.
- **Outputs:** structured findings passed to the next stage.
- **Tools:** WebSearch, WebFetch, Read, Write, Bash
- **Quality gate:** output is schema-valid, evidence-linked, and framework-grounded before the harness proceeds.
### sub-price-volatility-tracker
- **Purpose:** Track raw-material spot prices and flag substitutions that reduce cost while holding nutrient constraints.
- **Inputs:** outputs of the prior stage + user-provided context.
- **Outputs:** structured findings passed to the next stage.
- **Tools:** WebSearch, WebFetch, Read, Write, Bash
- **Quality gate:** output is schema-valid, evidence-linked, and framework-grounded before the harness proceeds.
### sub-improvement-roadmap
- **Purpose:** Output a prioritized reformulation roadmap with cost/nutrient trade-offs and seasonal substitution plan.
- **Inputs:** outputs of the prior stage + user-provided context.
- **Outputs:** structured findings passed to the next stage.
- **Tools:** WebSearch, WebFetch, Read, Write, Bash
- **Quality gate:** output is schema-valid, evidence-linked, and framework-grounded before the harness proceeds.

## Skill File Format Specification
Every skill file uses YAML frontmatter (`name`, `description`) followed by the required sections: Role & Persona, Workflow (Harness Flow), Sub-skills Available, Tools, Output Format, Quality Gates. The main harness invokes sub-skills via the Skill tool in the order shown above.

## E2E Execution Flow
1. Parse the user request; if inputs are insufficient, `sub-evaluation-framework-selector` asks targeted intake questions.
2. `sub-formulation-scoring-engine` selects the governing framework(s) and screens scope/risk; branch to a refusal or disclaimer if out of scope.
3. Refresh knowledge if the brain is stale (>7 days) and WebSearch/WebFetch are available; otherwise degrade gracefully to internal knowledge with a stated limitation.
4. `sub-price-volatility-tracker` scores each dimension, citing evidence per claim.
5. Run the evidence/quality gate(s) and a devil's-advocate challenge pass.
6. Emit the scored report + roadmap in the Output Format below.

## SECOND-KNOWLEDGE-BRAIN Integration
- **Sources:** NRC nutrient requirement publications (nationalacademies.org); FAO feed and fertilizer databases (fao.org); Feedipedia (INRAE/CIRAD/AFZ/FAO) ingredient composition tables; USDA market price reports (ams.usda.gov); ArXiv / Google Scholar for precision-nutrition and bio-fertilizer microbiology research
- **Crawl config:** see `tools/knowledge_updater.py` (ArXiv categories q-bio.QM; domain queries seeded from the idea).
- **Append format:** date-stamped entries with Title, Authors, Year, Venue, DOI/URL, key finding, relevance note; deduplicated by URL/DOI hash.

## Supporting Tools Spec — knowledge_updater.py
- **Inputs:** search queries + source list (in-file config), optional `--since` date.
- **Outputs:** appended entries in `SECOND-KNOWLEDGE-BRAIN.md` + a run log.
- **Schedule:** weekly cron (graceful no-op when offline).

## Quality Gates
- **Evidence gate:** every material claim is traceable to a cited source or a prior step; prefer the highest evidence tier available.
- **Framework gate:** all scoring is grounded in the named frameworks below — never ad-hoc criteria.
- **Challenge gate:** a devil's-advocate pass has stress-tested the recommendation before it is shown.

## Test Scenarios
See `tests/test-scenarios.md` (>=5 concrete scenarios with expected harness behavior).

## Key Design Decisions
1. Framework-grounded scoring only — no ad-hoc rubrics.
2. Research-first with graceful degradation when offline.
3. Composable sub-skills (>=3) so cluster siblings can reuse them.
4. Deliverable is an artifact (scored report + roadmap), not a chat reply.
5. Evidence/quality gate enforced before any sensitive/regulated output.
