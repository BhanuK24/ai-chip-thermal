"""Phase 9: final research synthesis and closeout audit."""

from pathlib import Path
from datetime import date
import json
import math
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DATA = ROOT / "data"
OUT = ROOT / "results/phase9_final"

OUT.mkdir(parents=True, exist_ok=True)

today = date.today().isoformat()

def read_csv(path):
    return pd.read_csv(ROOT / path)

def read_json(path):
    return json.loads((ROOT / path).read_text())

def write_json(path, value):
    path.write_text(
        json.dumps(value, indent=2) + "\n"
    )

def check(condition, description):
    if not condition:
        raise AssertionError(description)

    print("PASS:", description)
    checks.append(description)

checks = []

# -------------------------------------------------
# 1. Audit numerical research results.
# -------------------------------------------------

nominal = read_csv(
    "results/phase4_matrix/results.csv"
)

physical = read_csv(
    "results/phase7_thermal/summary.csv"
)

tests = read_csv(
    "results/phase7_decision/sensitivity_tests.csv"
)

rankings = read_csv(
    "results/phase7_decision/all_case_rankings.csv"
)

pareto = read_csv(
    "results/phase7_decision/nominal_pareto.csv"
)

energy = read_csv(
    "results/phase8_impacts/chip_energy_sensitivity.csv"
)

phase7_verification = read_json(
    "results/phase7_decision/verification.json"
)

phase8 = read_json(
    "results/phase8_impacts/summary.json"
)

expected_cases = {
    f"C{c}-P{p}-T{t}"
    for c in range(1, 3)
    for p in range(1, 4)
    for t in range(1, 4)
}

check(
    len(nominal) == 18 and
    set(nominal["case"]) == expected_cases,
    "Complete original 18-case matrix"
)

check(
    len(physical) == 198 and
    physical["scenario"].nunique() == 11,
    "Complete physical sensitivity matrix"
)

check(len(tests) == 7128,
      "7128 decision evaluations")

check(len(rankings) == 128304,
      "128304 individual case rankings")

check(
    phase7_verification["excel_checks_passed"] == 10,
    "Phase 7 Excel verification preserved"
)

check(
    phase8["researcher_source_review"] == "completed",
    "Phase 8 source review recorded"
)

check(
    len(energy) == 54,
    "Complete energy-proxy sensitivity table"
)

nominal["gate_pass"] = (
    nominal["gate_pass"].astype(str).str.lower()
    == "true"
)

physical["gate_pass"] = (
    physical["gate_pass"].astype(str).str.lower()
    == "true"
)

check(
    int(nominal["gate_pass"].sum()) == 12,
    "12 nominal cases pass the temperature gate"
)

check(
    physical.loc[
        physical["cooling"] == "C1",
        "gate_pass"
    ].all(),
    "All cold-plate sensitivity cases pass"
)

check(
    set(pareto["case"]) == {
        "C1-P3-T1",
        "C1-P3-T2",
        "C1-P3-T3"
    },
    "Nominal Pareto frontier reproduced"
)

# Verify first-ranked cases directly.
rank_numeric = pd.to_numeric(
    rankings["rank"], errors="coerce"
)

winners = rankings[rank_numeric == 1]

check(
    len(winners) > 0 and
    winners["case"].str.startswith("C1-").all(),
    "All first-ranked cases use cold-plate cooling"
)

winner_counts = winners["case"].value_counts()

check(
    int(winner_counts.get("C1-P3-T1", 0)) == 5394,
    "C1-P3-T1 first-place frequency verified"
)

check(
    int(winner_counts.get("C1-P3-T3", 0)) == 5394,
    "C1-P3-T3 first-place frequency verified"
)

# -------------------------------------------------
# 2. Derive final recommendation metrics.
# -------------------------------------------------

cases = nominal.set_index("case")

baseline = cases.loc["C1-P1-T1"]
recommended = cases.loc["C1-P3-T1"]
alternative = cases.loc["C1-P3-T2"]

improvement = (
    float(baseline["peak_C"])
    - float(recommended["peak_C"])
)

rise_reduction_pct = 100 * (
    improvement /
    (float(baseline["peak_C"]) - 25)
)

check(
    math.isclose(improvement, 10.49, abs_tol=0.02),
    "Recommended temperature improvement reproduced"
)

check(
    float(baseline["power_W"]) ==
    float(recommended["power_W"]) == 260,
    "Recommended design retains modeled full power"
)

