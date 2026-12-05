"""Phase 7 one-at-a-time physical sensitivity analysis."""

import csv
import hashlib
import itertools
import json
import math
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BINARY = Path.home() / "research/tools/HotSpot/hotspot"
SOURCE = ROOT / "results/phase4_matrix"
OUT = ROOT / "results/phase7_thermal"

CONFIG = json.loads(
    (ROOT / "configs/phase2_research_config.json").read_text()
)

FULL = CONFIG["total_power_W"]
GRID = CONFIG["grid_cells_per_side_candidate"]
CAP = CONFIG["fixed_power_cap_total_fraction"]
MINIMUM = CONFIG["t3_minimum_total_power_fraction"]
TOL = CONFIG["t3_search_tolerance"]
FIXED = CONFIG["fixed_power_fraction"]
EXPONENT = CONFIG["performance_exponent"]

SCENARIOS = {
    "S00_nominal": {},
    "S01_coldplate_low_R": {"R": 0.025},
    "S02_coldplate_high_R": {"R": 0.100},
    "S03_pressure_30kPa": {"pressure": 30000},
    "S04_pressure_40kPa": {"pressure": 40000},
    "S05_low_htc": {"htc": 10000},
    "S06_high_htc": {"htc": 30000},
    "S07_coolant_35C": {"temperature": 35},
    "S08_coolant_45C": {"temperature": 45},
    "S09_reverse_flow": {"reverse": True},
    "S10_limit_90C": {"limit": 90},
}

CACHE = {}
TRIALS = []
RESULTS = []


def write_csv(path, rows):
    if not rows:
        return

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)


def read_grid(path):
    layers = {}

    for line in path.read_text().splitlines():
        if line.startswith("Layer "):
            layer = int(line.split()[1].rstrip(":"))
            cells = layers.setdefault(layer, [])

        elif line.strip():
            index, temp = line.split()

            assert int(index) == len(cells)

            cells.append(float(temp) - 273.15)

    assert layers

    for values in layers.values():
        assert len(values) == GRID ** 2
        assert all(math.isfinite(t) for t in values)

    return layers


