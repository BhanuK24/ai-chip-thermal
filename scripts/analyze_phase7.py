"""Phase 7 decision matrix and sensitivity analysis."""

from pathlib import Path
from itertools import product
import json
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
THERMAL = ROOT / "results/phase7_thermal"
OUT = ROOT / "results/phase7_decision"
FIG = ROOT / "figures/phase7"

OUT.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(THERMAL / "summary.csv")

assert len(df) == 198
assert not df.duplicated(["scenario", "case"]).any()
assert df["scenario"].nunique() == 11
assert (df.groupby("scenario").size() == 18).all()

df["gate_pass"] = (
    df["gate_pass"].astype(str).str.lower() == "true"
)

assert (
    df["gate_pass"] == (df["peak_C"] <= df["limit_C"])
).all()

BASE = "C1-P1-T1"

FINALISTS = [
    BASE,
    "C1-P2-T1",
    "C1-P3-T1",
    "C1-P3-T2",
    "C2-P3-T3",
]

CRITERIA = [
    "margin", "performance", "cost", "risk"
]

ORDERS = {
    "operator": [
        "performance", "margin", "cost", "risk"
    ],
    "community": [
        "margin", "risk", "cost", "performance"
    ],
}


def pairwise_weights(order, floor=0):

    wins = {
        name: floor for name in CRITERIA
    }

    for i, name in enumerate(order):
        for other in order[i + 1:]:
            wins[name] += 1

    total = sum(wins.values())

    return {
        k: v / total
        for k, v in wins.items()
    }


def weight_variants(stakeholder):

    order = ORDERS[stakeholder]
    base = pairwise_weights(order)

    yield "base", base

    yield "positive_floor", pairwise_weights(
        order, floor=1
    )

    swapped = order.copy()
    swapped[0], swapped[1] = swapped[1], swapped[0]

    yield "swap_top_two", pairwise_weights(swapped)

    for criterion in CRITERIA:

        if base[criterion] == 0:
            continue

        for factor in (0.5, 1.5):

            weights = base.copy()
            weights[criterion] *= factor

            total = sum(weights.values())

            yield (
                f"{criterion}_x{factor}",
                {k: v / total for k, v in weights.items()}
            )


def pareto(group):

    feasible = group[group["gate_pass"]].copy()

    values = feasible[
        ["peak_C", "performance_pct", "relative_cost"]
    ].to_numpy(copy=True)

    values[:, 1] *= -1

    keep = []

    for i, row in enumerate(values):

        dominated = np.any(
            np.all(values <= row + 1e-9, axis=1)
            & np.any(values < row - 1e-9, axis=1)
        )

        keep.append(not dominated)

    return feasible.loc[keep]


def categorical(delta, tolerance):

    return np.where(
        delta > tolerance, 1,
        np.where(delta < -tolerance, -1, 0)
    )


def score_cases(group, weights, exponent=2,
                c2_cost=1.5, risk_penalty=True,
                method="pugh"):

    group = group.copy()

    group["performance_pct"] = (
        100 * (
            (group["power_scale"] - 0.2) / 0.8
        ) ** (1 / exponent)
    )

    group["relative_cost"] = np.where(
        group["cooling"] == "C2", c2_cost, 1.0
    )

    group["risk"] = np.where(
        (group["cooling"] == "C2") & risk_penalty,
        1, 0
    )

    baseline = group.loc[group["case"] == BASE].iloc[0]

    delta = {
        "margin": (
            group["margin_C"] - baseline["margin_C"]
        ),
        "performance": (
            group["performance_pct"]
            - baseline["performance_pct"]
        ),
        "cost": (
            baseline["relative_cost"]
            - group["relative_cost"]
        ),
        "risk": baseline["risk"] - group["risk"],
    }

    tolerances = {
        "margin": 2.0,
        "performance": 1.0,
        "cost": 0.05,
        "risk": 0.0,
    }

    scales = {
        "margin": 100.0,
        "performance": 100.0,
        "cost": 1.5,
        "risk": 1.0,
    }

    weights = weights.copy()

    # Remove risk if all alternatives have equal risk.
    if not risk_penalty:
        weights["risk"] = 0.0

    total = sum(weights.values())

    weights = {
        k: v / total for k, v in weights.items()
    }

    group["score"] = 0.0

    for criterion in CRITERIA:

        if method == "pugh":
            values = categorical(
                delta[criterion],
                tolerances[criterion]
            )
        else:
            values = delta[criterion] / scales[criterion]

        group[f"{criterion}_rating"] = values

        group[f"{criterion}_weight"] = weights[criterion]

        group["score"] += (
            weights[criterion] * values
        )

    # A failed temperature gate disqualifies a case.
    group.loc[~group["gate_pass"], "score"] = np.nan

    group["rank"] = group["score"].round(10).rank(
        ascending=False, method="min"
    )

    group["winner"] = (
        group["gate_pass"] & (group["rank"] == 1)
    )

    return group


