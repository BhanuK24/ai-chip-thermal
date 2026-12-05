"""Phase 3 native microchannel model and numerical checks."""

import argparse
import json
import math
import subprocess
from pathlib import Path

from run_phase3_baseline import (
    ROOT,
    DEFAULT_HOTSPOT,
    Block,
    load_design,
    padded_tier,
    read_csv,
    write_inputs,
)


def run(binary, out, placement, scale, pressure_factor=1, reverse=False):

    cfg, p, _ = load_design("P1")

    rows = [
        r for r in read_csv(ROOT / "data/phase2_placements.csv")
        if (r["cooling"], r["placement"]) == ("C2", placement)
    ]

    side = cfg["footprint_mm"]
    tiers = {}

    for tier in ("lower", "upper"):
        tiers[tier] = padded_tier([
            Block(
                r["chiplet"],
                *(float(r[k]) for k in (
                    "x_mm",
                    "y_mm",
                    "width_mm",
                    "height_mm",
                    "power_W",
                ))
            )
            for r in rows if r["tier"] == tier
        ], side, tier)

    assert math.isclose(
        sum(b.watts for bs in tiers.values() for b in bs),
        260,
    )

    # Match the physical channel width to one grid cell.
    n = 64
    width = side / n * 1e-3

    assert math.isclose(
        width,
        float(p["channel_width"]) * 1e-6,
    )

    count = int(p["channel_count"])
    channels = list(range(1, 2 * count, 2))

    # Reuse the existing baseline input generator.
    write_inputs(out, cfg, p, tiers, n, scale, 1)

    # Native HotSpot channel geometry.
    # 0 = silicon
    # 1 = fluid
    # 2 = inlet
    # 3 = outlet
    #
    # Coolant enters from the right and exits from the left.

    geom = [
        [3] + [1] * (n - 2) + [2]
        if i in channels else [0] * n
        for i in range(n)
    ]

    if reverse:
        geom = [row[::-1] for row in geom]

    (out / "channels.csv").write_text(
        "\n".join(
            ",".join(map(str, r)) for r in geom
        ) + "\n"
    )

    # C2 layer stack, bottom to top.
    layers = [
        (
            "interposer.flp",
            False,
            "silicon",
            "interposer_cap_base_each",
        ),
        (
            "channels.csv",
            False,
            "silicon",
            "channel_height",
        ),
        (
            "interposer.flp",
            False,
            "silicon",
            "interposer_cap_base_each",
        ),
        (
            "lower.flp",
            True,
            "silicon",
            "active_silicon_thickness",
        ),
        (
            "bond.flp",
            False,
            "bonding",
            "bonding_thickness",
        ),
        (
            "upper.flp",
            True,
            "silicon",
            "active_silicon_thickness",
        ),
        (
            "tim.flp",
            False,
            "top_TIM",
            "top_TIM_thickness",
        ),
    ]

    (out / "stack.lcf").write_text(
        "\n".join(
            f"{i}\nY\n{'Y' if powered else 'N'}\n"
            f"{p[mat + '_cv']}\n"
            f"{1 / float(p[mat + '_k']):.12g}\n"
            f"{float(p[t]) * 1e-6:.12g}\n"
            f"{file}\n"
            for i, (file, powered, mat, t)
            in enumerate(layers)
        )
    )

    pressure = (
        float(p["pump_supply_pressure"]) * pressure_factor
    )

    inlet = float(p["coolant_inlet"])
    h = float(p["channel_height"]) * 1e-6
    mu = float(p["water_viscosity"])
    cv = float(p["water_cv"])

    settings = dict(
        line.split()
        for line in
        (out / "hotspot.config").read_text().splitlines()
    )

    # Replace the C1 cooling boundary with the C2 model.
    settings.update({
        "-r_convec": p["c2_top_boundary_R"],
        "-pumping_pressure": pressure,
        "-pump_internal_res": 0,
        "-inlet_temperature": inlet + 273.15,
        "-coolant_capac": cv,
        "-coolant_res": 1 / float(p["water_k"]),
        "-coolant_visc": mu,
        "-wall_capac": p["silicon_cv"],
        "-wall_res": 1 / float(p["silicon_k"]),
        "-htc": p["channel_htc"],
    })

    (out / "hotspot.config").write_text(
        "".join(
            f"{k} {v}\n"
            for k, v in settings.items()
        )
    )

    cmd = [
        str(binary),
        "-c", "hotspot.config",
        "-p", "power.ptrace",
        "-detailed_3D", "on",
        "-use_microchannels", "1",
        "-d", "resolved.config",
    ]

    (out / "command.json").write_text(
        json.dumps(cmd, indent=2)
    )

    print(f"\nRunning {out.name}...", flush=True)

    with (out / "hotspot.log").open("w") as log:
        subprocess.run(
            cmd,
            cwd=out,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )

    # Extract steady-state grid temperatures.
    grids = {}

    for line in (out / "grid.steady").read_text().splitlines():

        if line.startswith("Layer "):
            cells = grids.setdefault(
                int(line.split()[1].rstrip(":")), []
            )

        elif line.strip():
            idx, temp = line.split()

            assert int(idx) == len(cells)

            cells.append(float(temp) - 273.15)

    assert set(grids) == set(range(9))

    assert all(
        len(c) == n * n
        and all(math.isfinite(t) for t in c)
        for c in grids.values()
    )

    # Analytic flow estimate using the same rectangular
    # channel conductance equation as HotSpot.
    # Each isolated channel has 63 hydraulic links.

    q = (
        count * pressure
        * (1 - 0.63 * h / width)
        * h**3 * width
        / (12 * mu * width * (n - 1))
    )

    # Inlet is at the right, outlet is at the left.
    outlet = sum(
        grids[1][i * n]
        for i in channels
    ) / count

    incoming = sum(
        grids[1][i * n + n - 1]
        for i in channels
    ) / count

    peak, tier = max(
        (max(grids[i]), t)
        for i, t in [
            (3, "lower"),
            (5, "upper"),
        ]
    )

    if reverse:
        outlet, incoming = incoming, outlet

    # Coolant heat removal estimate.
    heat = cv * q * (outlet - inlet)

    result = dict(
        run=out.name,
        flow_direction=("left_to_right" if reverse else "right_to_left"),
        placement=placement,
        power_W=260 * scale,
        pressure_Pa=pressure,
        peak_C=round(peak, 3),
        peak_tier=tier,
        flow_mL_min=q * 60e6,
        fluid_inlet_cell_C=incoming,
        fluid_outlet_cell_C=outlet,
        estimated_advective_heat_W=heat,
        energy_error_pct=(
            100 * abs(heat - 260 * scale) / (260 * scale)
            if scale else None
        ),
        temperature_gate_pass=(
            peak <= cfg["temperature_limit_C"]
        ),
    )

    print(json.dumps(result, indent=2), flush=True)

    return result