check(
    float(recommended["performance_pct"]) == 100,
    "Recommended design retains estimated performance"
)

check(
    float(recommended["relative_cost"]) == 1,
    "Recommended design retains relative cost index"
)

selected_cases = [
    "C1-P1-T1",
    "C1-P2-T1",
    "C1-P3-T1",
    "C1-P3-T2",
    "C1-P3-T3",
    "C2-P3-T3"
]

comparison = nominal[
    nominal["case"].isin(selected_cases)
].copy()

comparison.to_csv(
    OUT / "key_configuration_comparison.csv",
    index=False
)

# -------------------------------------------------
# 3. Supplementary Phase 8 literature.
# -------------------------------------------------

supplementary_sources = pd.DataFrame([
    {
        "id": "BI06",
        "organization": "International Energy Agency",
        "year": 2026,
        "title": "Key Questions on Energy and AI",
        "url": (
            "https://www.iea.org/reports/"
            "key-questions-on-energy-and-ai/"
            "executive-summary"
        ),
        "locator": "Executive summary and report p. 28",
        "supported_claim": (
            "Efficiency improvements may encourage "
            "greater adoption and more demanding AI uses."
        ),
        "researcher_source_review": "pending"
    },
    {
        "id": "BI07",
        "organization": (
            "Public Service Commission of Wisconsin"
        ),
        "year": 2026,
        "title": (
            "PSC Overhauls We Energies' Data Center Tariff"
        ),
        "url": (
            "https://psc.wi.gov/Documents/PressReleases/"
            "04.24.2026PressRelease.PDF"
        ),
        "locator": "April 24, 2026 press release, pp. 1-2",
        "supported_claim": (
            "Wisconsin regulators addressed potential "
            "data-center electricity cost shifting "
            "and transparency."
        ),
        "researcher_source_review": "pending"
    }
])

supplementary_sources.to_csv(
    DATA / "phase9_supplementary_sources.csv",
    index=False
)

(DOCS / "phase8_impacts_supplement.md").write_text(
    f"""# Broader Impacts Supplement

Date: {today}

## Rebound effect

Efficiency gains do not guarantee lower aggregate
electricity demand. Falling computational costs may
encourage wider AI adoption and more demanding workloads
[BI06].

Improved thermal management could therefore support
increased computational capacity without reducing total
facility electricity use.

## Wisconsin electricity infrastructure

The Wisconsin Public Service Commission addressed
potential infrastructure cost shifting and transparency
in its April 24, 2026 decision concerning large-customer
electricity tariffs [BI07].

This illustrates the importance of ratepayer protection
and transparent reporting of data center resource use.

The present chip-level study does not quantify impacts
on electricity rates or Wisconsin grid infrastructure.

## Additional stakeholders

Local communities may have different priorities regarding
economic development, water resources, public infrastructure
and environmental protection. These priorities require
direct engagement rather than assumptions about a uniform
community preference.

## Presentation integration

- Background: energy demand and the rebound effect.
- Decision analysis: operator and community perspectives.
- Recommendation: system-level measurement and stakeholder
  engagement before deployment.

Source details are recorded in
data/phase9_supplementary_sources.csv.

Researcher review of BI06 and BI07: pending.
"""
)

# -------------------------------------------------
# 4. Final research recommendation.
# -------------------------------------------------

