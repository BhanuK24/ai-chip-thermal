"""Phase 5 independent numerical and reproducibility checks."""

import csv
import hashlib
import itertools
import json
import math
import random
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/phase4_matrix"
OUTPUT = ROOT / "results/phase5_verification"
OUTPUT.mkdir(parents=True, exist_ok=False)

cfg = json.loads(
    (ROOT / "configs/phase2_research_config.json").read_text()
)

with (SOURCE / "results.csv").open() as f:
    rows = list(csv.DictReader(f))

trials = [
    json.loads(line)
    for line in (SOURCE / "trials.jsonl").read_text().splitlines()
    if line.strip()
]

checks = []


def check(condition, description):
    checks.append({
        "check": description,
        "passed": bool(condition)
    })

    if not condition:
        raise AssertionError(description)

    print("PASS:", description)


def close(a, b, tolerance=0.011):
    return math.isclose(
        float(a), float(b),
        abs_tol=tolerance,
        rel_tol=0
    )


def read_raw_grid(path):
    layers = {}
    current = None

    for line in path.read_text().splitlines():
        if line.startswith("Layer "):
            current = int(line.split()[1].rstrip(":"))
            layers[current] = []

        elif line.strip():
            index, temperature = line.split()
            assert int(index) == len(layers[current])
            layers[current].append(float(temperature))

    return layers


def raw_peak(path, cooling):
    layers = read_raw_grid(path / "grid.steady")
    active = (1, 3) if cooling == "C1" else (3, 5)

    for layer in active:
        assert len(layers[layer]) == 64 * 64
        assert all(math.isfinite(t) for t in layers[layer])

    peak = max(
        max(layers[layer])
        for layer in active
    )

    return peak - 273.15


def raw_power(path):
    lines = [
        line.split()
        for line in (path / "power.ptrace").read_text().splitlines()
        if line.strip()
    ]

    assert len(lines) == 2
    assert len(lines[0]) == len(lines[1])

    return sum(map(float, lines[1]))


expected = {
    f"{c}-{p}-{t}"
    for c, p, t in itertools.product(
        ["C1", "C2"],
        ["P1", "P2", "P3"],
        ["T1", "T2", "T3"]
    )
}

actual = {row["case"] for row in rows}

check(len(rows) == 18, "Exactly 18 result rows")
check(actual == expected, "All expected case IDs present")

limit = cfg["temperature_limit_C"]
full = cfg["total_power_W"]
fixed = cfg["fixed_power_fraction"]
exponent = cfg["performance_exponent"]

for r in rows:
    case = r["case"]
    folder = SOURCE / r["raw_run"]
    scale = float(r["power_scale"])

    peak = raw_peak(folder, r["cooling"])
    power = raw_power(folder)
    perf = 100 * ((scale - fixed) / (1 - fixed)) ** (
        1 / exponent
    )

    check(close(peak, r["peak_C"]),
          f"{case}: independent peak temperature")

    check(close(power, r["power_W"], 0.001),
          f"{case}: raw power trace")

    check(close(power, full * scale, 0.001),
          f"{case}: approved power scaling")

    check(close(perf, r["performance_pct"]),
          f"{case}: performance estimate")

    check(close(limit - peak, r["margin_C"]),
          f"{case}: thermal margin")

    passed = r["gate_pass"].lower() == "true"

    check(passed == (round(peak, 2) <= limit),
          f"{case}: temperature gate")

    if r["policy"] == "T1":
        check(close(scale, 1, 1e-8),
              f"{case}: full-power policy")

    elif r["policy"] == "T2":
        check(
            close(scale,
                  cfg["fixed_power_cap_total_fraction"],
                  1e-8),
            f"{case}: fixed-cap policy"
        )

    elif r["policy"] == "T3":
        group = [
            t for t in trials
            if t["cooling"] == r["cooling"]
            and t["placement"] == r["placement"]
        ]

        feasible = [
            float(t["power_scale"])
            for t in group
            if t["gate_pass"]
        ]

        check(bool(feasible),
              f"{case}: feasible adaptive point exists")

        check(close(scale, max(feasible), 1e-8),
              f"{case}: highest tested feasible power")

        if scale < 1:
            upper = [
                float(t["power_scale"])
                for t in group
                if not t["gate_pass"]
                and float(t["power_scale"]) > scale
            ]

            check(bool(upper) and
                  min(upper) - scale <=
                  cfg["t3_search_tolerance"] + 1e-8,
                  f"{case}: adaptive search tolerance")


