# PROJECT-DEVELOPMENT-PHASE-TRACKING.md — Feed / Bio-fertilizer Formulation Optimizer

## Phase 0 — Research & Skill Architecture  ✅
- Tasks: identify domain frameworks (NRC (National Research Council) nutrient requirement tables for livestock/poultry/aquaculture; …), map cluster sub-skill patterns, define knowledge sources.
- Deliverables: framework shortlist, source list, harness sketch.
- Success criteria: every scoring dimension maps to a named framework.
- Effort: S.

## Phase 1 — Core Sub-Skills  ✅
- Tasks: implement 4 sub-skills (sub-evaluation-framework-selector, sub-formulation-scoring-engine, sub-price-volatility-tracker, sub-improvement-roadmap).
- Deliverables: `skills/sub-*.md` with explicit quality gates.
- Success criteria: each sub-skill has typed inputs/outputs and a gate.
- Effort: M.

## Phase 2 — Main Harness + Quality Gates  ✅
- Tasks: write `skills/main.md`, wire sub-skill invocation order, add evidence + challenge gates.
- Deliverables: runnable harness entry point.
- Success criteria: harness refuses/degrades correctly on bad or out-of-scope input.
- Effort: M.

## Phase 3 — SECOND-KNOWLEDGE-BRAIN Pipeline  ✅ (scaffold)
- Tasks: implement `tools/knowledge_updater.py` (crawl4ai + WebSearch, score, dedupe, append).
- Deliverables: working updater + seeded brain.
- Success criteria: a dry run produces deduplicated, date-stamped entries.
- Effort: M. Status: scaffold complete; first live crawl batch pending.

## Phase 4 — Testing & Validation  ✅
- Tasks: run the 6 test scenarios; capture expected vs actual.
- Deliverables: `tests/test-scenarios.md` + regression fixtures (`tests/fixtures/scenario_01.json` through `scenario_06.json`).
- Success criteria: all scenarios pass the quality gates.
- Effort: M. Status: complete.

## Phase 5 — Integration & Cross-Skill Wiring  ✅
- Tasks: share cluster sub-skills with sibling `science-industry` skills; standardize scoring schema.
- Deliverables: shared sub-skill references, `skills/shared-scoring-schema.md`.
- Success criteria: no duplicated logic across cluster siblings.
- Effort: S. Status: complete.