recommendation = f"""# Final Engineering Recommendation

Project: Architecture-Cooling Co-Design for Managing
Heat in 3D-Stacked AI Accelerator Chips

Researcher: Bhanu Kankanala

Course: INTEREGR 397, University of Wisconsin-Madison

Date: {today}

## Recommendation

Chip architects, packaging engineers and data center
operators should prioritize cold-plate cooling with
P3 chiplet placement for further prototype development,
using the demonstrated full-power operating point
and investigating adaptive thermal control for deployment.

## Quantitative evidence

Compared with C1-P1-T1, C1-P3-T1 reduces simulated peak
temperature from {baseline["peak_C"]:.2f} C to
{recommended["peak_C"]:.2f} C at the same 260 W power,
100% estimated performance and 1.0 relative cooling cost.

The improvement is {improvement:.2f} C, corresponding
to a {rise_reduction_pct:.2f}% reduction in temperature
rise above the nominal 25 C coolant reference.

All cold-plate configurations satisfy the numerical
temperature gate across the 11 tested physical scenarios.

A cold-plate configuration ranks first or ties for first
in all 7,128 decision evaluations.

C1-P3-T1 and C1-P3-T3 individually rank first or tie
in 75.67% of evaluations.

The nominal Pareto frontier consists of C1-P3-T1,
C1-P3-T2 and C1-P3-T3, representing two distinct
operating points.

## Operating policy

T1 is the full-power reference.

T3 produces the same operating point as T1 in the
tested C1-P3 scenarios. Its benefits as a real-time
controller remain untested.

T2 is an alternative when lower temperature or
instantaneous power is prioritized. C1-P3-T2 reaches
{alternative["peak_C"]:.2f} C at 208 W and approximately
86.60% estimated performance.

Its nominal chip-energy-per-work proxy improves by 7.62%,
but that conclusion reverses under the exponent-1
performance assumption.

## Implementation roadmap

1. Architects: verify P3 placement against electrical
   timing, interconnect, routing and power-delivery needs.

2. Packaging engineers: build a representative prototype
   with monitored power and coolant conditions.

3. Validation engineers: compare independent measurements
   with predicted temperature rise against the original
   10% error target.

4. Firmware engineers: implement and test temperature-aware
   power control, including transient response and
   emergency thermal protection.

5. Operators: conduct controlled system-level trials of
   actual throughput, chip and cooling energy, water use,
   maintenance and cost.

6. Engineering management: repeat decision analysis with
   measured inputs before making a deployment decision.

## Triggers to reconsider the recommendation

- Independent validation changes the relative thermal
  ranking of the cooling architectures.
- Improved microchannel geometry or pressure achieves
  superior validated thermal performance.
- Comparable pumping and cooling energy measurements
  favor microchannel cooling.
- P3 electrical or manufacturing penalties outweigh
  its thermal advantages.
- Measured costs or reliability differ substantially from
  the scenario assumptions.
- Actual workloads invalidate the performance proxy.
- Transient conditions invalidate steady-state findings.

## Limits

This is a directional engineering comparison.

The original experimental validation target was not
fully achieved. The recommendation must not be interpreted
as a universal cooling-technology ranking, a certified
hardware design, or a demonstration of facility-level
energy, water or carbon savings.

Improved efficiency may also encourage greater computing
demand. Community and environmental outcomes require
independent system-level assessment.
"""

(DOCS / "phase9_final_recommendation.md").write_text(
    recommendation
)

# -------------------------------------------------
# 5. Proposal commitment audit.
# -------------------------------------------------

audit = """# Final Research Commitment Audit

## Research design

| Commitment | Outcome | Status |
|---|---|---|
| Representative accelerator | Two-tier eight-block design | Complete |
| Two cooling methods | Cold plate and native HotSpot microchannels | Complete |
| Three placements | P1, P2, P3 | Complete |
| Three throttling policies | T1, 80% fixed cap T2, adaptive steady-state T3 | Complete |
| Original 18-case matrix | All configurations simulated | Complete |
| Temperature gate | 100 C nominal; 90 C sensitivity | Complete |
| Numerical verification | 149 checks and three reproduced cases | Complete |
| Experimental model error within 10% | Three of six held-out C1 results within tolerance; C2 not independently validated | Partial |
| Performance estimates | Analytical proxy with exponent sensitivity | Complete |
| Relative cooling cost | Assumed indices with sensitivity | Complete |
| Cooling energy | No comparable system measurements | Qualitative only |
| Decision matrix | Operator and community priorities | Complete |
| Decision sensitivity | 7128 evaluations | Complete |
| Figures | Six Phase 7 figures plus Phase 8 energy figure | Complete |
| Broader impacts | Phase 8 and supplementary analysis | Supplementary review pending |
| Final recommendation | Conditional C1-P3 preference | Draft complete |

## Deviations from original plan

- Generic representative accelerator rather than a
  proprietary AMD accelerator replica.
- Native microchannel support in HotSpot rather than
  transferring liquid-cooling simulations to 3D-ICE.
- Selected one nominal fixed 80% cap to preserve the
  original 18-case matrix.
- Used normalized performance with a 20% fixed power
  fraction and sensitivity exponents from 1 to 3.
- Used relative cooling cost scenarios, not bid prices.
- Used directional model fallback after incomplete
  independent experimental validation.
- Excluded cooling system energy from numerical
  decision scores due to insufficient comparable data.

## Gate outcomes

Gate 1: Proceed with representative design.

Gate 2: Original experimental validation tolerance
not fully met. Directional-model fallback retained.

Gate 3: Complete results available. Conditional
recommendation rather than universal single-case winner.

The planned gate dates were November 24, November 29
and December 2. The analysis was subsequently completed
in early December.

This audit distinguishes completed analytical deliverables
from unmet physical model validation requirements.
"""

