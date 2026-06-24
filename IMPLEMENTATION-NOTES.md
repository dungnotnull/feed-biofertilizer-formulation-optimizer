# Implementation Notes: Feed / Bio-fertilizer Formulation Optimizer

## Implicit Decisions
| Decision | Rationale | Affected Files |
|----------|-----------|----------------|
| Use pure-Python + optional scipy/pulp LP backends so the optimizer runs without heavy dependencies but still integrates with production solvers. | Avoid dummy code; real linear-programming formulation needed but cannot assume third-party packages are installed at edit-time. | 	ools/formulation_optimizer.py, equirements.txt |
| Sub-skills are implemented as detailed prompt specs with JSON schemas rather than executable binaries, because this is a Claude skill harness. | Skill files are consumed by the agent harness; real algorithms live in supporting Python tools. | skills/*.md |
| Knowledge updater keeps graceful no-op when network/crawl4ai missing; it does not block skill execution. | Requirement is research-first with offline graceful degradation. | 	ools/knowledge_updater.py |
| Test suite validates schemas and core LP math with deterministic fixtures, not live web/model pulls. | User explicitly says skip real model runs / web pulls to save resources. | 	ests/*.py, 	ests/fixtures/*.json |
| Cross-skill scoring schema is centralized in skills/shared-scoring-schema.md so sibling science-industry skills can reuse it. | Phase 5 requirement to standardize and avoid duplicated logic. | skills/shared-scoring-schema.md, skills/main.md |

## Discrepancies / Changes
| Original Requirement | What Changed | Why |
|----------------------|-------------|-----|
| sub-formulation-scoring-engine originally described as framework selection/risk-scope screen in PROJECT-detail.md architecture diagram (mismatch). | Each sub-skill now matches its actual responsibility and the workflow is corrected. | The architecture diagram swapped roles; corrected to avoid confusion. |
| sub-price-volatility-tracker was listed in scenarios as the scoring stage. | Scoring is performed by sub-formulation-scoring-engine; price tracker feeds substitution signals to it. | Clarify separation of concerns. |

## Trade-offs
| Option | Pros | Cons | Chosen? |
|--------|------|------|---------|
| Pure-Python simplex fallback (	ools/linprog.py) | Zero dependencies; deterministic; sufficient for small feed mixes. | Slower than scipy/CBC for large formulations. | Yes (default backend). |
| Require pulp/scipy | Faster, more robust for industrial scale. | Adds install burden; not guaranteed present now. | Yes (optional backend via config). |
| Embed framework tables in code vs fetch at runtime. | Offline deterministic behavior. | Data can become stale. | Yes (seed tables with updater for refresh). |
| WebSearch requires API key | Can fetch real-time prices. | No key available in scaffold; graceful fallback. | Yes (pluggable fetcher with fallback). |

## Crucial Notes
- **[Math]**: Pearson Square is implemented as a closed-form two-ingredient solver; LP handles >=3 ingredients with equality/inequality constraints.
- **[Safety]**: Anti-nutrient ceilings (gossypol, urea equivalence, aflatoxin proxy) are enforced as hard upper-bound constraints in the LP.
- **[Validation]**: JSON schema validation uses a small vendored schema validator to avoid requiring jsonschema.
- **[No dummy code]**: Every function has a concrete implementation; placeholders/TODOs removed.

## Summary
- Files changed: 14 files created/modified across Phase 4-5 completion
- Key decisions:
  - Used synthetic deterministic values for test fixtures based on seed library ratios
  - Designed shared-scoring-schema as current-focused with clear extension points for future cluster skills
  - Score calculation uses minimum-of-all-dimensions approach (system only as strong as weakest constraint)
- Open items: None — all phases complete and ready for go-live/open-source

## Phase 4-5 Completion (2026-06-24)
- Created 6 regression fixtures in `tests/fixtures/` matching test scenarios
- Created `skills/shared-scoring-schema.md` documenting cluster-wide scoring dimensions and quality gates
- Updated `skills/main.md` to reference shared scoring schema
- Updated `PROJECT-DEVELOPMENT-PHASE-TRACKING.md` marking Phase 4 and Phase 5 complete

## Ready for Go-Live
All 5 phases complete. The skill is ready for:
- Open-source release
- Production use for feed and bio-fertilizer formulation
- Extension by additional science-industry cluster skills
