# CLAUDE.md — Feed / Bio-fertilizer Formulation Optimizer

**Skill slug:** `feed-biofertilizer-formulation-optimizer`
**Source idea:** #170 (Vietnamese backlog `ideas.md`)
**Cluster:** science-industry — Science, Engineering & Industry
**Tagline:** Least-cost, nutrient-balanced feed and bio-fertilizer formulation with live raw-material price tracking.
**Current phase:** Phase 5 — Complete ✅ Ready for go-live and open-source

## Problem This Skill Solves
Small producers formulate animal feed and bio-fertilizer by rule of thumb, over-spending on raw materials while missing nutrient targets or safety limits. This skill builds nutrient-balanced, least-cost formulations against published requirement tables, validates them against safety/anti-nutrient constraints, and continuously tracks raw-material price volatility to keep input cost minimal.

## Harness Flow (Summary)
1. **Intake** → `sub-evaluation-framework-selector` gathers inputs and frames the problem.
2. **Screen / select** → `sub-formulation-scoring-engine` selects the governing framework and screens risk/scope.
3. **Score / analyze** → `sub-price-volatility-tracker` produces a multi-dimensional score against named frameworks.
4. **Knowledge refresh** → optional `tools/knowledge_updater.py` run keeps SECOND-KNOWLEDGE-BRAIN.md current.
5. **Gate** → quality / evidence gates must pass.
6. **Synthesize** → main harness emits the scored deliverable + prioritized improvement roadmap.

## Sub-skills
- `skills/sub-evaluation-framework-selector.md` — Select the right requirement table (species, growth stage, crop) and constraint set for the formulation problem.
- `skills/sub-formulation-scoring-engine.md` — Run least-cost linear programming and score the blend against nutrient targets, anti-nutrient limits, and safety ceilings.
- `skills/sub-price-volatility-tracker.md` — Track raw-material spot prices and flag substitutions that reduce cost while holding nutrient constraints.
- `skills/sub-improvement-roadmap.md` — Output a prioritized reformulation roadmap with cost/nutrient trade-offs and seasonal substitution plan.

## Tools Required
WebSearch, WebFetch, Read, Write, Bash

## Knowledge Sources (for crawl + reasoning)
- NRC nutrient requirement publications (nationalacademies.org)
- FAO feed and fertilizer databases (fao.org)
- Feedipedia (INRAE/CIRAD/AFZ/FAO) ingredient composition tables
- USDA market price reports (ams.usda.gov)
- ArXiv / Google Scholar for precision-nutrition and bio-fertilizer microbiology research

## Supporting Python Tools
- `tools/knowledge_updater.py` — crawl4ai + WebSearch pipeline that fetches latest papers/reports from the domain sources above, scores by recency + relevance, deduplicates by URL/DOI hash, and appends to `SECOND-KNOWLEDGE-BRAIN.md`. Recommended schedule: weekly cron.

## Active Development Tasks
- [x] Scaffold all required deliverables
- [x] Define >=3 sub-skills with quality gates
- [x] Ground scoring in named world-renowned frameworks
- [x] Wire knowledge_updater crawl sources
- [x] Expand SECOND-KNOWLEDGE-BRAIN with first live crawl batch
- [x] Add regression fixtures from the test scenarios
- [x] Create shared-scoring-schema.md for cluster integration
- [x] Complete all 5 development phases

## Reference Docs (this folder)
- `PROJECT-detail.md` — full technical spec
- `PROJECT-DEVELOPMENT-PHASE-TRACKING.md` — phase roadmap
- `SECOND-KNOWLEDGE-BRAIN.md` — self-improving knowledge base
- `skills/main.md` — harness entry point
