"""Phase 6: engineering metrics and economic sensitivity."""

import csv
import json
import math
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/phase4_matrix"
OUT = ROOT / "results/phase6_analysis"

OUT.mkdir(parents=True, exist_ok=False)

cfg = json.loads(
    (ROOT / "configs/phase2_research_config.json").read_text()
)

qa = json.loads(
    (ROOT / "results/phase5_verification/verification_report.json")
    .read_text()
)

assert qa["checks_failed"] == 0
assert qa["total_cases"] == 18

with (ROOT / "data/phase2_parameters.csv").open() as f:
    params = {
        r["parameter"]: r
        for r in csv.DictReader(f)
    }

df = pd.read_csv(
    SOURCE / "results.csv",
    keep_default_na=False
)

assert len(df) == 18
assert df["case"].is_unique

full = float(cfg["total_power_W"])
fixed = float(cfg["fixed_power_fraction"])
limit = float(cfg["temperature_limit_C"])

cost_c1 = float(params["cold_plate_cost"]["value"])
cost_c2 = float(params["microchannel_cost"]["value"])

flow = 44.620796026870266
pressure = float(params["pump_supply_pressure"]["value"])

hydraulic_W = pressure * flow * 1e-6 / 60

master = df.copy()

master["power_reduction_pct"] = (
    100 * (1 - master["power_scale"])
)

master["performance_loss_pct"] = (
    100 - master["performance_pct"]
)

master["performance_per_relative_cost"] = (
    master["performance_pct"]
    / master["relative_cost"]
)

master["temperature_rise_K"] = (
    master["peak_C"]
    - float(params["coolant_inlet"]["value"])
)

master["temperature_gate_90C_fixed_operating_point"] = (
    master["peak_C"] <= 90
)

master["ideal_channel_hydraulic_W"] = [
    hydraulic_W if c == "C2" else "Unknown"
    for c in master["cooling"]
]

master["actual_pump_electric_W"] = "Unknown"
master["facility_cooling_energy"] = "Unknown"

master["cooling_implementation"] = [
    "External package cold plate"
    if c == "C1"
    else "Embedded microchannel interposer"
    for c in master["cooling"]
]

master["implementation_risk_notes"] = [
    "Package interface, contact resistance and loop reliability"
    if c == "C1"
    else "Embedded channel fabrication, sealing, pressure and flow"
    for c in master["cooling"]
]

master["validation_status"] = (
    "Directional analysis; Gate 2 not passed"
)

# Independently recompute the nominal performance.
nominal = 100 * (
    (df["power_scale"] - fixed) / (1 - fixed)
) ** (1 / cfg["performance_exponent"])

assert (
    abs(nominal - df["performance_pct"]) < 0.011
).all()

expected_cost = df["cooling"].map({
    "C1": cost_c1,
    "C2": cost_c2
})

assert (
    abs(expected_cost - df["relative_cost"]) < 1e-8
).all()

assert (
    abs(limit - df["peak_C"] - df["margin_C"]) < 0.011
).all()

# Performance sensitivity: 18 cases x 3 exponents.
performance_rows = []

for _, r in df.iterrows():
    for n in cfg["performance_exponent_sensitivity"]:

        performance = 100 * (
            (r["power_scale"] - fixed) / (1 - fixed)
        ) ** (1 / n)

        performance_rows.append({
            "case": r["case"],
            "cooling": r["cooling"],
            "placement": r["placement"],
            "policy": r["policy"],
            "exponent": n,
            "power_W": r["power_W"],
            "performance_pct": performance,
            "performance_loss_pct": 100 - performance,
            "peak_C": r["peak_C"],
            "gate_pass": r["gate_pass"]
        })

performance_df = pd.DataFrame(performance_rows)

# Cost sensitivity: 18 cases x 3 cost scenarios.
cost_rows = []

for _, r in df.iterrows():
    for scenario, multiplier in zip(
        ["low", "nominal", "high"],
        cfg["cost_scenarios"]
    ):
        cost = (
            cost_c1 if r["cooling"] == "C1"
            else multiplier
        )

        cost_rows.append({
            "case": r["case"],
            "cooling": r["cooling"],
            "placement": r["placement"],
            "policy": r["policy"],
            "cost_scenario": scenario,
            "relative_cost": cost,
            "performance_pct": r["performance_pct"],
            "performance_per_relative_cost":
                r["performance_pct"] / cost,
            "gate_pass": r["gate_pass"]
        })

cost_df = pd.DataFrame(cost_rows)

assert len(performance_df) == 54
assert len(cost_df) == 54

master.to_csv(
    OUT / "master_results.csv", index=False
)

performance_df.to_csv(
    OUT / "performance_sensitivity.csv", index=False
)

cost_df.to_csv(
    OUT / "cost_sensitivity.csv", index=False
)

