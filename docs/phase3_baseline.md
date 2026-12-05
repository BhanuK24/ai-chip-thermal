# Phase 3 cold-plate baseline

**Status.** Numerical baseline for C1-P1-T1. Phase 2 supplies the approved 20.8 mm square footprint, eight chiplets, 260 W total power and 25 °C shared coolant and ambient reference. P1 is a representative placement adapted from published inputs. Gate 2 is open pending independent experimental comparison.

## Reproduce in Ubuntu WSL

From the repository root with the Phase 1 HotSpot build:

```bash
python3 scripts/check_phase2_review.py
python3 scripts/run_phase3_baseline.py --suite
```

The script uses `~/research/tools/HotSpot/hotspot` by default. Use the Phase 1 build with SuperLU for the detailed-material suite. Use `--hotspot` for a different build path. The suite writes `results/phase3_baseline/`, with `summary.json` and one folder per run containing generated inputs, the invocation, HotSpot's resolved configuration and solver log, and the raw steady-state temperatures. Use a fresh `--out` path to repeat the experiment. Omit `--suite` for one quick 64×64 baseline run in a fresh directory.

If 256×256 exceeds available memory or runtime, retain the original run logs and run the smaller study in a separate directory. Report its smaller maximum grid when interpreting the result.

```bash
python3 scripts/run_phase3_baseline.py --suite --grids 32 64 128 --out results/phase3_baseline_128max
```

## How the model represents the stack

| Bottom to top | Nominal thickness | Heat input |
| --- | ---: | --- |
| Solid silicon interposer | 200 µm | 0 W |
| Lower active tier | 150 µm | 130 W |
| Inter-tier bond | 20 µm | 0 W |
| Upper active tier | 150 µm | 130 W |
| Top thermal interface material (TIM) | 20 µm | 0 W |
| HotSpot's built-in copper spreader | 1 mm | 0 W |
| Thin copper layer coupling the spreader to the cold-plate boundary | 10 µm | 0 W |

The script fills the gaps in each active tier with the approved effective dielectric at zero watts and checks that the blocks tile the same footprint. HotSpot takes floorplan dimensions in meters, volumetric heat capacity in J/(m³·K), resistivity in m·K/W, and trace power in watts. The layer configuration supplies the top TIM. HotSpot appends the spreader and sink. At pinned commit `f18831e48cef5d62580585cca0d7fab6c71bc3cc`, `-detailed_3D on` must be passed on the command line to activate the filler material. The script checks the reported setting before accepting results.

**New implementation choices.** HotSpot's top sink-to-ambient resistance represents the approved 0.05 K/W lumped plate-to-coolant boundary. The sink layer is a modeling device for that boundary. Its nominal vertical resistance across the footprint is about 0.000058 K/W. The spreader and sink sides are 20.81 and 20.82 mm, respectively, giving the built-in periphery regions positive area while keeping the heat-removal area close to the approved footprint. There is no secondary heat path. The model assumes a fixed coolant reference and cannot resolve local coolant warming along the plate.

**Peak definition.** Use the maximum grid-cell temperature on the two powered layers, convert from K to °C, and report the corresponding tier and cell center. Compare resolutions on peak rise above coolant. Select the coarsest mesh whose rise differs by less than 1% from the finest tested mesh. The factor-of-two scale check uses a 1D estimate of the stack rise from the package-level boundary, the top TIM, the upper silicon, the inter-tier bond, and the spreader. This estimate assumes one-dimensional heat flow over the full footprint and serves as a sanity check.

## Baseline run record — 2026-12-05

Run in Linux with the pinned HotSpot source, SuperLU 7.0.0 and BLAS. Each power trace was independently checked for 130 W on each active tier and zero power in the dielectric filler.

| Grid | Peak active-tier temperature | Rise above 25 °C | Rise error vs. 256×256 |
| --- | ---: | ---: | ---: |
| 64×64 | 61.05 °C | 36.05 K | 0.306% |
| 128×128 | 60.95 °C | 35.95 K | 0.028% |
| 256×256 | 60.94 °C | 35.94 K | Reference |

Keep 64×64 for the nominal C1-P1-T1 comparison. Its peak is on the lower tier, with about 38.95 °C of margin to the modeled 100 °C limit. The whole-footprint estimate was 21.21 K rise, within a factor of two of the 35.94 K fine-grid peak rise. The grid result is specific to this baseline. A different configuration, especially one with embedded fluid channels, needs its own resolution check.

