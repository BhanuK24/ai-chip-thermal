# Phase 3 — Cold-Plate Experimental Benchmark

Date: December 5, 2026

## 1. Objective

Evaluate the accuracy and limitations of the simplified
cold-plate thermal modeling approach by comparing HotSpot
predictions against published experimental measurements.

This experimental reconstruction is separate from the
representative 3D AI accelerator model.

## 2. Experimental reference

Ramakrishnan et al., Experimental Investigation of Direct
Liquid Cooling of a Two-Die Package.

https://par.nsf.gov/servlets/purl/10058146

Figure 7, purple markers, is used as the experimental
reference. Temperatures were visually digitized with an
estimated reading precision of approximately +/- 0.2 C.

Experimental operating conditions:

- Coolant inlet temperature: 29 C
- Coolant flow rate: 1 L/min
- FPGA power: 90 W
- SKX power: 50, 100, 150, and 210 W

## 3. Modeling methodology

HotSpot grid-based steady-state thermal simulation was used.

The experimental geometry was approximately reconstructed
using the reported heater dimensions and copper cold-plate
base thickness.

Model parameters and approximations:

- Model footprint: 72 mm x 72 mm
- SKX heater: 20.58 mm x 31.04 mm
- FPGA heater: 20.58 mm x 15.47 mm
- Approximate die separation: 6.42 mm
- Copper cold-plate base thickness: 3.5 mm
- Copper thermal conductivity: 400 W/(m K)
- Approximate integrated heat spreader thickness: 1 mm
- Approximate TIM thickness: 20 micrometers
- TIM thermal conductivity: 4 W/(m K)
- Heater-face layer thickness: 150 micrometers
- Grid resolution: 64 x 64
- Secondary cooling path disabled
- Sensor positions approximated using die centers
- Uniform coolant reference temperature

The actual experimental setup has more complex geometry,
including copper heater blocks and internal coolant channels.

The model does not explicitly resolve coolant warming or
the internal cold-plate flow distribution.

## 4. Calibration and validation protocol

One lumped thermal boundary resistance was calibrated by
matching the mean temperature of sensors B and D at
50 W SKX power and 90 W FPGA power.

Nine binary-search calibration simulations were performed.

The 100 W, 150 W, and 210 W SKX configurations were
held out from calibration.

The error metric is:

Error (%) = 100 * abs(T_simulated - T_measured)
                  / (T_measured - T_inlet)

The nominal validation tolerance is 10 percent per sensor.

## 5. Reproduced results

All 13 HotSpot simulations completed successfully on
the researcher's WSL2 Ubuntu environment.

Calibrated experimental thermal resistance:

R = 0.0060927734375 K/W

The calibrated resistance is specific to this experimental
reconstruction. It does not replace the representative
accelerator model's approved 0.05 K/W boundary resistance.

| SKX power | Sensor | Measured C | Predicted C | Error % | Split |
|---|---|---|---|---|---|
| 50 W | B | 32.00 | 32.07 | 2.33 | Calibration |
| 50 W | D | 36.40 | 36.33 | 0.95 | Calibration |
| 100 W | B | 34.60 | 34.68 | 1.43 | Holdout |
| 100 W | D | 37.50 | 36.57 | 10.94 | Holdout |
| 150 W | B | 36.90 | 37.29 | 4.94 | Holdout |
| 150 W | D | 38.80 | 36.81 | 20.31 | Holdout |
| 210 W | B | 40.10 | 40.42 | 2.88 | Holdout |
| 210 W | D | 40.00 | 37.09 | 26.45 | Holdout |

Independent measurements within tolerance: 3 of 6.

Maximum independent temperature-rise error: 26.45 percent.

Strict experimental validation criterion: NOT MET.

## 6. Interpretation and limitations

Sensor B predictions agree with the reported experimental
measurements within the proposed tolerance at all loads.

Sensor D predictions increasingly underestimate temperature
as SKX power increases.

This behavior is consistent with downstream coolant warming,
which is not explicitly represented by the uniform thermal
boundary condition. The source paper's flow reversal
experiment provides qualitative support for this explanation.

Uncertain geometry, thermal contact resistance, sensor depth,
and graph-digitization uncertainty may also contribute.

These results provide partial experimental support for the
modeling approach but do not establish full quantitative
validation of the representative accelerator.

No further parameter fitting to the held-out measurements
was performed.

## 7. Gate 2 status and research decision

Gate 2 remains OPEN.

The cold-plate experimental comparison is complete, but
the strict 10 percent validation criterion was not met.

Retain the original tolerance. Do not adjust the metric
or fit held-out measurements merely to obtain a pass.

Continue developing the microchannel cooling model and
its experimental comparison.

If full independent validation cannot be established,
use the directional-model fallback specified in the
original project completion plan.

Any final conclusions must explicitly communicate the
model-validation limitations.

## 8. Reproduction

From the repository root:

    python3 scripts/run_phase3_coldplate_benchmark.py

Use --out with a new directory for additional runs.

Output files:

- results/phase3_coldplate_benchmark/comparison.csv
- results/phase3_coldplate_benchmark/summary.json

Individual simulation directories contain generated
floorplans, layer configurations, power traces,
HotSpot configuration files, raw thermal results, and logs.

## 9. Decision and AI-use record

Date: December 5, 2026

Decision: Use a single-parameter calibration with
independent higher-power holdout cases.

Decision: Preserve the 10 percent validation criterion
and report failed comparisons transparently.

AI assistance: ChatGPT helped identify the experimental
reference, digitize approximate graph values, construct
the simplified experimental model, generate the automation
script, interpret results, and draft documentation.

Verification: The researcher executed the script locally
in WSL2 on December 5, 2026. All 13 simulations completed,
and the resulting temperatures and errors reproduced the
earlier AI-assisted execution.

Independent researcher review of this newly introduced
experimental source and its reconstructed assumptions
remains pending.