(DOCS / "phase9_commitment_audit.md").write_text(audit)

# -------------------------------------------------
# 6. Master research evidence summary.
# -------------------------------------------------

master = f"""# Master Research Summary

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
4. C1-P3-T1 reaches {recommended["peak_C"]:.2f} C
   at full modeled power.
5. C1-P3 reduces peak temperature by {improvement:.2f} C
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
"""

(DOCS / "phase9_master_research_summary.md").write_text(
    master
)

# -------------------------------------------------
# 7. Research and AI use log addenda.
# -------------------------------------------------

(DOCS / "phase9_decision_addendum.md").write_text(
    f"""# Phase 9 Decision Log Addendum

Date: {today}

| Decision | Rationale |
|---|---|
| Recommend C1-P3 family | Supported by nominal and sensitivity results |
| Use T1 as demonstrated reference | T1 and T3 are identical under tested C1-P3 conditions |
| Investigate T3 for implementation | Dynamic controller not yet demonstrated |
| Retain T2 alternative | Lower temperature with estimated throughput trade-off |
| Retain C2 research pathway | Pressure sensitivity and external work show potential |
| Preserve Gate 2 limitation | Independent experimental target not satisfied |
| Add rebound and Wisconsin context | Complete broader-impact requirements |
| Require prototype trial | Current results are simulation-based and directional |
| Avoid universal environmental claims | Facility energy and water are not measured |

Researcher final recommendation review remains pending.
"""
)

(DOCS / "phase9_ai_use_addendum.md").write_text(
    f"""# Phase 9 AI Use Log Addendum

Date: {today}

| AI task | Prompt summary | Output | Verification |
|---|---|---|---|
| Evidence synthesis | Consolidate earlier research findings | Master research summary | Numerical audit against repository results |
| Recommendation drafting | Develop implementable conditional recommendation | Final recommendation | Researcher review pending |
| Commitment audit | Compare actual work with original guide | Commitment audit | Researcher review pending |
| Supplementary literature | Find rebound and Wisconsin stakeholder sources | BI06 and BI07 | Researcher source review pending |
| Closeout automation | Generate final evidence package | Phase 9 script and audit JSON | Local execution |

AI assisted the literature search, modeling scripts,
analysis, figure generation and research drafting.

The researcher executed the local simulations,
reviewed source material, approved modeling assumptions
and completed independent spreadsheet checks.

AI did not perform physical experiments or measure
hardware performance, costs or environmental impacts.

The researcher remains responsible for final claims,
interpretation, citations and submitted deliverables.
"""
)

# -------------------------------------------------
# 8. Final structured audit record.
# -------------------------------------------------

summary = {
    "date": today,
    "phase": 9,
    "nominal_cases": 18,
    "temperature_gate_passed": 12,
    "physical_scenarios": 11,
    "physical_result_rows": 198,
    "decision_evaluations": 7128,
    "individual_rankings": 128304,
    "recommended_family": "C1-P3",
    "full_power_cases": [
        "C1-P3-T1",
        "C1-P3-T3"
    ],
    "alternative_case": "C1-P3-T2",
    "baseline_peak_C": float(baseline["peak_C"]),
    "recommended_peak_C": float(recommended["peak_C"]),
    "temperature_improvement_C": round(improvement, 4),
    "temperature_rise_reduction_pct": round(
        rise_reduction_pct, 4
    ),
    "estimated_performance_pct": 100,
    "relative_cooling_cost": 1,
    "gate2_validation": "incomplete; directional fallback",
    "gate3": "complete results; conditional recommendation",
    "checks_passed": len(checks),
    "checks": checks,
    "supplementary_source_review": "pending",
    "researcher_recommendation_review": "pending"
}

write_json(OUT / "final_audit.json", summary)

print("\n===== FINAL RESEARCH AUDIT =====\n")
print(json.dumps(summary, indent=2))

print("\nPHASE 9 DOCUMENTATION GENERATED")
print("Numerical checks passed:", len(checks))
print("Researcher final review remains pending.")
