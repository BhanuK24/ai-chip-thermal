"""Phase 8: broader impacts and chip-energy proxy analysis."""

from pathlib import Path
import json
import pandas as pd
import numpy as np
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]

OUT = ROOT / "results/phase8_impacts"
DOCS = ROOT / "docs"
DATA = ROOT / "data"
FIGURES = ROOT / "figures/phase8"

for folder in [OUT, DOCS, DATA, FIGURES]:
    folder.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(
    ROOT / "results/phase4_matrix/results.csv"
)

assert len(df) == 18
assert df["case"].nunique() == 18

# -------------------------------------------------
# 1. Chip-level energy per equal unit of work.
# -------------------------------------------------

rows = []

for _, row in df.iterrows():

    feasible = str(row["gate_pass"]).lower() == "true"
    power_scale = float(row["power_W"]) / 260.0

    for exponent in [1, 2, 3]:

        performance = max(
            0.0, (power_scale - 0.2) / 0.8
        ) ** (1.0 / exponent)

        if exponent == 2:
            assert abs(
                performance * 100 -
                float(row["performance_pct"])
            ) < 0.02

        energy = (
            power_scale / performance
            if performance > 0 and feasible
            else np.nan
        )

        rows.append({
            "case": row["case"],
            "power_W": row["power_W"],
            "peak_C": row["peak_C"],
            "temperature_gate_pass": feasible,
            "performance_exponent": exponent,
            "estimated_performance_pct": (
                100 * performance
            ),
            "relative_chip_energy_per_work": energy,
            "estimated_chip_energy_saving_pct": (
                100 * (1 - energy)
                if np.isfinite(energy)
                else np.nan
            ),
            "interpretation": (
                "conditional chip-level proxy"
                if feasible else
                "excluded: numerical temperature gate failed"
            )
        })

energy_df = pd.DataFrame(rows)

assert len(energy_df) == 54

energy_df.to_csv(
    OUT / "chip_energy_sensitivity.csv",
    index=False
)

selected = energy_df[
    (energy_df["case"] == "C1-P3-T2")
].sort_values("performance_exponent")

nominal = selected[
    selected["performance_exponent"] == 2
].iloc[0]

assert abs(
    nominal["relative_chip_energy_per_work"]
    - 0.9237604307
) < 0.001

print("\n===== CHIP ENERGY SENSITIVITY =====\n")

print(
    selected[[
        "performance_exponent",
        "estimated_performance_pct",
        "relative_chip_energy_per_work",
        "estimated_chip_energy_saving_pct"
    ]].round(4).to_string(index=False)
)

# -------------------------------------------------
# 2. Literature source register.
# -------------------------------------------------

sources = [
    {
        "id": "BI01",
        "organization": "Lawrence Berkeley National Laboratory",
        "year": 2024,
        "title": "2024 United States Data Center Energy Usage Report",
        "url": (
            "https://eta.lbl.gov/publications/"
            "2024-lbnl-data-center-energy-usage-report"
        ),
        "locator": "Executive summary; Section 5, pp. 55-57",
        "supported_claim": (
            "Estimated US 2023 data center electricity "
            "use of 176 TWh (4.4% of US electricity); "
            "direct water use of 66 billion liters."
        ),
        "scope": "Historical US data center estimates"
    },
    {
        "id": "BI02",
        "organization": "International Energy Agency",
        "year": 2025,
        "title": "Energy and AI",
        "url": (
            "https://www.iea.org/reports/"
            "energy-and-ai/executive-summary"
        ),
        "locator": "Executive summary",
        "supported_claim": (
            "Global data centers used approximately "
            "415 TWh in 2024, around 1.5% of "
            "world electricity consumption."
        ),
        "scope": "Global historical energy estimate"
    },
    {
        "id": "BI03",
        "organization": "Microsoft",
        "year": 2025,
        "title": (
            "AI chips are getting hotter. A microfluidics "
            "breakthrough goes straight to the silicon "
            "to cool up to three times better."
        ),
        "url": (
            "https://news.microsoft.com/source/features/"
            "ai/microfluidics-liquid-cooling-ai-chips"
        ),
        "locator": "Laboratory experimental findings",
        "supported_claim": (
            "Company-reported improvement of up to "
            "threefold in heat removal and 65% reduction "
            "in maximum silicon temperature rise."
        ),
        "scope": (
            "Specific industry prototype; "
            "not validation of our model"
        )
    },
    {
        "id": "BI04",
        "organization": "ITU and UNITAR",
        "year": 2024,
        "title": "The Global E-waste Monitor 2024",
        "url": (
            "https://www.itu.int/en/ITU-D/Environment/"
            "Pages/Publications/"
            "The-Global-E-waste-Monitor-2024.aspx"
        ),
        "locator": "Key Findings and Statistics",
        "supported_claim": (
            "62 million metric tonnes of global "
            "electronic waste in 2022; 22.3% "
            "formally collected and recycled."
        ),
        "scope": "Global electronic waste statistics"
    },
    {
        "id": "BI05",
        "organization": "National Society of Professional Engineers",
        "year": 2019,
        "title": "Code of Ethics for Engineers",
        "url": (
            "https://www.nspe.org/sites/default/files/"
            "resources/pdfs/Ethics/CodeofEthics/"
            "NSPECodeofEthicsforEngineers.pdf"
        ),
        "locator": "Fundamental Canons; Rules of Practice",
        "supported_claim": (
            "Engineers must prioritize public welfare "
            "and communicate objectively and truthfully."
        ),
        "scope": "Professional ethical guidance"
    }
]