def evaluate(cooling, placement, scale, scenario):

    temperature = scenario.get("temperature", 25)

    changes = {
        "-ambient": temperature + 273.15
    }

    reverse = False

    if cooling == "C1":
        changes["-r_convec"] = scenario.get("R", 0.05)

    else:
        changes.update({
            "-pumping_pressure": scenario.get(
                "pressure", 20000
            ),
            "-htc": scenario.get("htc", 19626),
            "-inlet_temperature": temperature + 273.15,
        })

        reverse = scenario.get("reverse", False)

    settings_key = json.dumps(
        [cooling, placement, changes, reverse],
        sort_keys=True
    )

    key = (settings_key, scale)

    if key in CACHE:
        return CACHE[key]

    digest = hashlib.sha256(
        settings_key.encode()
    ).hexdigest()[:12]

    name = (
        f"{cooling}-{placement}-{digest}"
        f"-s{scale:.8f}"
    )

    template = SOURCE / (
        f"{cooling}-{placement}-s1.00000000"
    )

    folder = OUT / "raw" / name
    folder.mkdir(parents=True, exist_ok=True)

    config = {}

    for line in (template / "hotspot.config").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            k, v = line.split(maxsplit=1)
            config[k] = v

    for k, v in changes.items():
        assert k in config, f"Missing setting: {k}"
        config[k] = str(v)

    (folder / "hotspot.config").write_text(
        "".join(f"{k} {v}\n" for k, v in config.items())
    )

    # Copy the original geometry, not old simulation outputs.
    for path in template.iterdir():
        if (
            path.is_file()
            and path.suffix in (".flp", ".lcf")
            and path.name != "channels.flp"
        ):
            shutil.copy2(path, folder / path.name)

    power_lines = (
        template / "power.ptrace"
    ).read_text().splitlines()

    assert len(power_lines) == 2

    powers = [
        float(v) * scale
        for v in power_lines[1].split()
    ]

    assert abs(sum(powers) - FULL * scale) < 0.001

    (folder / "power.ptrace").write_text(
        power_lines[0] + "\n"
        + " ".join(f"{v:.10g}" for v in powers)
        + "\n"
    )

    geom = None

    if cooling == "C2":
        with (template / "channels.csv").open() as f:
            geom = [
                list(map(int, row))
                for row in csv.reader(f)
            ]

        assert len(geom) == GRID
        assert all(len(row) == GRID for row in geom)

        if reverse:
            geom = [row[::-1] for row in geom]

        with (folder / "channels.csv").open(
            "w", newline=""
        ) as f:
            csv.writer(f).writerows(geom)

    cmd = [
        str(BINARY),
        "-c", "hotspot.config",
        "-p", "power.ptrace",
        "-detailed_3D", "on",
        "-use_microchannels",
        "1" if cooling == "C2" else "0",
        "-d", "resolved.config"
    ]

    (folder / "command.json").write_text(
        json.dumps(cmd, indent=2)
    )

    with (folder / "hotspot.log").open("w") as log:
        subprocess.run(
            cmd,
            cwd=folder,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True
        )

    layers = read_grid(folder / "grid.steady")

    active = (1, 3) if cooling == "C1" else (3, 5)

    peak, tier, index = max(
        (t, tier, i)
        for layer, tier in zip(active, ("lower", "upper"))
        for i, t in enumerate(layers[layer])
    )

    fluid_max = None
    flow = None
    energy_error = None

    if cooling == "C2":

        fluid = layers[1]

        fluid_max = max(
            fluid[i * GRID + j]
            for i in range(GRID)
            for j in range(GRID)
            if geom[i][j] in (1, 2, 3)
        )

        outlets = [
            fluid[i * GRID + j]
            for i in range(GRID)
            for j in range(GRID)
            if geom[i][j] == 3
        ]

        assert len(outlets) == 31

        pressure = float(config["-pumping_pressure"])

        # Hydraulic relation used in Phase 3.
        h = 100e-6
        w = 325e-6
        mu = float(config["-coolant_visc"])
        cv = float(config["-coolant_capac"])

        q = (
            31 * pressure * (1 - 0.63 * h / w)
            * h**3 * w
            / (12 * mu * w * (GRID - 1))
        )

        flow = q * 60e6

        outlet_mean = sum(outlets) / len(outlets)

        heat = cv * q * (outlet_mean - temperature)

        energy_error = (
            100 * abs(heat - FULL * scale)
            / (FULL * scale)
        )

        assert energy_error <= 1, (
            name, energy_error
        )

    result = {
        "cooling": cooling,
        "placement": placement,
        "power_scale": scale,
        "power_W": FULL * scale,
        "peak_C": round(peak, 2),
        "peak_tier": tier,
        "peak_grid_index": index,
        "performance_pct": (
            100 * ((scale - FIXED) / (1 - FIXED))
            ** (1 / EXPONENT)
        ),
        "relative_cost": 1.0 if cooling == "C1" else 1.5,
        "fluid_max_C": (
            round(fluid_max, 2)
            if fluid_max is not None else None
        ),
        "coolant_screen": (
            "NA" if fluid_max is None
            else "at_or_above_100C" if fluid_max >= 100
            else "below_100C_pressure_unverified"
        ),
        "flow_mL_min": flow,
        "energy_error_pct": energy_error,
        "reverse_flow": reverse,
        "raw_run": str(folder.relative_to(OUT)),
    }

    CACHE[key] = result
    TRIALS.append(result)

    return result


