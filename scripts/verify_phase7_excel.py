"""Independent Excel verification of Phase 7 decision scores."""

from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment
)
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
DECISION = ROOT / "results/phase7_decision"
THERMAL = ROOT / "results/phase7_thermal"

physical = pd.read_csv(THERMAL / "summary.csv")
decision = pd.read_csv(
    DECISION / "nominal_decision_matrix.csv"
)

nominal = physical[
    physical["scenario"] == "S00_nominal"
].copy()

assert len(nominal) == 18
assert len(physical) == 198
assert len(decision) == 10

wb = Workbook()
wb.remove(wb.active)

BLUE = "17365D"
WHITE = "FFFFFF"
GREEN = "E2F0D9"


def style_sheet(ws):

    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions

    for cell in ws[1]:

        cell.fill = PatternFill(
            "solid", fgColor=BLUE
        )

        cell.font = Font(
            color=WHITE, bold=True
        )

        cell.alignment = Alignment(
            horizontal="center", wrap_text=True
        )

    ws.row_dimensions[1].height = 32

    for column in ws.columns:

        letter = column[0].column_letter

        width = max(
            len(str(cell.value or ""))
            if cell.data_type != "f" else 16
            for cell in column
        )

        ws.column_dimensions[letter].width = min(
            max(width + 3, 14), 48
        )


def export_df(name, df):

    ws = wb.create_sheet(name)

    ws.append(list(df.columns))

    for values in df.itertuples(
        index=False, name=None
    ):

        ws.append([
            None if pd.isna(v) else v
            for v in values
        ])

    style_sheet(ws)

    return ws


columns = [
    "case", "cooling", "placement", "policy",
    "power_W", "peak_C", "limit_C",
    "margin_C", "performance_pct",
    "relative_cost", "gate_pass",
    "fluid_max_C", "coolant_screen",
]

export_df(
    "Nominal Results",
    nominal[columns]
)

export_df(
    "Physical Sensitivity",
    physical[["scenario"] + columns]
)

export_df(
    "Pareto Frontier",
    pd.read_csv(DECISION / "nominal_pareto.csv")[columns]
)

export_df(
    "Robustness",
    pd.read_csv(DECISION / "robustness_summary.csv")
)

export_df(
    "Sensitivity Tests",
    pd.read_csv(DECISION / "sensitivity_tests.csv")
)

# Explicit independent stakeholder priority calculation.

weights = wb.create_sheet("Weights")

weights.append([
    "Criterion",
    "Operator wins",
    "Community wins",
    "Operator weight",
    "Community weight",
    "Pugh tolerance",
])

for i, data in enumerate([
    ("Thermal margin", 2, 3, 2),
    ("Performance", 3, 0, 1),
    ("Relative cost", 1, 1, 0.05),
    ("Implementation risk", 0, 2, 0),
], start=2):

    criterion, operator, community, tolerance = data

    weights.append([
        criterion,
        operator,
        community,
        f"=B{i}/SUM($B$2:$B$5)",
        f"=C{i}/SUM($C$2:$C$5)",
        tolerance
    ])

weights.append([
    "Total", "=SUM(B2:B5)", "=SUM(C2:C5)",
    "=SUM(D2:D5)", "=SUM(E2:E5)", None
])

style_sheet(weights)

for row in weights.iter_rows(
    min_row=2, min_col=4, max_col=5
):
    for cell in row:
        cell.number_format = "0.00%"

# Independent Pugh matrix calculations.

for stakeholder, weight_col in [
    ("operator", "D"),
    ("community", "E"),
]:

    ws = wb.create_sheet(
        stakeholder.capitalize() + " Check"
    )

    ws.append([
        "Case",
        "Power scale",
        "Peak C",
        "Limit C",
        "Relative cost",
        "Risk index",
        "Python score",
        "Python rank",
        "Excel margin",
        "Excel performance",
        "Margin rating",
        "Performance rating",
        "Cost rating",
        "Risk rating",
        "Excel score",
        "Excel rank",
        "Score difference",
        "Check"
    ])

    subset = decision[
        decision["stakeholder"] == stakeholder
    ].copy()

    subset["baseline_order"] = (
        subset["case"] != "C1-P1-T1"
    )

    subset = subset.sort_values(
        ["baseline_order", "case"]
    )

    for i, (_, row) in enumerate(
        subset.iterrows(), start=2
    ):

        assert bool(row["gate_pass"])

        ws.append([
            row["case"],
            float(row["power_scale"]),
            float(row["peak_C"]),
            float(row["limit_C"]),
            float(row["relative_cost"]),
            int(row["risk"]),
            float(row["score"]),
            int(row["rank"]),

            # Thermal margin and performance.
            f"=D{i}-C{i}",
            f"=100*((B{i}-0.2)/0.8)^(1/2)",

            # Ratings relative to baseline in row 2.
            f'=IF(I{i}-$I$2>Weights!$F$2,1,'
            f'IF(I{i}-$I$2<-Weights!$F$2,-1,0))',

            f'=IF(J{i}-$J$2>Weights!$F$3,1,'
            f'IF(J{i}-$J$2<-Weights!$F$3,-1,0))',

            f'=IF($E$2-E{i}>Weights!$F$4,1,'
            f'IF($E$2-E{i}<-Weights!$F$4,-1,0))',

            f'=IF($F$2-F{i}>0,1,'
            f'IF($F$2-F{i}<0,-1,0))',

            # Weighted score.
            f"=K{i}*Weights!${weight_col}$2"
            f"+L{i}*Weights!${weight_col}$3"
            f"+M{i}*Weights!${weight_col}$4"
            f"+N{i}*Weights!${weight_col}$5",

            # Competition ranking, retaining ties.
            f"=RANK(O{i},$O$2:$O$6,0)",

            f"=ABS(O{i}-G{i})",

            f'=IF(AND(Q{i}<0.00000001,'
            f'P{i}=H{i},C{i}<=D{i}),'
            f'"PASS","FAIL")'
        ])

    style_sheet(ws)

    for i in range(2, 7):

        for col in ["G", "O", "Q"]:
            ws[f"{col}{i}"].number_format = "0.000000"

        ws[f"R{i}"].fill = PatternFill(
            "solid", fgColor=GREEN
        )

# Assumptions and limitations.

notes = wb.create_sheet("Assumptions")

notes.append(["Item", "Description"])

for row in [
    ("Baseline", "C1-P1-T1"),
    ("Nominal temperature limit", "100 degrees C"),
    ("Nominal power", "260 W"),
    ("Fixed power fraction", "20%"),
    ("Performance exponent", "2; sensitivity 1 to 3"),
    ("Relative cold-plate cost", "1.0"),
    ("Relative microchannel cost", "1.5; sensitivity 1.2 to 2.5"),
    ("Risk", "Qualitative assumption; C1=0 and C2=1"),
    ("Cooling energy", "Excluded: comparable system-level data unavailable"),
    ("Sensitivity tests", "7128 mathematical evaluations"),
    ("Validation", "Directional fallback; incomplete experimental validation"),
    ("Ties", "Equal ranks retained; no arbitrary tie breaking"),
    ("Interpretation", "Test frequencies are not probabilities"),
]:
    notes.append(row)

style_sheet(notes)

notes.column_dimensions["B"].width = 85

wb.active = wb.sheetnames.index("Operator Check")

file = DECISION / "phase7_decision.xlsx"

wb.save(file)

print("Excel workbook generated:", file)
print("Independent formula checks: 10")
print("Open in Excel, recalculate, and save.")