sources_df = pd.DataFrame(sources)

sources_df["ai_source_review"] = "completed"
sources_df["researcher_source_review"] = "pending"

sources_df.to_csv(
    DATA / "phase8_sources.csv",
    index=False
)

# -------------------------------------------------
# 3. Stakeholder register.
# -------------------------------------------------

stakeholders = [
    [
        "Chip designers",
        "Performance; temperature; layout",
        "P3 improves nominal thermal behavior",
        "Timing and routing not modeled"
    ],
    [
        "Manufacturers",
        "Yield; integration; manufacturing cost",
        "External cold-plate approach may simplify integration",
        "Fabrication yield and cost not measured"
    ],
    [
        "Data center operators",
        "Uptime; throughput; operating cost",
        "C1 supports full rated power in tested scenarios",
        "Facility cooling energy and downtime unmeasured"
    ],
    [
        "AI service users",
        "Performance; reliability; affordability",
        "Thermal headroom may support stable operation",
        "Actual workload throughput not measured"
    ],
    [
        "Local communities",
        "Water; electricity; environmental effects",
        "Resource efficiency motivates thermal research",
        "Local resource consumption not modeled"
    ],
    [
        "Utilities and regulators",
        "Infrastructure; public welfare; transparency",
        "Use verified system-level resource metrics",
        "No utility or regulatory analysis performed"
    ],
    [
        "Maintenance personnel",
        "Safety; accessibility; repairability",
        "Architecture may affect cooling-system maintenance",
        "Serviceability and leakage rates unmeasured"
    ]
]

pd.DataFrame(
    stakeholders,
    columns=[
        "stakeholder",
        "priorities",
        "research_relevance",
        "limitation"
    ]
).to_csv(
    DATA / "phase8_stakeholders.csv",
    index=False
)

# -------------------------------------------------
# 4. Supplementary energy sensitivity figure.
# -------------------------------------------------

fig, ax = plt.subplots(figsize=(8, 4.5))

x = selected["performance_exponent"].astype(str)
y = 100 * selected["relative_chip_energy_per_work"]

bars = ax.bar(
    x, y,
    color=["#868686", "#287DA5", "#287DA5"]
)

ax.axhline(
    100, color="#555555",
    linestyle="--",
    label="Full-power reference"
)

ax.set_xlabel("Assumed performance exponent")
ax.set_ylabel("Relative chip energy per work (%)")
ax.set_title("C1-P3-T2: chip-energy proxy sensitivity")

ax.set_ylim(0, max(125, max(y) + 15))

ax.bar_label(
    bars,
    labels=[f"{v:.2f}%" for v in y],
    padding=4
)

ax.legend()
fig.tight_layout()

for ext in ["png", "pdf"]:
    fig.savefig(
        FIGURES / f"01_chip_energy_sensitivity.{ext}",
        dpi=300,
        bbox_inches="tight"
    )

plt.close(fig)

# -------------------------------------------------
# 5. Research documentation.
# -------------------------------------------------

