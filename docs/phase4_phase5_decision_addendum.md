# Phase 4 and Phase 5 Decision Log Addendum

Date: December 5, 2026

## Decisions

1. Retain the Phase 2 approved experimental matrix,
   parameters, nominal temperature threshold and
   throttling definitions.

2. Use the native HotSpot microchannel model under the
   Phase 3 directional-analysis fallback.

3. Retain the nominal microchannel pressure of 20 kPa
   rather than modifying the model to obtain more
   favorable nominal results.

4. Use a bounded bisection search for T3 to identify the
   highest tested feasible total-power fraction.

5. Retain unsuccessful temperature-gate cases in the
   dataset instead of deleting unfavorable outcomes.

6. Preserve all 18 case IDs even when two policies
   produce identical steady-state operating points.

7. Flag coolant cells reaching or exceeding 100 C as
   physically uncertain, without claiming that boiling
   was simulated.

8. Verify reproduction using three stratified randomly
   selected cases with seed 397.

9. Carry the Gate 2 validation limitation forward into
   all subsequent analyses and recommendations.

10. Defer final configuration selection until completion
    of the decision matrix and sensitivity analyses.

11. Preserve raw simulation data in a compressed archive
    outside the WSL project directory.