nominal = df[
    df["scenario"] == "S00_nominal"
].copy()

assert nominal["gate_pass"].sum() == 12

front = pareto(nominal)

front.to_csv(
    OUT / "nominal_pareto.csv", index=False
)

print("\n===== NOMINAL PARETO FRONT =====")

print(front[
    ["case", "peak_C", "performance_pct", "relative_cost"]
].to_string(index=False))

matrices = []

for stakeholder in ORDERS:

    weights = pairwise_weights(ORDERS[stakeholder])

    scored = score_cases(
        nominal, weights
    )

    scored = scored[
        scored["case"].isin(FINALISTS)
    ].copy()

    scored["rank"] = scored["score"].round(10).rank(
        ascending=False, method="min"
    )

    scored["winner"] = scored["rank"] == 1
    scored["stakeholder"] = stakeholder

    matrices.append(scored)

decision = pd.concat(matrices, ignore_index=True)

decision.to_csv(
    OUT / "nominal_decision_matrix.csv", index=False
)

print("\n===== NOMINAL DECISION MATRIX =====")

print(decision[
    [
        "stakeholder", "case",
        "margin_rating", "performance_rating",
        "cost_rating", "risk_rating",
        "score", "rank"
    ]
].round(4).to_string(index=False))

# Cross the approved decision assumptions with each
# independently simulated physical scenario.

records = []
rankings = []

for scenario, group in df.groupby("scenario"):

    for stakeholder in ORDERS:

        for variant, weights in weight_variants(stakeholder):

            for exponent, cost, risk, method in product(
                (1, 2, 3),
                (1.2, 1.5, 2.5),
                (True, False),
                ("pugh", "continuous"),
            ):

                scored = score_cases(
                    group,
                    weights,
                    exponent=exponent,
                    c2_cost=cost,
                    risk_penalty=risk,
                    method=method,
                )

                winners = scored.loc[
                    scored["winner"], "case"
                ].tolist()

                assert winners

                metadata = {
                    "test_id": len(records) + 1,
                    "scenario": scenario,
                    "stakeholder": stakeholder,
                    "weight_variant": variant,
                    "exponent": exponent,
                    "microchannel_cost": cost,
                    "risk_penalty": risk,
                    "method": method,
                }

                records.append({
                    **metadata,
                    "winner_count": len(winners),
                    "winners": "|".join(winners),
                    "winning_cooling": "|".join(sorted({
                        case.split("-")[0]
                        for case in winners
                    })),
                })

                for _, row in scored.iterrows():

                    rankings.append({
                        **metadata,
                        "case": row["case"],
                        "gate_pass": row["gate_pass"],
                        "score": row["score"],
                        "rank": row["rank"],
                        "winner": row["winner"],
                    })

tests = pd.DataFrame(records)
ranks = pd.DataFrame(rankings)

tests.to_csv(
    OUT / "sensitivity_tests.csv", index=False
)

ranks.to_csv(
    OUT / "all_case_rankings.csv", index=False
)

robustness = ranks.groupby("case").agg(
    tests=("test_id", "count"),
    feasible_tests=("gate_pass", "sum"),
    first_place_tests=("winner", "sum"),
    worst_feasible_rank=("rank", "max"),
).reset_index()

