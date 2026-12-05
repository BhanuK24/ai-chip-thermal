"""Phase 4 variants and Phase 5 sweep using directional thermal models."""

import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

from run_phase3_baseline import (
    ROOT,
    DEFAULT_HOTSPOT,
    load_design,
    run_case,
)

from run_phase3_microchannel import run as run_c2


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
        default=ROOT / "results/phase4_matrix",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
    )

    args = parser.parse_args()

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)

    binary = args.hotspot.expanduser().resolve()

    cfg, params, _ = load_design("P1")

    grid = cfg["grid_cells_per_side_candidate"]
    limit = cfg["temperature_limit_C"]
    full = cfg["total_power_W"]
    fixed = cfg["fixed_power_fraction"]
    exponent = cfg["performance_exponent"]

    cap = cfg["fixed_power_cap_total_fraction"]
    minimum = cfg["t3_minimum_total_power_fraction"]
    tolerance = cfg["t3_search_tolerance"]

    assert grid == 64
    assert fixed < minimum <= cap < 1

    # Generate all 18 research case identifiers.

    specs = list(itertools.product(
        cfg["cooling"],
        cfg["placements"],
        cfg["throttling"],
    ))

    assert len(specs) == len(set(specs)) == 18

    with (out / "case_manifest.csv").open(
        "w", newline=""
    ) as f:

        writer = csv.writer(f)

        writer.writerow([
            "case",
            "cooling",
            "placement",
            "policy",
        ])

        writer.writerows([
            ("-".join(s), *s) for s in specs
        ])

    # Record the configuration and executable identity.

    (out / "provenance.json").write_text(
        json.dumps({
            "config": cfg,
            "parameters": params,
            "hotspot_sha256": hashlib.sha256(
                binary.read_bytes()
            ).hexdigest(),
            "validation_status":
                "directional fallback; Gate 2 not passed",
        }, indent=2)
    )

    results = []

    for cooling, placement in itertools.product(
        cfg["cooling"],
        cfg["placements"],
    ):

        if args.dry_run and placement != "P1":
            continue

        cache = {}

        print(
            f"\nProcessing {cooling}-{placement}",
            flush=True,
        )

        def evaluate(scale):

            # Reuse identical operating points.

            if scale in cache:
                return cache[scale]

            name = (
                f"{cooling}-{placement}-s{scale:.8f}"
            )

            folder = out / name

            if cooling == "C1":

                design, p, tiers = load_design(placement)

                r, _ = run_case(
                    binary,
                    out,
                    design,
                    p,
                    tiers,
                    name,
                    grid,
                    scale=scale,
                )

            else:

                r = run_c2(
                    binary,
                    folder,
                    placement,
                    scale,
                )

                if (
                    not math.isfinite(r["energy_error_pct"])
                    or r["energy_error_pct"] > 1
                ):
                    raise ValueError(
                        f"C2 energy balance failed: {name}"
                    )

            # Independently extract raw grid temperatures.

            layers = {}

            for line in (
                folder / "grid.steady"
            ).read_text().splitlines():

                if line.startswith("Layer "):

                    cells = layers.setdefault(
                        int(line.split()[1].rstrip(":")),
                        [],
                    )

                elif line.strip():

                    idx, temp = line.split()

                    assert int(idx) == len(cells)

                    cells.append(float(temp) - 273.15)

            assert all(
                len(c) == grid**2
                and all(map(math.isfinite, c))
                for c in layers.values()
            )

            # Identify the powered silicon layers.

            active = (
                (1, 3) if cooling == "C1"
                else (3, 5)
            )

            peak, tier, idx = max(
                (t, tier, i)
                for layer, tier in zip(
                    active, ("lower", "upper")
                )
                for i, t in enumerate(layers[layer])
            )

            assert abs(peak - r["peak_C"]) <= 0.011

            row, col = divmod(idx, grid)

            # Screen maximum fluid temperature, rather
            # than relying only on mean outlet temperature.

            fluid_max = None

            if cooling == "C2":

                with (folder / "channels.csv").open() as f:
                    geom = list(csv.reader(f))

                fluid_max = max(
                    layers[1][i * grid + j]
                    for i in range(grid)
                    for j in range(grid)
                    if int(geom[i][j]) in (1, 2, 3)
                )

            result = dict(
                power_scale=scale,
                power_W=full * scale,
                peak_C=round(peak, 2),
                peak_tier=tier,

                peak_x_mm=(
                    (col + 0.5)
                    * cfg["footprint_mm"] / grid
                ),

                peak_y_mm=(
                    (grid - row - 0.5)
                    * cfg["footprint_mm"] / grid
                ),

                gate_pass=round(peak, 2) <= limit,

                margin_C=round(limit - peak, 2),

                performance_pct=(
                    100
                    * ((scale-fixed)/(1-fixed))
                    ** (1/exponent)
                ),

                relative_cost=float(
                    params[
                        "cold_plate_cost"
                        if cooling == "C1"
                        else "microchannel_cost"
                    ]
                ),

                fluid_max_C=(
                    round(fluid_max, 2)
                    if fluid_max is not None
                    else "NA"
                ),

                coolant_screen=(
                    "NA" if fluid_max is None
                    else "at_or_above_100C"
                    if fluid_max >= 100
                    else "below_100C_pressure_unverified"
                ),

                raw_run=name,
            )

            cache[scale] = result

            return result

        # T1: full nominal power.

        t1 = evaluate(1.0)

        # Reproduce the two frozen P1 baselines.

        if placement == "P1":

            expected = (
                61.05 if cooling == "C1"
                else 123.40
            )

            assert (
                abs(t1["peak_C"] - expected) <= 0.02
            ), (cooling, t1)

        t2 = None
        t3 = None

        if not args.dry_run:

            # T2: approved fixed total-power cap.

            t2 = evaluate(cap)

            # T3: find the highest tested feasible cap.

            if t1["gate_pass"]:

                t3 = t1

            else:

                low = minimum
                high = 1.0

                t3 = evaluate(low)

                if t3["gate_pass"]:

                    while high - low > tolerance:

                        mid = (low + high) / 2

                        trial = evaluate(mid)

                        if trial["gate_pass"]:

                            low = mid
                            t3 = trial

                        else:

                            high = mid

            # Check monotonic temperature response.

            ordered = sorted(cache.items())

            assert all(
                a["peak_C"] <= b["peak_C"] + 0.02
                for (_, a), (_, b)
                in zip(ordered, ordered[1:])
            )

        # Collect the final policy results.

        for policy, r in [
            ("T1", t1),
            ("T2", t2),
            ("T3", t3),
        ]:

            if r is None:
                continue

            results.append(dict(
                case=f"{cooling}-{placement}-{policy}",
                cooling=cooling,
                placement=placement,
                policy=policy,
                **r,
            ))

        # Preserve every unique throttling trial.

        with (out / "trials.jsonl").open("a") as f:

            for trial in cache.values():

                f.write(
                    json.dumps(dict(
                        cooling=cooling,
                        placement=placement,
                        **trial,
                    )) + "\n"
                )

        # Update the CSV after each cooling-placement pair.

        with (out / "results.csv").open(
            "w", newline=""
        ) as f:

            writer = csv.DictWriter(
                f,
                fieldnames=results[0].keys(),
            )

            writer.writeheader()
            writer.writerows(results)

    # Confirm matrix completeness.

    assert len(results) == (
        2 if args.dry_run else 18
    )

    assert len({
        r["case"] for r in results
    }) == len(results)

    (out / "results.json").write_text(
        json.dumps(results, indent=2) + "\n"
    )

    print(
        f"\nCompleted {len(results)} cases; "
        f"outputs: {out}"
    )


if __name__ == "__main__":
    main()

