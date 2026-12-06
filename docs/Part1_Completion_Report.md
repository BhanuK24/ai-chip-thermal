# Part 1 Research Completion Report

## Project

Architecture–Cooling Co-Design for Managing Heat
in 3D-Stacked AI Accelerator Chips

Researcher: Bhanu Kankanala
University of Wisconsin–Madison
Course: INTEREGR 397

## Phase completion

| Phase | Description | Status |
|---|---|---|
| 0 | Research commitments and scope | Complete |
| 1 | Software and simulator setup | Complete |
| 2 | Architecture and parameter collection | Complete |
| 3 | Thermal modeling and validation | Directional fallback |
| 4 | Simulation matrix | Complete |
| 5 | Numerical verification | Complete |
| 6 | Performance and cost analysis | Complete |
| 7 | Decision and sensitivity analysis | Complete |
| 8 | Broader impacts | Complete |
| 9 | Final recommendation and research audit | Complete |

## Research outputs

- 18 nominal architecture configurations.
- 248 unique Phase 7 simulation runs.
- 198 physical sensitivity result rows.
- 11 physical thermal scenarios.
- 7,128 decision sensitivity evaluations.
- 128,304 individual case rankings.
- 149 successful Phase 5 verification checks.
- 10 successful independent Phase 7 Excel checks.
- 17 successful Phase 9 final audit checks.
- 54 supplementary chip-energy sensitivity rows.
- Seven stakeholder groups.
- Thermal, performance, cost and robustness figures.
- Source verification, decision and AI use records.

## Principal research findings

The original cold-plate baseline C1-P1-T1
produced a simulated peak temperature of 61.05 C.

The recommended C1-P3-T1 configuration produced
a simulated peak temperature of 50.56 C at
260 W, 100% estimated normalized performance
and a relative cooling cost index of 1.0.

This represents a peak-temperature reduction
of 10.49 C and approximately 29.1% reduction
in temperature rise above the coolant reference.

Cold-plate configurations ranked first or tied
for first in every tested decision sensitivity
evaluation.

C1-P3-T1 and C1-P3-T3 individually ranked first
or tied for first in approximately 75.67% of
the tested decision evaluations.

## Recommendation

Prioritize cold-plate cooling with P3 chiplet
placement for further prototype development.

Evaluate adaptive thermal control during future
hardware and transient validation.

## Important limitations

- Experimental validation remains incomplete.
- The proposed 10% model-error target was not
  fully achieved.
- Results represent directional engineering
  comparisons, not certified physical designs.
- Performance is estimated using a mathematical
  proxy rather than measured workload throughput.
- Cooling costs are relative scenario assumptions.
- Comparable cooling-system energy and water
  measurements are unavailable.
- Adaptive throttling represents steady-state
  operating-point selection, not a validated
  real-time controller.
- The findings must not be generalized to every
  microchannel cooling architecture.

## Researcher approval

The researcher reviewed the supplementary sources,
approved the final recommendation and implementation
roadmap, and accepted the documented limitations.

## Final status

Part 1 complete under the documented directional
validation fallback.

The research outputs are ready to support Part 2
(presentation) and Part 3 (slidedoc).

Completion date: 2026-12-05