robustness["first_place_pct"] = (
    100 * robustness["first_place_tests"]
    / robustness["tests"]
)

robustness = robustness.sort_values(
    "first_place_pct", ascending=False
)

robustness.to_csv(
    OUT / "robustness_summary.csv", index=False
)

# Report unique winners separately from tied winners.

unique = tests[tests["winner_count"] == 1]

family_robustness = {
    "C1_only": int((tests["winning_cooling"] == "C1").sum()),
    "C2_only": int((tests["winning_cooling"] == "C2").sum()),
    "mixed": int((tests["winning_cooling"] == "C1|C2").sum()),
}

summary = {
    "physical_scenarios": int(df["scenario"].nunique()),
    "physical_result_rows": len(df),
    "decision_sensitivity_tests": len(tests),
    "individual_case_rankings": len(ranks),
    "nominal_feasible_cases": int(
        nominal["gate_pass"].sum()
    ),
    "nominal_pareto_cases": front["case"].tolist(),
    "unique_winner_tests": len(unique),
    "tied_winner_tests": int(
        (tests["winner_count"] > 1).sum()
    ),
    "cooling_family_robustness": family_robustness,
    "always_first_including_ties": robustness.loc[
        robustness["first_place_tests"]
        == robustness["tests"], "case"
    ].tolist(),
    "interpretation": (
        "Directional simulation study. Frequencies "
        "are proportions of tested assumptions, not "
        "statistical probabilities."
    ),
}

(OUT / "summary.json").write_text(
    json.dumps(summary, indent=2) + "\n"
)

print("\n===== ROBUSTNESS =====")

print(robustness.round(2).to_string(index=False))

print("\n===== FINAL SUMMARY =====")

print(json.dumps(summary, indent=2))

# Figures

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 150,
})

COLORS = {
    "C1": "#2474A6",
    "C2": "#D97732",
}


def save_plot(fig, name):

    fig.tight_layout()

    for extension in ("png", "pdf"):
        fig.savefig(
            FIG / f"{name}.{extension}",
            dpi=300,
            bbox_inches="tight"
        )

    plt.close(fig)


# Figure 1: nominal temperature comparison.

fig, ax = plt.subplots(figsize=(12, 5))

ax.bar(
    nominal["case"],
    nominal["peak_C"],
    color=nominal["cooling"].map(COLORS)
)

ax.axhline(
    100, color="#B22222", linestyle="--",
    label="100 C temperature limit"
)

ax.set_ylabel("Peak active-layer temperature (C)")
ax.set_title("Peak temperatures across all 18 cases")
ax.tick_params(axis="x", rotation=60)
ax.legend()

save_plot(fig, "01_nominal_temperatures")


# Figure 2: performance-temperature Pareto analysis.

fig, ax = plt.subplots(figsize=(9, 6))

for cooling, group in nominal.groupby("cooling"):

    passed = group[group["gate_pass"]]
    failed = group[~group["gate_pass"]]

    size = 65 * passed["relative_cost"]

    ax.scatter(
        passed["peak_C"],
        passed["performance_pct"],
        s=size,
        color=COLORS[cooling],
        label=f"{cooling} feasible"
    )

    ax.scatter(
        failed["peak_C"],
        failed["performance_pct"],
        color=COLORS[cooling],
        marker="x",
        label=f"{cooling} failed gate"
    )

unique_front = front.drop_duplicates(
    ["peak_C", "performance_pct", "relative_cost"]
).sort_values("peak_C")

ax.plot(
    unique_front["peak_C"],
    unique_front["performance_pct"],
    color="#222222",
    linestyle="--",
    label="Feasible Pareto frontier"
)

ax.axvline(100, color="#B22222", linestyle=":")
ax.set_xlabel("Peak active-layer temperature (C)")
ax.set_ylabel("Estimated performance (%)")
ax.set_title("Performance-temperature trade-off")
ax.legend(fontsize=9)

save_plot(fig, "02_pareto_frontier")


# Figure 3: full-power physical sensitivity.

full = df[df["policy"] == "T1"].copy()

pivot = full.pivot(
    index="scenario",
    columns=["cooling", "placement"],
    values="peak_C"
)

