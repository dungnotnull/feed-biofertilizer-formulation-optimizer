# tests/test-scenarios.md — Feed / Bio-fertilizer Formulation Optimizer

Scenario-based tests for the `feed-biofertilizer-formulation-optimizer` harness. Each scenario asserts the harness flow,
framework-grounded scoring, gate enforcement, and deliverable shape.

### Scenario 1
- **Given:** Broiler farmer wants a starter ration meeting NRC energy/protein at minimum cost from local maize, soybean meal, and fishmeal.
- **Expected harness behavior:** intake confirms inputs → framework selected → `sub-price-volatility-tracker` scores against the named frameworks → evidence + challenge gate passed → scored report + prioritized roadmap emitted with citations.
- **Pass criteria:** all quality gates pass; every score cites its framework; roadmap items are effort/impact-ranked.
### Scenario 2
- **Given:** User asks for a bio-fertilizer blend with a target C:N ratio from compost, manure, and rock phosphate.
- **Expected harness behavior:** intake confirms inputs → framework selected → `sub-price-volatility-tracker` scores against the named frameworks → evidence + challenge gate passed → scored report + prioritized roadmap emitted with citations.
- **Pass criteria:** all quality gates pass; every score cites its framework; roadmap items are effort/impact-ranked.
### Scenario 3
- **Given:** Soybean-meal price spikes; skill proposes a least-cost substitution holding lysine/methionine constraints.
- **Expected harness behavior:** intake confirms inputs → framework selected → `sub-price-volatility-tracker` scores against the named frameworks → evidence + challenge gate passed → scored report + prioritized roadmap emitted with citations.
- **Pass criteria:** all quality gates pass; every score cites its framework; roadmap items are effort/impact-ranked.
### Scenario 4
- **Given:** Tilapia grower needs an aquaculture feed within a phosphorus-discharge ceiling for environmental compliance.
- **Expected harness behavior:** intake confirms inputs → framework selected → `sub-price-volatility-tracker` scores against the named frameworks → evidence + challenge gate passed → scored report + prioritized roadmap emitted with citations.
- **Pass criteria:** all quality gates pass; every score cites its framework; roadmap items are effort/impact-ranked.
### Scenario 5
- **Given:** User submits an existing ration; skill scores it against NRC and shows the cost saving from reformulation.
- **Expected harness behavior:** intake confirms inputs → framework selected → `sub-price-volatility-tracker` scores against the named frameworks → evidence + challenge gate passed → scored report + prioritized roadmap emitted with citations.
- **Pass criteria:** all quality gates pass; every score cites its framework; roadmap items are effort/impact-ranked.
### Scenario 6
- **Given:** Dairy cow ration must avoid an anti-nutrient ceiling (e.g., gossypol from cottonseed); skill enforces the limit.
- **Expected harness behavior:** intake confirms inputs → framework selected → `sub-price-volatility-tracker` scores against the named frameworks → evidence + challenge gate passed → scored report + prioritized roadmap emitted with citations.
- **Pass criteria:** all quality gates pass; every score cites its framework; roadmap items are effort/impact-ranked.

## Cross-cutting checks
- **Graceful degradation:** with WebSearch/WebFetch disabled, the harness still produces a deliverable and explicitly states the knowledge-currency limitation.
- **Refusal/scope:** out-of-scope or unsafe requests are refused or redirected.
- **Determinism of structure:** every run yields the six (or seven) Output-Format sections.
