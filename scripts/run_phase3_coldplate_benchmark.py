"""Approximate Figure 7 cold-plate experiment, separate from accelerator model."""

import argparse
import csv
import json
from pathlib import Path
import subprocess
from run_phase3_baseline import DEFAULT_HOTSPOT, ROOT

# Figure 7 experimental points, visually digitized.
# Format: SKX power (W), sensor B (C), sensor D (C).
CASES = [
    (50, 32.0, 36.4),
    (100, 34.6, 37.5),
    (150, 36.9, 38.8),
    (210, 40.1, 40.0),
]

SIDE = 72.0
GRID = 64
INLET = 29.0

# Approximate die positions in millimeters.
# Format: name, x, y, width, height.
DIES = [
    ("SKX", 13, 20.48, 20.58, 31.04),
    ("FPGA", 40, 28.265, 20.58, 15.47),
]


def simulate(binary, out, name, power, resistance):
    folder = out / name
    folder.mkdir(parents=True)

    xs = sorted({
        0, SIDE,
        *(d[1] for d in DIES),
        *(d[1] + d[3] for d in DIES)
    })

    ys = sorted({
        0, SIDE,
        *(d[2] for d in DIES),
        *(d[2] + d[4] for d in DIES)
    })

    blocks = list(DIES)

    for x, x1 in zip(xs, xs[1:]):
        for y, y1 in zip(ys, ys[1:]):
            if not any(
                d[1] <= x < d[1] + d[3]
                and d[2] <= y < d[2] + d[4]
                for d in DIES
            ):
                blocks.append(
                    (f"gap{len(blocks)}", x, y, x1-x, y1-y)
                )

    def floorplan(path, entries):
        path.write_text("".join(
            f"{n} {w/1000:.12g} {h/1000:.12g} "
            f"{x/1000:.12g} {y/1000:.12g}"
            + (" 1500000 1" if n.startswith("gap") else "")
            + "\n"
            for n, x, y, w, h in entries
        ))

    floorplan(folder / "heaters.flp", blocks)

    floorplan(
        folder / "whole.flp",
        [("whole", 0, 0, SIDE, SIDE)]
    )

    (folder / "power.ptrace").write_text(
        " ".join(b[0] for b in blocks) + "\n"
        + " ".join(
            str(p) for p in [power, 90] + [0]*(len(blocks)-2)
        ) + "\n"
    )

    # Heater face, thermal interface material, copper case.
    (folder / "stack.lcf").write_text(
        "0\nY\nY\n3550000\n0.0025\n0.00015\nheaters.flp\n"
        "1\nY\nN\n4000000\n0.25\n0.00002\nwhole.flp\n"
        "2\nY\nN\n3550000\n0.0025\n0.001\nwhole.flp\n"
    )

    cfg = dict(
        model_type="grid",
        grid_rows=GRID,
        grid_cols=GRID,
        grid_layer_file="stack.lcf",
        grid_steady_file="grid.steady",
        steady_file="blocks.steady",
        ambient=INLET + 273.15,
        model_secondary=0,
        package_model_used=0,
        leakage_used=0,
        r_convec=resistance,
        s_spreader=0.07201,
        t_spreader=0.0035,
        k_spreader=400,
        p_spreader=3550000,
        s_sink=0.07202,
        t_sink=0.00001,
        k_sink=400,
        p_sink=3550000,
    )

    (folder / "hotspot.config").write_text(
        "".join(f"-{k} {v}\n" for k, v in cfg.items())
    )

    cmd = [
        str(binary),
        "-c", "hotspot.config",
        "-p", "power.ptrace",
        "-detailed_3D", "on",
        "-use_microchannels", "0",
    ]

    with (folder / "hotspot.log").open("w") as log:
        subprocess.run(
            cmd,
            cwd=folder,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )

    section = (
        (folder / "grid.steady")
        .read_text()
        .split("Layer 2:\n")[1]
        .split("Layer 3:")[0]
    )

    cells = [
        float(line.split()[1]) - 273.15
        for line in section.splitlines()
        if line.strip()
    ]

    assert len(cells) == GRID * GRID

    return [
        cells[
            (GRID - 1 - int((y+h/2)/SIDE*GRID))*GRID
            + int((x+w/2)/SIDE*GRID)
        ]
        for _, x, y, w, h in DIES
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--hotspot",
        type=Path,
        default=DEFAULT_HOTSPOT,
    )

    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "results/phase3_coldplate_benchmark",
    )

    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)

    binary = args.hotspot.expanduser().resolve()

    # Calibrate a single thermal resistance using the
    # 50 W SKX experiment. Higher loads are held out.
    targets = CASES[0][1:]
    lo, hi = 0.001, 0.15

    print("Calibrating cold-plate thermal resistance...", flush=True)

    for i in range(9):
        r = (lo + hi) / 2

        pred = simulate(
            binary, args.out, f"fit_{i}", 50, r
        )

        if sum(pred) > sum(targets):
            hi = r
        else:
            lo = r

        print(
            f"Calibration iteration {i+1}/9: "
            f"R = {r:.8f} K/W",
            flush=True,
        )

    r = (lo + hi) / 2
    rows = []

    print("\nRunning experimental comparison...", flush=True)

    for power, b, d in CASES:
        pred = simulate(
            binary, args.out, f"case_{power}", power, r
        )

        for sensor, obs, p in zip(("B", "D"), (b, d), pred):
            error = 100 * abs(p - obs) / (obs - INLET)

            rows.append(dict(
                split="calibration" if power == 50 else "holdout",
                skx_W=power,
                fpga_W=90,
                sensor=sensor,
                measured_C=obs,
                predicted_C=round(p, 2),
                rise_error_pct=round(error, 2),
                passes=error <= 10,
            ))

            print(rows[-1], flush=True)

    with (args.out / "comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)

    result = dict(
        calibrated_R_K_W=r,
        holdout_all_within_10pct=all(
            x["passes"]
            for x in rows
            if x["split"] == "holdout"
        ),
        gate2="open: approximate rig, physical applicability and C2 outstanding",
    )

    (args.out / "summary.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )

    print("\nBenchmark summary:")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