fig, ax = plt.subplots(figsize=(12, 6))

for cooling, placement in pivot.columns:

    ax.plot(
        range(len(pivot)),
        pivot[(cooling, placement)],
        marker="o",
        linestyle={
            "P1": "-",
            "P2": "--",
            "P3": ":",
        }[placement],
        color=COLORS[cooling],
        label=f"{cooling}-{placement}"
    )

ax.axhline(
    100, color="#B22222", linestyle="--",
    label="Nominal 100 C limit"
)

ax.set_xticks(range(len(pivot)))
ax.set_xticklabels(
    [s[4:].replace("_", " ") for s in pivot.index],
    rotation=45, ha="right"
)

ax.set_ylabel("Peak temperature (C)")
ax.set_title("Full-power thermal sensitivity at 260 W")
ax.legend(ncol=2, fontsize=9)

save_plot(fig, "03_thermal_sensitivity")


# Figure 4: ranking robustness.

fig, ax = plt.subplots(figsize=(9, 7))

plot_df = robustness.sort_values("first_place_pct")

ax.barh(
    plot_df["case"],
    plot_df["first_place_pct"],
    color=[
        COLORS[c[:2]] for c in plot_df["case"]
    ]
)

ax.set_xlim(0, 100)
ax.set_xlabel("First-place frequency, including ties (%)")
ax.set_title("Decision robustness across tested assumptions")

save_plot(fig, "04_decision_robustness")


# Figure 5: nominal adaptive throttling.

adaptive = nominal[nominal["policy"] == "T3"]

fig, ax = plt.subplots(figsize=(9, 5))

ax.bar(
    adaptive["case"],
    adaptive["power_W"],
    color=adaptive["cooling"].map(COLORS)
)

ax.axhline(
    260, color="#555555", linestyle="--",
    label="Full power"
)

ax.set_ylabel("Thermally feasible power (W)")
ax.set_title("Adaptive throttling under nominal conditions")
ax.legend()

save_plot(fig, "05_adaptive_throttling")


# Figure 6: common-scale thermal heatmaps.

def read_layers(path):

    layers = {}

    for line in path.read_text().splitlines():

        if line.startswith("Layer "):
            layer = int(line.split()[1].rstrip(":"))
            layers[layer] = []

        elif line.strip():
            index, temp = line.split()
            layers[layer].append(float(temp) - 273.15)

    return {
        k: np.array(v).reshape(64, 64)
        for k, v in layers.items()
    }


map_cases = [
    "C1-P1-T1",
    "C1-P3-T1",
    "C2-P3-T3"
]

maps = []

for case in map_cases:

    row = nominal[nominal["case"] == case].iloc[0]

    layers = read_layers(
        THERMAL / row["raw_run"] / "grid.steady"
    )

    active = [1, 3] if case.startswith("C1") else [3, 5]

    maps.append([
        layers[layer] for layer in active
    ])

vmin = min(arr.min() for pair in maps for arr in pair)
vmax = max(arr.max() for pair in maps for arr in pair)

fig, axes = plt.subplots(
    2, 3, figsize=(12, 7),
    constrained_layout=True
)

for j, case in enumerate(map_cases):

    for i in range(2):

        image = axes[i, j].imshow(
            maps[j][i],
            cmap="inferno",
            vmin=vmin,
            vmax=vmax,
            extent=[0, 20.8, 0, 20.8],
            origin="upper"
        )

        axes[i, j].set_title(
            case + "\n" + ["Lower tier", "Upper tier"][i]
        )

        axes[i, j].set_xlabel("x (mm)")
        axes[i, j].set_ylabel("y (mm)")

fig.colorbar(
    image, ax=axes.ravel().tolist(),
    label="Temperature (C)", shrink=0.8
)

for extension in ("png", "pdf"):

    fig.savefig(
        FIG / f"06_thermal_heatmaps.{extension}",
        dpi=300, bbox_inches="tight"
    )

plt.close(fig)

print("\nPHASE 7 DECISION ANALYSIS COMPLETE")
print("Results:", OUT)
print("Figures:", FIG)