def main():

    ap = argparse.ArgumentParser()

    ap.add_argument(
        "--hotspot",
        type=Path,
        default=DEFAULT_HOTSPOT,
    )

    ap.add_argument(
        "--out",
        type=Path,
        default=ROOT / "results/phase3_microchannel",
    )

    a = ap.parse_args()

    a.out.mkdir(parents=True, exist_ok=False)

    binary = a.hotspot.expanduser().resolve()

    cases = [
        run(binary, a.out / name, placement, scale, factor)
        for name, placement, scale, factor in [
            ("nominal", "P1", 1, 1),
            ("zero", "P1", 0, 1),
            ("half", "P1", 0.5, 1),
            ("double_pressure", "P1", 1, 2),
            ("near", "P3", 1, 1),
        ]
    ]

    nominal, zero, half, high_pressure, near = cases

    inlet = 25.0

    checks = {
        "zero_power_at_coolant": (
            abs(zero["peak_C"] - inlet) <= 0.05
        ),
        "linear_power_rise": (
            abs(
                (nominal["peak_C"] - inlet)
                - 2 * (half["peak_C"] - inlet)
            ) <= 0.1
        ),
        "increased_pressure_reduces_peak": (
            high_pressure["peak_C"] < nominal["peak_C"]
        ),
        "coolant_warms_along_flow": (
            nominal["fluid_outlet_cell_C"]
            > nominal["fluid_inlet_cell_C"]
        ),
        "energy_balance_within_1pct": all(
            r["energy_error_pct"] <= 1
            for r in cases if r["power_W"] > 0
        ),
    }

    summary = {
        "model": "C2 native microchannel",
        "grid": 64,
        "cases": cases,
        "numerical_checks": checks,
        "gate2": "open: independent validation pending",
    }

    (a.out / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n"
    )

    print("\nNumerical checks:")
    print(json.dumps(checks, indent=2))

    print(f"\nSummary: {a.out / 'summary.json'}")


if __name__ == "__main__":
    main()

