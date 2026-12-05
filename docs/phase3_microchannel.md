# Phase 3 — Native Microchannel Cooling Model

Date: December 5, 2026

## Objective

Develop a steady-state embedded microchannel cooling
model for the representative two-tier AI accelerator.

The model uses the geometry, materials, and physical
parameters approved and audited during Phase 2.

## Model configuration

- Simulator: HotSpot, pinned Phase 1 build with SuperLU
- Accelerator footprint: 20.8 mm x 20.8 mm
- Nominal total power: 260 W
- Number of active tiers: 2
- Embedded channel count: 31
- Channel width: 325 micrometers
- Channel height: 100 micrometers
- Interposer cap and base: 50 micrometers each
- Total interposer thickness: 200 micrometers
- Coolant: water with constant properties
- Coolant inlet temperature: 25 C
- Nominal pressure difference: 20 kPa
- Nominal hydraulic grid: 64 x 64
- Heat transfer coefficient: 19626 W/(m^2 K)
- External top boundary resistance: 10000 K/W
- Secondary thermal path: disabled

The native HotSpot microchannel implementation models
fluid flow and heat transport through the embedded
cooling layer.

The nominal flow direction is right to left. An ideal
pump boundary with zero internal resistance is assumed.
Manifold losses are not explicitly modeled.

These are modeling assumptions rather than experimentally
verified properties of an implemented cooling system.

## Numerical verification

Five diagnostic simulations were reproduced successfully
by the researcher in the WSL2 environment.

| Configuration | Power W | Pressure kPa | Peak C |
|---|---:|---:|---:|
| P1 nominal | 260 | 20 | 123.40 |
| Zero power | 0 | 20 | 25.00 |
| Half power | 130 | 20 | 74.20 |
| Double pressure | 260 | 40 | 89.83 |
| P3 nominal | 260 | 20 | 119.08 |

All five numerical sanity checks passed:

- Zero-power equilibrium at coolant temperature.
- Linear temperature rise with applied power.
- Increased pressure reduces peak temperature.
- Coolant warms along the flow direction.
- Estimated energy balance within one percent.

Maximum estimated energy imbalance in these powered
diagnostic cases was approximately 0.0034 percent.

Energy balance is an internal consistency check and
does not independently establish experimental accuracy.

## Hydraulic results

The estimated nominal flow is 44.62 mL/min, calculated
using the pinned HotSpot rectangular channel conductance
equation and the prescribed pressure difference.

The Phase 2 literature reference is 53.5 mL/min.

The nominal model therefore predicts approximately
16.6 percent lower flow than the literature reference.

This is not a formal validation error because the
reference and reconstructed hydraulic geometries
are not necessarily equivalent.

At 260 W the predicted mean outlet temperature
is approximately 108.78 C.

The model assumes constant-property, single-phase
liquid water. Because absolute coolant pressure and
local boiling conditions are not established,
physical applicability at these temperatures is uncertain.

Such configurations must be identified as physically
unverified, even when the numerical solver converges.

## Resolution limitations

The 64 x 64 grid represents each 325 micrometer
channel with one fluid cell across its width.

The pinned HotSpot hydraulic conductance routine
uses grid-cell width as the hydraulic channel width.

Naively refining the grid therefore changes the
hydraulic representation and can alter effective
channel conductance.

Consequently, C2 grid independence has not been
established. The grid-convergence result from C1
cannot be transferred to C2.

## Independent experimental validation limitations

The IBM experimental benchmark identified during
Phase 2 uses four coolant cavities, three active tiers,
a 10 mm square footprint, approximately 54 micrometer
wide channels, and a 100 kPa pressure boundary.

Its geometry differs substantially from the
representative accelerator.

Adequate geometric refinement would introduce
substantial memory requirements in the native dense
hydraulic matrix assembly.

A faithful independent experimental reconstruction
has therefore not been established.

No claim is made that the C2 model meets the
proposed 10 percent experimental error tolerance.

## Flow direction sensitivity

Reversing the coolant flow changes the relationship
between coolant warming and chiplet placement.

At 260 W, reversing the flow reduced the P1 peak
temperature from 123.40 C to 116.13 C.

P3 remained at 119.08 C at the reported precision.

The reversed P2 peak was 119.69 C.

All reversed-flow cases exceeded the 100 C
modeled junction temperature limit.

The nominal flow direction is retained to avoid
selecting a favorable configuration after seeing
the simulation results.

## Reproduction

From the repository root:

    python3 scripts/run_phase3_microchannel.py

    python3 scripts/run_phase3_flow_sensitivity.py

Use a new --out directory when repeating the main
microchannel diagnostic suite.

The generated thermal inputs, raw temperatures,
logs, and summarized results remain available locally.

## Research decision and AI use

The native HotSpot cooling implementation is retained
rather than replacing it with a fitted resistance proxy.

The model is suitable for conditional directional
analysis, subject to the stated hydraulic, thermal,
and experimental validation limitations.

ChatGPT generated the input automation, assisted in
interpreting the native solver implementation,
and drafted the numerical verification methodology.

The researcher reproduced the numerical simulations
locally and retained the resulting JSON summaries.

Gate 2 experimental validation is not established.

## Complete flow-direction results

| Placement | Nominal C | Reversed C | Change C |
|---|---:|---:|---:|
| P1 | 123.40 | 116.13 | -7.27 |
| P2 | 119.79 | 119.69 | -0.10 |
| P3 | 119.08 | 119.08 | +0.00 |
