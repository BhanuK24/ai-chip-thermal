# Master Research Summary

## Research theme

Architecture and cooling should be evaluated jointly
when designing representative 3D-stacked AI accelerators.

## Study design

- Two-tier representative accelerator.
- Eight powered blocks.
- 260 W nominal power.
- Coolant reference: 25 C.
- Nominal temperature limit: 100 C.
- Two cooling methods, three placements, three policies.
- 18 nominal configurations.
- Steady-state chip/package scope only.

## Principal findings

1. Twelve of 18 nominal configurations meet the
   numerical temperature gate.
2. All nine nominal C1 configurations satisfy the gate.
3. C2 requires adaptive power reduction under nominal
   conditions to satisfy the temperature gate.
4. C1-P3-T1 reaches 50.56 C
   at full modeled power.
5. C1-P3 reduces peak temperature by 10.49 C
   relative to baseline C1-P1-T1.
6. Eleven physical sensitivity scenarios produce
   198 configuration-scenario results.
7. Phase 7 used 248 unique thermal simulations and
   7,128 mathematical decision evaluations.
8. All first-ranked cases use cold-plate cooling across
   the tested decision assumptions.
9. No individual configuration wins every evaluation.
10. Energy-per-work conclusions depend on the
    analytical performance assumptions.

## Evidence hierarchy

1. HotSpot thermal outputs: simulated temperatures.
2. Reproducibility checks: numerical consistency.
3. Performance and cost: analytical assumptions.
4. Decision ranks: conditional mathematical comparisons.
5. Literature: external context and prior findings.
6. Environmental benefits: unquantified system-level
   possibilities, not measured savings.

## Main limitation

Independent experimental model validation did not fully
satisfy the proposed 10% tolerance. C2 experimental
validation and mesh convergence remain incomplete.

## Recommendation

Prioritize C1-P3 for further prototype evaluation.
Retain T2 as an alternative and investigate T3 for
real-world thermal management.

## Evidence file map

- Phase 2 inputs: configs/phase2_research_config.json
  and data/phase2*.csv.
- Nominal results: results/phase4_matrix/results.csv.
- Physical sensitivity: results/phase7_thermal/summary.csv.
- Pareto frontier: results/phase7_decision/nominal_pareto.csv.
- Decision matrix: results/phase7_decision/nominal_decision_matrix.csv.
- Robustness: results/phase7_decision/robustness_summary.csv.
- Excel cross-check: results/phase7_decision/phase7_decision.xlsx.
- Figures: figures/phase7 and figures/phase8.
- Broader impacts: docs/phase8_broader_impacts.md.
- Recommendation: docs/phase9_final_recommendation.md.
- Proposal audit: docs/phase9_commitment_audit.md.
