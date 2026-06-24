# Feed & Bio-Fertilizer Formulation Optimizer

Least-cost, nutrient-balanced feed and bio-fertilizer formulation with live raw-material price tracking.

## Overview

This optimizer builds professional-grade formulations against published requirement tables.

## Features

- Least-cost linear programming optimization
- Multi-dimensional scoring (energy, protein, minerals, safety, cost)
- Anti-nutrient safety enforcement
- Price volatility tracking and substitution recommendations
- Bio-fertilizer C:N ratio optimization

## Installation

```bash
git clone https://github.com/dungnotull/feed-biofertilizer-formulation-optimizer.git
cd feed-biofertilizer-formulation-optimizer
pip install -e ".[dev]"
python -m pytest tests/ -v
```

## Quick Start

```python
from tools.formulation_optimizer import run_harness
deliverable = run_harness({"problem_type": "feed", "species_or_crop": "broiler"})
print(deliverable["executive_summary"])
```

## Documentation

- PROJECT-detail.md - Full technical specification
- CLAUDE.md - Project overview  
- skills/shared-scoring-schema.md - Cluster scoring standards

## Testing

All 34 tests pass successfully.

## License

MIT License

## Project Status

All 5 Phases Complete - Production-Ready, Open-Source Complete

GitHub: https://github.com/dungnotull/feed-biofertilizer-formulation-optimizer

Built with love for small producers and agricultural researchers worldwide
