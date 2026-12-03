# Phase 2 decision and AI-use addendum — 2026-12-03

## Researcher decisions
Approved in chat: Step 2.1 methods, generic eight-chiplet two-tier 260 W design, P1/P2/P3, C1 top cold plate, C2 embedded interposer channels, 100 °C generic gate and 90–100 °C sensitivity; all previously proposed material/cooling/cost/performance assumptions and ranges. No claim of a product-specific temperature limit. P3 is cooling-relative, not invariant across C1/C2. Keep all original Phase 0/1 logs; this is a dated continuation.

The researcher reviewed the AMD, MFIT and Han sections and supplied the IBM PDF; that does not establish individual numeric source verification. All source checks remain separately tracked. Source values and assumptions are distinguished in the CSV. The target model is hypothetical; AMD is motivation, not a claimed physical reconstruction. Fixed-power fraction is 0.20; T2 at total 0.80 gives scalable fraction 0.75 and estimated performance 86.6% for n=2. C2 cost scenarios 1.2/1.5/2.5 are not market prices. Facility retrofit estimate is context only.

## Validation decision (AI recommendation, subject to reconstruction checks)
IBM 2009 Fig.20 2-port CH experimental top-tier four-heater configuration selected as a candidate independent measured benchmark; 48 W applied, 20 °C inlet, 100 kPa pressure drop. Fig.18 is an additional different measured pattern; preserve it as an independent check if used. The headline 54.7 K in Fig.21 is a projected pin-fin simulation and must not be used as experimental ground truth. The authors report raw deviations of 0–21% (p.7) and estimate ±10% excluding parasitic effects. We do not inherit this accuracy. Our criterion remains 10% rise error, matched sensor-line-average, not maximum grid cell. Approximate graph readings have uncertainty; verify before use. Benchmark compatibility and Gate 2 remain open.

## AI-use record
ChatGPT extracted candidate literature data and IBM setup, visually digitized Fig.20 approximately, checked cost source and duct correlation, assembled parameter and placement files, generated numerical checks and evaluator. Researcher supplied approvals; no individual source verification or HotSpot validation performed on their behalf. Source PDFs not included in archive (IEEE licensed copies). Check code before using it; no new HotSpot runs in this package.