for cooling, placement in itertools.product(
    ["C1", "C2"], ["P1", "P2", "P3"]
):
    group = sorted(
        [
            t for t in trials
            if t["cooling"] == cooling
            and t["placement"] == placement
        ],
        key=lambda t: float(t["power_scale"])
    )

    check(
        all(
            float(a["peak_C"]) <= float(b["peak_C"]) + 0.02
            for a, b in zip(group, group[1:])
        ),
        f"{cooling}-{placement}: monotonic thermal trend"
    )


# Reproducible stratified random selection.
rng = random.Random(397)

selected = [
    rng.choice([
        r for r in rows
        if r["cooling"] == "C1"
    ]),
    rng.choice([
        r for r in rows
        if r["cooling"] == "C2"
        and r["policy"] != "T3"
    ]),
    rng.choice([
        r for r in rows
        if r["cooling"] == "C2"
        and r["policy"] == "T3"
    ])
]

reproductions = []

for r in selected:
    case = r["case"]
    original = SOURCE / r["raw_run"]
    destination = OUTPUT / case
    destination.mkdir()

    command = json.loads(
        (original / "command.json").read_text()
    )

    # Copy original inputs only, not calculated temperatures.
    for path in original.iterdir():
        if path.suffix in {
            ".flp", ".lcf", ".config",
            ".ptrace", ".csv"
        } and path.name != "resolved.config":

            (destination / path.name).write_bytes(
                path.read_bytes()
            )

    (destination / "command.json").write_text(
        json.dumps(command, indent=2) + "\n"
    )

    with (destination / "hotspot.log").open("w") as log:
        subprocess.run(
            command,
            cwd=destination,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True
        )

    old_peak = raw_peak(original, r["cooling"])
    new_peak = raw_peak(destination, r["cooling"])

    identical = (
        hashlib.sha256(
            (original / "grid.steady").read_bytes()
        ).hexdigest()
        ==
        hashlib.sha256(
            (destination / "grid.steady").read_bytes()
        ).hexdigest()
    )

    check(close(old_peak, new_peak),
          f"{case}: reproduced peak temperature")

    check(identical,
          f"{case}: identical raw thermal grid")

    reproductions.append({
        "case": case,
        "original_peak_C": round(old_peak, 2),
        "reproduced_peak_C": round(new_peak, 2),
        "difference_C": round(new_peak - old_peak, 6),
        "grid_identical": identical
    })


report = {
    "total_cases": len(rows),
    "checks_passed": sum(c["passed"] for c in checks),
    "checks_failed": sum(not c["passed"] for c in checks),
    "reproduction_seed": 397,
    "reproductions": reproductions,
    "checks": checks,
    "validation_status": (
        "Numerical verification only. "
        "Gate 2 experimental validation not passed; "
        "directional analysis fallback remains in effect."
    )
}

(OUTPUT / "verification_report.json").write_text(
    json.dumps(report, indent=2) + "\n"
)

print("\n===== FINAL VERIFICATION SUMMARY =====")
print("Cases verified:", len(rows))
print("Checks passed:", report["checks_passed"])
print("Checks failed:", report["checks_failed"])
print(json.dumps(reproductions, indent=2))
print("PHASE 5 AUTOMATED VERIFICATION PASSED")