| Numerical check at 64×64 | Observed |
| --- | --- |
| Zero input power | 25.00 °C throughout both active layers |
| Double power | 72.11 K rise vs. 36.05 K at nominal power |
| Mirror symmetry | 0.00 K maximum difference across the y midpoint at exported precision |
| Double top TIM thickness | 65.65 °C peak vs. 61.05 °C baseline |
| Move the hot tier farther from the plate | 52.62 °C peak vs. 50.56 °C with hot tier near the plate |

All eight automated numerical checks passed, including the coolant-rise, hand-estimate and grid-refinement checks.

HotSpot's `resolved.config` emits `-detailed_3D_used 0` before it creates the grid model. The global `-detailed_3D on` setting is what the grid constructor consumes, and the script checks that global setting. The current verification covered the approved numerical inputs and checked output behavior with the detailed flag enabled.

## Gate 2 validation status

- **C1 candidate.** Ramakrishnan et al., *Experimental Investigation of Direct Liquid Cooling of a Two-Die Package*, gives coolant conditions, heat inputs, and measured spreader case temperatures at thermocouples B and D. Figure 7 is a candidate for independent comparison. Reconstruct the test article and decide the boundary from independently supported geometry and coolant conditions before scoring the case-to-inlet rise. Figure 9 derives a resistance from the same temperature observations, so using that resistance to fit the model would make those points calibration data. Keep different conditions for a holdout if calibration is needed. The 260 W accelerator's maximum grid cell is a different quantity. [Open paper](https://par.nsf.gov/servlets/purl/10058146)
- **C2 candidate.** Retain the Phase 2 IBM Figure 20 sensor-line rise targets, including their graph-read uncertainty. The paper tests four liquid cavities and heater/probe geometry with additional heat paths. The 54 µm channels and 46 µm walls are only about 1.4 and 1.2 cells wide at 256×256 over the 10 mm footprint. At 512×512 and 54% fluid occupancy, the pinned solver's dense hydraulic assembly has a nominal size of roughly 150 GiB for one cavity, before thermal solution. The hydraulic conductance routine uses cell width as channel width, so increasing the number of fluid cells across a channel also changes the hydraulic representation. A coarse run is insufficient to establish geometry or flow fidelity. Figure 18 is another load pattern on the same experimental rig. Check the ability to reproduce the flow split, channel widths and line-probe metric in a suitable solver before using either for a numerical validation decision. [IBM paper](https://doi.org/10.1109/3DIC.2009.5306530)
- **Acceptance.** Keep the Phase 2 tolerance of 10% absolute relative error on matched temperature rise. No parameters were calibrated in this baseline. No independent error is available yet. The project plan allows a suitable alternative solver or a directional designation if experimental reproduction is infeasible.

Sources for implementation behavior are the pinned [HotSpot example 4](https://github.com/uvahotspot/HotSpot/tree/f18831e48cef5d62580585cca0d7fab6c71bc3cc/examples/example4), [command-line parser](https://github.com/uvahotspot/HotSpot/blob/f18831e48cef5d62580585cca0d7fab6c71bc3cc/hotspot.c), [grid solver](https://github.com/uvahotspot/HotSpot/blob/f18831e48cef5d62580585cca0d7fab6c71bc3cc/temperature_grid.c), and [hydraulic solver](https://github.com/uvahotspot/HotSpot/blob/f18831e48cef5d62580585cca0d7fab6c71bc3cc/microchannel.c).

## Decision and AI-use log — 2026-12-05

The researcher asked to start Phase 3 after closing the Phase 2 source audit and had previously requested automation. ChatGPT implemented input generation, steady-state execution, grid parsing and numerical checks in `scripts/run_phase3_baseline.py`. The Phase 2 archive was updated in the test checkout with the researcher-confirmed audit script. The generated power trace, resolved configuration and raw grid outputs were inspected against the Phase 2 inputs and pinned HotSpot source. Early trials with detailed materials disabled by the CLI default were discarded after inspecting HotSpot's resolved settings. The reported runs enable the detailed material model. The cold-plate boundary mapping and convergence rule above are Phase 3 implementation decisions.