report = """# Phase 8: Broader Impacts and Stakeholder Analysis

Project: Architecture-Cooling Co-Design for Managing
Heat in 3D-Stacked AI Accelerator Chips

Date: December 5, 2026

## Scope

This phase interprets the existing chip/package-scale
steady-state simulations. It does not extend the thermal
model to facility-level electricity, water, or lifecycle
environmental measurements.

## Environmental context

LBNL estimated that US data centers used 176 TWh of
electricity in 2023, equivalent to 4.4% of national
electricity consumption, and directly consumed 66 billion
liters of water [BI01].

IEA estimated global data center electricity use at
415 TWh in 2024, representing around 1.5% of world
electricity consumption [BI02].

These statistics establish the motivation for thermal
efficiency research, not environmental savings achieved
by the modeled accelerator.

## Research findings and electricity implications

C1-P3-T1 operates at the same modeled 260 W and estimated
100% performance as baseline C1-P1-T1, while reducing
peak temperature from 61.05 C to 50.56 C.

This provides additional thermal headroom but does not
directly reduce modeled chip electricity consumption.

Lower temperatures may create opportunities for
reduced cooling requirements. These opportunities require
measurement of the complete cooling system.

## Supplementary energy-per-work analysis

Normalized chip energy per equal computational workload
is estimated as the power fraction divided by the
estimated throughput fraction.

This calculation assumes that the Phase 6 performance
proxy is proportional to throughput. It excludes pumps,
fans, facility cooling, memory and other unmodeled loads.

For C1-P3-T2, the exponent-2 model predicts a relative
chip energy per work of 0.92376, or an estimated
7.62% reduction relative to the full-power reference.

This is an analytical proxy, not measured workload energy.
The following performance-exponent sensitivity illustrates
that the conclusion depends on the throughput assumption.

"""

for _, row in selected.iterrows():
    report += (
        f"- Exponent {int(row['performance_exponent'])}: "
        f"{row['relative_chip_energy_per_work']:.5f} "
        f"relative energy per work; "
        f"{row['estimated_chip_energy_saving_pct']:.2f}% "
        "estimated saving (negative means an increase).\n"
    )

report += """

## Water and emissions

Coolant circulation is not equivalent to net water
consumption. Closed-loop cooling can recirculate fluid.
Evaporation, maintenance, leakage, heat rejection and
electricity generation determine the wider water footprint.

Carbon emissions cannot be quantified from peak chip
temperature. Energy measurements, electricity carbon
intensity and lifecycle data would be necessary.

Neither cooling architecture is established as having
lower total water consumption or carbon emissions.

## Reliability and electronic waste

ITU and UNITAR estimated 62 million metric tonnes of
global electronic waste in 2022, of which 22.3% was
documented as formally collected and recycled [BI04].

Lower thermal stress may support longer hardware life,
but this study does not simulate failure mechanisms,
thermal cycling or hardware lifespan.

No electronic waste reduction is quantified.

## Economic implications

The cooling cost indices are assumptions:
cold plate 1.0 and microchannel 1.5, with microchannel
sensitivity from 1.2 to 2.5.

External cold plates may be easier to integrate or repair
than embedded fluid passages. This is an engineering
hypothesis, not a measured manufacturing result.

C1-P3 improves thermal behavior without a modeled
increase in cooling cost. Electrical routing, fabrication
yield, interconnect performance and lifecycle costs
remain outside the analysis.

## Microchannel technology

Microsoft reported substantial heat-removal improvements
in its specific microfluidic laboratory tests, including
up to threefold improvement and a 65% reduction in
maximum silicon temperature rise [BI03].

Those experiments use different hardware and cooling
designs and do not validate this project's model.

Our simulations also demonstrate sensitivity to pumping
pressure. C2-P3-T1 peak temperature decreases from
119.08 C at 20 kPa to 83.36 C at 40 kPa.

The directional recommendation therefore applies only
to the representative design and tested assumptions.

## Stakeholder implications

Chip designers, manufacturers, operators, users,
communities, utilities, regulators and maintenance
personnel have different requirements.

The Phase 7 operator and community priority scenarios
are analytical assumptions, not stakeholder survey
results. Environmental resource consumption was not
quantitatively scored because comparable data were absent.

See data/phase8_stakeholders.csv for the stakeholder
register and limitations.

## Engineering ethics

NSPE professional guidance emphasizes public welfare
and truthful engineering communication [BI05].

The 100 C numerical threshold is a screening assumption,
not certification of hardware safety.

The original 10% independent model-error tolerance
was not fully satisfied. Three of six held-out cold-plate
benchmark errors were within tolerance; the maximum
error was 26.45%.

Microchannel experimental validation and mesh convergence
remain incomplete. Coolant absolute pressure and
single-phase validity require further investigation.

Performance estimates, cost indices and qualitative
risk scores must not be presented as measured facts.

AI-assisted work is documented, while local simulations,
reproducibility checks and researcher source review
provide research oversight.

## Conclusion

The C1-P3 design family is preferred within the modeled
design space. This recommendation is not a demonstration
of superior environmental sustainability or lifecycle
cost.

Further prototype testing, system-level energy measurements,
water accounting, reliability evaluation and cost
assessment are required before deployment.

## References

Full source titles, links and claim locators are recorded
in data/phase8_sources.csv.

Researcher source verification remains pending until
the researcher completes the source review.
"""

