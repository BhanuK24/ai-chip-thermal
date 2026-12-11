# Architecture–Cooling Co-Design for 3D-Stacked AI Accelerators

**Simulation-based engineering research | December 2026 | Bhanu Kankanala · UW–Madison**

![Python](https://img.shields.io/badge/Python-Scientific%20computing-3776AB)
![HotSpot](https://img.shields.io/badge/HotSpot-Thermal%20simulation-CC5500)
![Status](https://img.shields.io/badge/Research-Completed%20with%20limitations-147D64)

![Research showcase: two-tier AI accelerator, cooling comparison and key findings](portfolio/Research_Showcase.png)

[Read the research summary (PDF)](portfolio/Research_Summary.pdf) · [Read the final slidedoc report (PDF)](portfolio/Final_Slidedoc_Report.pdf) · [Explore the results](results/phase4_matrix/results.csv) · [Frozen research snapshot](https://github.com/BhanuK24/ai-chip-thermal/tree/research-part1-complete)

## Overview

Stacking chiplets vertically can shorten interconnects and increase integration density, but also concentrates heat and makes it harder for inner layers to transfer heat to a coolant. Excess temperature can limit sustained performance and complicate reliable operation. Cooling decisions can also affect electricity and water demand, although those facility-level impacts cannot be inferred from chip temperatures alone.

This project investigates how **cooling architecture, chiplet placement and power control interact** in a representative 3D-stacked AI accelerator. Instead of treating them as independent decisions, I compared their combinations using a consistent simulation framework, then evaluated thermal feasibility, estimated performance, relative cooling cost and implementation risk.

**Research question:** Which combination of cooling, chiplet placement and throttling provides the best balance of steady-state temperature, estimated performance and relative cost for the modeled stacked accelerator?

## Key findings

| Metric | Result |
|---|---:|
| Primary configurations evaluated | 18 |
| Cases meeting the nominal 100 °C temperature screen | 12 of 18 |
| Automated numerical and reproducibility checks passed | 149 of 149 |
| Thermal sensitivity scenarios | 11 (198 case-scenario results) |
| Mathematical decision sensitivity evaluations | 7,128 |

**Recommended starting design:** external cold plate, thermally favorable placement (P3), full nominal power with adaptive thermal control as a potential safeguard (C1-P3-T1/T3).

At 260 W and the nominal coolant reference, P3 reduces the simulated peak temperature from **61.05 °C to 50.56 °C** relative to the aligned cold-plate baseline, a **10.49 °C reduction** without modeled performance loss or an increased relative cooling-cost assumption.

| Configuration | Chip power | Peak temperature | Estimated performance | Relative cooling cost |
|---|---:|---:|---:|---:|
| Cold plate, P1, full power (baseline) | 260 W | 61.05 °C | 100% | 1.0 |
| Cold plate, P3, full power / adaptive | 260 W | 50.56 °C | 100% | 1.0 |
| Cold plate, P3, fixed cap | 208 W | 45.45 °C | 86.60% | 1.0 |
| Microchannels, P3, full power | 260 W | 119.08 °C | 100%* | 1.5 |
| Microchannels, P3, adaptive | 206.38 W | 99.68 °C | 86.15% | 1.5 |

*The full-power microchannel case fails the temperature screen; its performance estimate is not a thermally feasible operating point. Performance is an analytical proxy, and cooling cost is a relative scenario assumption, not measured throughput or quoted pricing.*

## Experimental design

![Conceptual diagram of the two-tier chip architecture and cooling approaches](portfolio/3D_Chip_Architecture.png)

The modeled device is a two-active-tier, 20.8 mm × 20.8 mm representative accelerator with eight chiplets and 260 W nominal total power. The conceptual diagram is explanatory, not a manufacturing drawing.

| Factor | Alternatives |
|---|---|
| Cooling | C1: external cold plate; C2: embedded liquid microchannels |
| Chiplet placement | P1: aligned; P2: staggered; P3: high-power tier nearer coolant |
| Power policy | T1: full power; T2: fixed 80% cap; T3: adaptive steady-state power search |

The full factorial matrix (2 × 3 × 3) isolates how cooling paths, spatial heat concentration and operating power interact. The temperature screen is 100 °C nominally, with a stricter 90 °C sensitivity case. Scope is chip/package level, one representative design, steady-state temperatures and relative rather than absolute cooling costs.

## Simulation and analysis workflow

1. **Parameters and architecture:** compile literature-informed material, geometry and power inputs; distinguish sourced values from design assumptions.
2. **Thermal modeling:** use the University of Virginia [HotSpot simulator](https://github.com/uvahotspot/HotSpot) with detailed 3D grids, an effective cold-plate thermal boundary and native microchannel modeling.
3. **Verification and benchmarking:** check energy balance, power scaling, mesh behavior where applicable, thermal trends and repeatability; compare against experimental literature where possible.
4. **Automated experiment:** generate floorplans, layer files and power traces; execute HotSpot; extract peak active-tier temperatures from the steady-state grids.
5. **Performance and cost:** calculate a normalized performance proxy from power, with a 20% fixed-power fraction and nominal exponent 2; assign relative cooling costs and vary these assumptions.
6. **Decision analysis:** screen thermally infeasible cases, examine Pareto trade-offs and use weighted Pugh comparisons with different stakeholder priorities. Recalculate scores in Excel independently.
7. **Sensitivity and ethics:** vary thermal boundaries, coolant conditions, model coefficients, cost and decision assumptions; assess implications and document limitations.

**Tools:** HotSpot (C), Python, NumPy, pandas, SciPy, Matplotlib, openpyxl, Excel, Ubuntu/WSL, Bash, Git and GitHub.

## Results and interpretation

![Peak active-layer temperatures for all 18 configurations; nominal temperature limit shown](figures/phase7/01_nominal_temperatures.png)

All nine cold-plate cases pass the nominal temperature screen. Only the three adaptive microchannel cases pass, and their margins are less than 0.4 °C. These narrow margins warrant caution rather than a deployment claim.

![Simulated thermal heatmaps across the upper and lower tiers, on a shared temperature scale](portfolio/Thermal_Heatmaps.png)

The simulated heatmaps illustrate why spatial placement and cooling direction matter. In the cold-plate cases, changing placement reduces the hottest active-layer temperature; in the modeled microchannel cases, warming coolant creates spatial temperature gradients.

The sensitivity study also shows that microchannels are **not intrinsically inferior**: raising modeled supply pressure from 20 to 40 kPa substantially reduces peak temperature (P3 at full power: 119.08 to approximately 83 °C). The comparison depends on the selected channel geometry, boundary conditions and pumping assumptions.

Across 7,128 deterministic decision sensitivity evaluations, C1-P3-T1 and C1-P3-T3 each rank first or tie for first in 5,394 evaluations (75.67%). Cold-plate options lead or tie in every tested decision evaluation. Ties are retained; these frequencies are not probabilities or guarantees of real-world superiority.

[Decision matrix](results/phase7_decision/nominal_decision_matrix.csv) · [Robustness results](results/phase7_decision/robustness_summary.csv) · [Thermal sensitivity data](results/phase7_thermal/summary.csv)

## Validation, limitations and broader impacts

- **Numerical verification is not hardware validation.** All 149 verification checks passed, including independent extraction of temperatures and three repeated simulations with identical raw grids.
- The proposed 10% experimental error criterion was not fully achieved: only three of six cold-plate holdout sensor temperature rises met it, and the largest error was 26.45%. Independent microchannel benchmarking and grid-convergence evidence remain incomplete. The final study therefore uses a documented directional-validation fallback.
- Performance is estimated rather than benchmarked on hardware. Cost indices (cold plate 1.0; microchannels nominally 1.5, varied 1.2–2.5) are assumptions, not supplier quotes. A steady-state adaptive search is not a validated real-time controller.
- Single-phase coolant predictions at or above 100 °C are flagged for further pressure/phase verification; passing the chip temperature screen alone is not a physical safety certification.
- Cooler chips do not automatically mean lower environmental impact. Any deployment decision requires measurement of pumping electricity, facility water use, carbon emissions and maintenance impacts, plus consultation with affected communities and planning for repair and recycling.

The recommendation is a **prioritized prototype and validation direction**, not a universal conclusion about cooling technologies. Next steps are representative hardware temperature measurements, microchannel hydraulic and phase validation, actual workload performance and cooling-energy measurements, and supplier cost assessment.

[Validation and completion record](docs/Part1_Completion_Report.md) · [Broader impacts](docs/phase8_broader_impacts.md) · [Final recommendation and roadmap](docs/phase9_final_recommendation.md)

## Repository guide

| Location | Contents |
|---|---|
| [portfolio/](portfolio/) | Final report, research summary and presentation-ready visuals |
| [configs/](configs/) | Research configuration and model assumptions |
| [data/](data/) | Parameters, placements, sources and literature validation targets |
| [models/](models/) | Model workspace |
| [scripts/](scripts/) | Input generation, simulation, verification and analysis automation |
| [runs/](runs/) | Archived upstream HotSpot examples and license |
| [results/](results/) | Committed simulation summaries, analyses and decision tables |
| [figures/](figures/) | Original research figures and plots |
| [docs/](docs/) | Research methods, decision logs, AI-use records and final audit |

### Primary evidence

- [Research configuration](configs/phase2_research_config.json) and [parameter provenance](data/phase2_parameters.csv)
- [18-case results table](results/phase4_matrix/results.csv)
- [Performance and cost workbook](results/phase6_analysis/phase6_analysis.xlsx)
- [Decision and sensitivity workbook](results/phase7_decision/phase7_decision.xlsx)
- [Full research completion report](docs/Part1_Completion_Report.md)
- [Final commitment audit](docs/phase9_commitment_audit.md) and [machine-readable final audit](results/phase9_final/final_audit.json)

## Reproducing the study

The research snapshot is tagged `research-part1-complete`. The original runs used Ubuntu under WSL2, Python and HotSpot at commit `f18831e48cef5d62580585cca0d7fab6c71bc3cc`, compiled with SuperLU. See [software environment](docs/software_environment.txt) for the recorded versions.

Use a **fresh clone** to preserve your existing results. On Ubuntu/WSL:

```bash
sudo apt install build-essential git python3 python3-venv libblas-dev libsuperlu-dev

mkdir -p ~/research/tools
# Install HotSpot only if this destination does not already exist.
git clone https://github.com/uvahotspot/HotSpot.git ~/research/tools/HotSpot
cd ~/research/tools/HotSpot
git checkout f18831e48cef5d62580585cca0d7fab6c71bc3cc
make SUPERLU=1

cd ~/research
git clone https://github.com/BhanuK24/ai-chip-thermal.git ai-chip-thermal-repro
cd ai-chip-thermal-repro
git checkout research-part1-complete
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python3 scripts/check_phase2_review.py
python3 scripts/run_phase4_matrix.py --dry-run --out results/phase4_smoke
```

The dry run generates inputs without executing the primary simulations. HotSpot's bundled examples can also be run from their upstream directories (examples 1, 4 and 5). The archived copies in this repository retain upstream relative executable paths and should be treated as evidence, not directly executed. The [upstream license](runs/HotSpot_LICENSE) accompanies them.

For full nominal and sensitivity regeneration, preserve the committed reference outputs in the fresh clone first, because several scripts require a new output directory:

```bash
mkdir ../ai-chip-thermal-frozen-outputs
mv results/{phase4_matrix,phase5_verification,phase6_analysis,phase7_thermal,phase7_decision} ../ai-chip-thermal-frozen-outputs/
python3 scripts/run_phase4_matrix.py
python3 scripts/verify_phase5.py
python3 scripts/analyze_phase6.py
python3 -u scripts/run_phase7_thermal_sensitivity.py
python3 -u scripts/analyze_phase7.py
```

These steps may take time and generate substantial raw grids. Recalculate independent Excel checks in Excel if regenerating the workbooks. The curated CSVs, figures and audit records are available without running any simulator. Complete raw outputs were preserved in a separate research backup; not all are tracked here. See the completion report and individual scripts for the full analysis record.

## Sources, authorship and citation

This is an academic engineering research project, not a peer-reviewed publication or commercial product. Literature references, parameter provenance and researcher source-review records are available in [data/phase2_sources.csv](data/phase2_sources.csv) and the [final report](portfolio/Final_Slidedoc_Report.pdf). HotSpot and the archived examples are credited to their upstream authors under the [upstream license](runs/HotSpot_LICENSE).

AI assistance was used for scripting, analysis and documentation, with researcher review, execution, source checks and independently recalculated results documented in [docs/](docs/). The project retains the limitations rather than presenting the simulation results as independently measured hardware performance.

To reference this work, cite the project title, author, December 2026, and the frozen research tag `research-part1-complete`.