# Spreadsheet inputs for independent Excel formula check.
excel = pd.DataFrame({
    "Case": df["case"],
    "Power_W": df["power_W"],
    "Peak_C": df["peak_C"],
    "Relative_cost": df["relative_cost"],
    "Python_performance_pct": df["performance_pct"],
    "Python_margin_C": df["margin_C"],
    "Excel_performance_pct": "",
    "Excel_margin_C": "",
    "Excel_performance_difference": "",
    "Excel_margin_difference": "",
    "Excel_check": ""
})

assumptions = pd.DataFrame([
    ["Full power (W)", full],
    ["Fixed power fraction", fixed],
    ["Nominal exponent", cfg["performance_exponent"]],
    ["Temperature limit (C)", limit],
    ["Cold plate relative cost", cost_c1],
    ["Microchannel nominal relative cost", cost_c2],
    ["Nominal channel flow (mL/min)", flow],
    ["Nominal pressure difference (Pa)", pressure]
], columns=["Parameter", "Value"])

workbook = OUT / "phase6_analysis.xlsx"

with pd.ExcelWriter(
    workbook, engine="openpyxl"
) as writer:

    master.to_excel(
        writer, sheet_name="Master Results", index=False
    )

    performance_df.to_excel(
        writer, sheet_name="Performance Sensitivity",
        index=False
    )

    cost_df.to_excel(
        writer, sheet_name="Cost Sensitivity",
        index=False
    )

    assumptions.to_excel(
        writer, sheet_name="Assumptions", index=False
    )

    excel.to_excel(
        writer, sheet_name="Independent Check",
        index=False
    )

    ws = writer.sheets["Independent Check"]

    for row in range(2, 20):

        ws[f"G{row}"] = (
            f"=100*POWER("
            f"(B{row}/Assumptions!$B$2-"
            f"Assumptions!$B$3)/"
            f"(1-Assumptions!$B$3),"
            f"1/Assumptions!$B$4)"
        )

        ws[f"H{row}"] = (
            f"=Assumptions!$B$5-C{row}"
        )

        ws[f"I{row}"] = (
            f"=ABS(E{row}-G{row})"
        )

        ws[f"J{row}"] = (
            f"=ABS(F{row}-H{row})"
        )

        ws[f"K{row}"] = (
            f'=IF(AND(I{row}<0.011,'
            f'J{row}<0.011),"PASS","FAIL")'
        )

        for col in "BCDEFGHIJ":
            ws[f"{col}{row}"].number_format = "0.0000"

    # Basic formatting for all worksheets.
    for ws in writer.sheets.values():
        ws.freeze_panes = "B2"
        ws.auto_filter.ref = ws.dimensions

        for cell in ws[1]:
            cell.font = Font(
                bold=True, color="FFFFFF"
            )
            cell.fill = PatternFill(
                "solid", fgColor="17365D"
            )

        for col in ws.columns:
            width = min(
                55,
                max(
                    12,
                    len(str(col[0].value)) + 3,
                    max(
                        len(str(c.value or ""))
                        for c in col[1:]
                        if c.data_type != "f"
                    ) + 2
                    if any(
                        c.data_type != "f"
                        for c in col[1:]
                    ) else 12
                )
            )

            ws.column_dimensions[
                get_column_letter(col[0].column)
            ].width = width

summary = {
    "total_cases": len(master),
    "temperature_gate_passed": int(
        master["gate_pass"].sum()
    ),
    "temperature_gate_failed": int(
        (~master["gate_pass"]).sum()
    ),
    "fixed_operating_points_passing_90C": int(
        master[
            "temperature_gate_90C_fixed_operating_point"
        ].sum()
    ),
    "performance_sensitivity_rows": len(performance_df),
    "cost_sensitivity_rows": len(cost_df),
    "nominal_microchannel_hydraulic_W": hydraulic_W,
    "actual_cooling_energy_comparison": "Unavailable",
    "experimental_validation": (
        "Gate 2 not passed; directional fallback"
    ),
    "spreadsheet_review": "Pending Excel recalculation"
}

(OUT / "summary.json").write_text(
    json.dumps(summary, indent=2) + "\n"
)

print("\n===== PHASE 6 MASTER RESULTS =====\n")

columns = [
    "case",
    "power_W",
    "peak_C",
    "performance_pct",
    "performance_loss_pct",
    "relative_cost",
    "performance_per_relative_cost",
    "gate_pass"
]

print(master[columns].round(2).to_string(index=False))

print("\n===== PERFORMANCE SENSITIVITY =====\n")

print(
    performance_df.pivot(
        index="case",
        columns="exponent",
        values="performance_pct"
    ).round(2).to_string()
)

print("\n===== SUMMARY =====\n")
print(json.dumps(summary, indent=2))

print("\nExcel workbook:", workbook)
print("PHASE 6 ANALYSIS GENERATED SUCCESSFULLY")
