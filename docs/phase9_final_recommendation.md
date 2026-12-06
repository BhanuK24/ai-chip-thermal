# Final Engineering Recommendation

Project: Architecture-Cooling Co-Design for Managing
Heat in 3D-Stacked AI Accelerator Chips

Researcher: Bhanu Kankanala

Course: INTEREGR 397, University of Wisconsin-Madison

Date: 2026-12-05

## Recommendation

Chip architects, packaging engineers and data center
operators should prioritize cold-plate cooling with
P3 chiplet placement for further prototype development,
using the demonstrated full-power operating point
and investigating adaptive thermal control for deployment.

## Quantitative evidence

Compared with C1-P1-T1, C1-P3-T1 reduces simulated peak
temperature from 61.05 C to
50.56 C at the same 260 W power,
100% estimated performance and 1.0 relative cooling cost.

The improvement is 10.49 C, corresponding
to a 29.10% reduction in temperature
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
45.45 C at 208 W and approximately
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