def main():

    assert BINARY.is_file()
    assert (SOURCE / "results.csv").is_file()

    OUT.mkdir(parents=True, exist_ok=True)

    with (SOURCE / "results.csv").open() as f:
        nominal = {
            r["case"]: r
            for r in csv.DictReader(f)
        }

    assert len(nominal) == 18

    metadata = {
        "scenarios": SCENARIOS,
        "hotspot_sha256": hashlib.sha256(
            BINARY.read_bytes()
        ).hexdigest(),
        "phase4_results_sha256": hashlib.sha256(
            (SOURCE / "results.csv").read_bytes()
        ).hexdigest(),
        "config": CONFIG,
        "validation_status": "directional fallback",
        "sensitivity_type": "one parameter at a time",
    }

    (OUT / "provenance.json").write_text(
        json.dumps(metadata, indent=2)
    )

    for scenario_id, scenario in SCENARIOS.items():

        limit = scenario.get("limit", 100)

        scenario_rows = []

        print(
            f"\n===== {scenario_id} =====",
            flush=True
        )

        for cooling, placement in itertools.product(
            CONFIG["cooling"], CONFIG["placements"]
        ):

            def run(scale):
                return evaluate(
                    cooling, placement, scale, scenario
                )

            t1 = run(1.0)
            t2 = run(CAP)

            assert t2["peak_C"] <= t1["peak_C"] + 0.02

            # Adaptive throttling is reoptimized
            # for every sensitivity scenario.
            if t1["peak_C"] <= limit:
                t3 = t1

            else:
                low = MINIMUM
                high = 1.0

                t3 = run(low)

                if t3["peak_C"] <= limit:

                    while high - low > TOL:

                        mid = (low + high) / 2

                        trial = run(mid)

                        if trial["peak_C"] <= limit:
                            low = mid
                            t3 = trial
                        else:
                            high = mid

            for policy, result in [
                ("T1", t1), ("T2", t2), ("T3", t3)
            ]:

                case = f"{cooling}-{placement}-{policy}"

                row = {
                    "scenario": scenario_id,
                    "case": case,
                    "policy": policy,
                    "limit_C": limit,
                    "gate_pass": result["peak_C"] <= limit,
                    "margin_C": round(
                        limit - result["peak_C"], 2
                    ),
                    **result,
                }

                # Nominal regression check against Phase 4.
                if scenario_id == "S00_nominal":

                    old = nominal[case]

                    assert abs(
                        row["peak_C"] - float(old["peak_C"])
                    ) <= 0.02, (case, row, old)

                    assert abs(
                        row["power_W"] - float(old["power_W"])
                    ) <= 0.01

                scenario_rows.append(row)

                print(
                    f"{case}: "
                    f"{row['peak_C']:.2f} C | "
                    f"{row['power_W']:.2f} W | "
                    f"{'PASS' if row['gate_pass'] else 'FAIL'}",
                    flush=True
                )

        assert len(scenario_rows) == 18

        RESULTS.extend(scenario_rows)

        write_csv(OUT / "summary.csv", RESULTS)
        write_csv(OUT / "trials.csv", TRIALS)

    assert len(RESULTS) == 198

    assert len({
        (r["scenario"], r["case"])
        for r in RESULTS
    }) == 198

    summary = {
        "scenarios": len(SCENARIOS),
        "result_rows": len(RESULTS),
        "unique_hotspot_runs": len(TRIALS),
        "nominal_regression": "PASS",
        "energy_balance_checks": "PASS",
        "scenario_gate_counts": {
            name: sum(
                r["gate_pass"]
                for r in RESULTS
                if r["scenario"] == name
            )
            for name in SCENARIOS
        },
        "validation_status": (
            "Directional models; numerical checks "
            "do not establish experimental validation."
        ),
    }

    (OUT / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n"
    )

    print("\n===== PHASE 7 THERMAL SUMMARY =====")
    print(json.dumps(summary, indent=2))
    print("PHASE 7 THERMAL SENSITIVITY COMPLETE")


if __name__ == "__main__":
    main()
