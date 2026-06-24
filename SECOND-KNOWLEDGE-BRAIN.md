# SECOND-KNOWLEDGE-BRAIN.md — Feed / Bio-fertilizer Formulation Optimizer

> Self-improving domain knowledge base for the `feed-biofertilizer-formulation-optimizer` skill. Grown continuously by `tools/knowledge_updater.py`.

## Core Concepts & Frameworks
- **NRC (National Research Council) nutrient requirement tables for livestock/poultry/aquaculture**
- **Pearson Square & linear-programming least-cost formulation**
- **INRAE/CVB feed evaluation systems (energy/protein partitioning)**
- **FAO bio-fertilizer C:N ratio and microbial inoculant guidelines**
- **AAFCO ingredient definitions and labeling standards**
- **Mass-balance and digestible-nutrient accounting**

## Key Research Papers
| Title | Authors | Year | Venue | DOI/Link | Relevance |
|-------|---------|------|-------|----------|-----------|
| _(seed — populate via knowledge_updater.py)_ | — | — | — | — | Foundational references for Science, Engineering & Industry. |

## State-of-the-Art Methods & Tools
- Apply the frameworks above as the scoring backbone.
- Prefer the highest available evidence tier (Systematic Review > Meta-Analysis > RCT/benchmark > Cohort/field study > Expert opinion > Blog).
- Triangulate multiple sources before asserting a numeric score.

## Authoritative Data Sources
- NRC nutrient requirement publications (nationalacademies.org)
- FAO feed and fertilizer databases (fao.org)
- Feedipedia (INRAE/CIRAD/AFZ/FAO) ingredient composition tables
- USDA market price reports (ams.usda.gov)
- ArXiv / Google Scholar for precision-nutrition and bio-fertilizer microbiology research

## Analytical Frameworks (Scoring Backbone)
The skill scores every deliverable against the named frameworks above; each scoring dimension cites the framework it derives from.

## Self-Update Protocol
- **Tool:** `tools/knowledge_updater.py`
- **ArXiv categories:** q-bio.QM
- **Search queries:**
  - `least cost feed formulation linear programming`
  - `bio-fertilizer microbial inoculant carbon nitrogen ratio`
  - `precision livestock nutrition`
  - `raw material feed price index`
- **Domains:** fao.org, feedipedia.org, ams.usda.gov, nationalacademies.org
- **Frequency:** weekly cron.
- **Append format:** date-stamped row in *Key Research Papers* + a *Knowledge Update Log* line; deduplicate by URL/DOI hash.

## Knowledge Update Log
- 2026-06-18 — Brain initialized with core frameworks and seed sources for `feed-biofertilizer-formulation-optimizer`.
