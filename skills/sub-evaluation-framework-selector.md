---
name: sub-evaluation-framework-selector
description: Select the right requirement table (species, growth stage, crop) and constraint set for the formulation problem.
---

## Role
Sub-skill of `feed-biofertilizer-formulation-optimizer`. Select the right requirement table (species, growth stage, crop) and constraint set for the formulation problem.

## Inputs
- The user-provided context plus the outputs of the preceding harness stage.

## Procedure
1. Validate that required inputs are present; request anything missing.
2. Apply the governing frameworks of the parent skill to this stage's task.
3. Produce structured, evidence-linked output for the next stage.
4. Self-check against the quality gate before returning control to the harness.

## Outputs
- A structured result object (findings / scores / recommendations) consumed by the next stage.

## Tools
WebSearch, WebFetch, Read, Write, Bash

## Quality Gate
- Output is schema-valid, framework-grounded, and every material claim is traceable to a source or a prior step.