(DOCS / "phase8_broader_impacts.md").write_text(
    report
)

(DOCS / "phase8_decision_addendum.md").write_text(
    """# Phase 8 Decision Log Addendum

Date: December 5, 2026

| Decision | Rationale |
|---|---|
| Retain chip/package scope | Facility modeling was excluded by the approved proposal |
| Add normalized chip energy per work | Illustrate the difference between power and equal-work energy |
| Test exponents 1, 2 and 3 | Address performance-proxy uncertainty |
| Exclude gate-failing cases from energy comparison | Avoid treating infeasible cases as operating recommendations |
| Treat water and carbon impacts qualitatively | Comparable system measurements unavailable |
| Treat lifecycle implications qualitatively | Reliability and lifecycle data unavailable |
| Use institutional and primary industry literature | Provide traceable broader-impact context |
| Retain conditional recommendation | Experimental validation remains incomplete |

Researcher review of the supplementary energy analysis
and Phase 8 literature is pending.
"""
)

(DOCS / "phase8_ai_use_addendum.md").write_text(
    """# Phase 8 AI Use Log Addendum

Date: December 5, 2026

| AI task | Prompt summary | Output | Verification |
|---|---|---|---|
| Literature research | Find primary and institutional evidence | data/phase8_sources.csv | AI source retrieval; researcher review pending |
| Energy analysis | Estimate normalized chip energy per work | results/phase8_impacts/chip_energy_sensitivity.csv | Numerical assertions and Phase 4 performance regression |
| Stakeholder analysis | Connect research findings to affected groups | data/phase8_stakeholders.csv | Researcher interpretation review pending |
| Visualization | Plot sensitivity to performance exponent | figures/phase8 | Numerical and visual review |
| Documentation | Draft environmental, economic, societal and ethical discussion | docs/phase8_broader_impacts.md | Researcher review pending |

AI assistance does not establish experimental measurements,
actual environmental savings or stakeholder preferences.
"""
)

summary = {
    "phase": 8,
    "date": "2026-12-05",
    "nominal_cases": len(df),
    "energy_sensitivity_rows": len(energy_df),
    "performance_exponents": [1, 2, 3],
    "source_count": len(sources),
    "stakeholder_count": len(stakeholders),
    "reference_case": "C1-P3-T1",
    "alternative_case": "C1-P3-T2",
    "nominal_energy_per_work": float(
        nominal["relative_chip_energy_per_work"]
    ),
    "nominal_energy_saving_pct": float(
        nominal["estimated_chip_energy_saving_pct"]
    ),
    "researcher_source_review": "pending",
    "physical_scope": "chip/package only",
    "environmental_claims": "qualitative",
    "gate2_limitation": "experimental validation incomplete"
}

(OUT / "summary.json").write_text(
    json.dumps(summary, indent=2) + "\n"
)

print("\n===== PHASE 8 SUMMARY =====")
print(json.dumps(summary, indent=2))

print("\nPASS: 18 nominal cases retained")
print("PASS: 54 energy sensitivity rows")
print("PASS: Nominal performance estimates reproduced")
print("PASS: Energy-per-work calculation verified")
print("PASS: Five literature source records")
print("PASS: Seven stakeholder groups")
print("PASS: Supplementary figure generated")
print("PASS: Phase 8 documentation generated")
print("\nResearcher source review remains pending.")
