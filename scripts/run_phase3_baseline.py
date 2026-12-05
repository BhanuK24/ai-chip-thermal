#!/usr/bin/env python3
"""Generate and run the Phase 3 C1 steady-state baseline and numerical checks."""

import argparse
import csv
import hashlib
import json
import math
import subprocess
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HOTSPOT = Path.home() / "research/tools/HotSpot/hotspot"
KELVIN_OFFSET = 273.15
# HotSpot appends a spreader and a sink. Keep their periphery positive
# while making the sink a thin coupling layer for the lumped plate boundary.
PACKAGE_OVERHANG_MM = 0.010
SINK_LINK_THICKNESS_UM = 10


@dataclass(frozen=True)
class Block:
    name: str
    x: float
    y: float
    width: float
    height: float
    watts: float = 0
    filler: bool = False

    @property
    def right(self):
        return round(self.x + self.width, 9)

    @property
    def top(self):
        return round(self.y + self.height, 9)


def read_csv(path):
    with path.open(newline="") as source:
        return list(csv.DictReader(source))


def padded_tier(blocks, side, tier):
    if len(blocks) != 4 or len({block.name for block in blocks}) != 4:
        raise ValueError(f"{tier} must contain four unique chiplets")
    for block in blocks:
        if not (0 <= block.x < block.right <= side and 0 <= block.y < block.top <= side):
            raise ValueError(f"Invalid footprint for {block.name}")
    for first, second in combinations(blocks, 2):
        if (max(first.x, second.x) < min(first.right, second.right)
                and max(first.y, second.y) < min(first.top, second.top)):
            raise ValueError(f"Overlapping blocks {first.name} and {second.name}")

    xs = sorted({0, side, *(b.x for b in blocks), *(b.right for b in blocks)})
    ys = sorted({0, side, *(b.y for b in blocks), *(b.top for b in blocks)})
    padded = list(blocks)
    for x, right in zip(xs, xs[1:]):
        for y, top in zip(ys, ys[1:]):
            if not any(b.x <= x < b.right and b.y <= y < b.top for b in blocks):
                padded.append(Block(f"{tier}_gap_{len(padded)}", x, y, right - x, top - y,
                                    filler=True))
    if not math.isclose(sum(b.width * b.height for b in padded), side**2):
        raise ValueError(f"{tier} floorplan does not cover the footprint")
    return padded


def load_design(placement):
    config = json.loads((ROOT / "configs/phase2_research_config.json").read_text())
    parameters = {r["parameter"]: r["value"]
                  for r in read_csv(ROOT / "data/phase2_parameters.csv")}
    side = config["footprint_mm"]
    rows = [r for r in read_csv(ROOT / "data/phase2_placements.csv")
            if (r["cooling"], r["placement"]) == ("C1", placement)]
    tiers = {}
    for tier in ("lower", "upper"):
        blocks = [Block(r["chiplet"], *(float(r[key]) for key in
                                        ("x_mm", "y_mm", "width_mm", "height_mm", "power_W")))
                  for r in rows if r["tier"] == tier]
        if any(not math.isfinite(b.watts) or b.watts < 0 for b in blocks):
            raise ValueError(f"Invalid chiplet power in {tier}")
        tiers[tier] = padded_tier(blocks, side, tier)
    blocks = tiers["lower"] + tiers["upper"]
    if (len(rows) != 8 or len({b.name for b in blocks}) != len(blocks)
            or not math.isclose(sum(b.watts for b in blocks), config["total_power_W"])):
        raise ValueError("Chiplet names, count or total power do not match Phase 2")
    if config["secondary_path"]:
        raise ValueError("This baseline requires the approved top-only thermal path")
    return config, parameters, tiers


def write_floorplan(path, blocks, parameters):
    lines = []
    for b in blocks:
        dimensions = (b.width, b.height, b.x, b.y)
        line = b.name + " " + " ".join(f"{value / 1000:.10g}" for value in dimensions)
        if b.filler:
            line += f" {parameters['gap_filler_cv']} {1 / float(parameters['gap_filler_k']):.10g}"
        lines.append(line)
    path.write_text("\n".join(lines) + "\n")


def write_inputs(folder, config, parameters, tiers, grid, scale, tim_scale):
    side = config["footprint_mm"]
    folder.mkdir(parents=True, exist_ok=False)
    for tier, blocks in tiers.items():
        write_floorplan(folder / f"{tier}.flp", blocks, parameters)
    for name in ("interposer", "bond", "tim"):
        write_floorplan(folder / f"{name}.flp", [Block(name, 0, 0, side, side)], parameters)

    # Order is bottom to top. The explicit LCF supplies the top TIM.
    layers = [
        ("interposer", False, "silicon", "interposer_thickness", 1),
        ("lower", True, "silicon", "active_silicon_thickness", 1),
        ("bond", False, "bonding", "bonding_thickness", 1),
        ("upper", True, "silicon", "active_silicon_thickness", 1),
        ("tim", False, "top_TIM", "top_TIM_thickness", tim_scale),
    ]
    lcf = []
    for number, (name, powered, material, thickness, multiplier) in enumerate(layers):
        cv = parameters[f"{material}_cv"]
        resistivity = 1 / float(parameters[f"{material}_k"])
        meters = float(parameters[thickness]) * multiplier * 1e-6
        lcf.append(f"# {name}\n{number}\nY\n{'Y' if powered else 'N'}\n{cv}\n"
                   f"{resistivity:.12g}\n{meters:.12g}\n{name}.flp\n")
    (folder / "stack.lcf").write_text("\n".join(lcf))

    powered_blocks = tiers["lower"] + tiers["upper"]
    (folder / "power.ptrace").write_text(
        " ".join(b.name for b in powered_blocks) + "\n"
        + " ".join(f"{b.watts * scale:.10g}" for b in powered_blocks) + "\n"
    )
    ambient = float(parameters["ambient"]) + KELVIN_OFFSET
    coolant = float(parameters["coolant_inlet"]) + KELVIN_OFFSET
    if ambient != coolant:
        raise ValueError("C1 represents coolant via the ambient node and needs a shared reference")
    settings = {
        "model_type": "grid", "model_secondary": 0,
        "package_model_used": 0, "leakage_used": 0, "dtm_used": 0,
        "grid_rows": grid, "grid_cols": grid, "grid_map_mode": "max",
        "grid_layer_file": "stack.lcf", "grid_steady_file": "grid.steady",
        "steady_file": "blocks.steady", "ambient": ambient,
        "r_convec": parameters["cold_plate_boundary_R"],
        "s_spreader": f"{(side + PACKAGE_OVERHANG_MM) * 1e-3:.10g}",
        "t_spreader": f"{float(parameters['spreader_thickness']) * 1e-6:.10g}",
        "k_spreader": parameters["spreader_k"], "p_spreader": parameters["spreader_cv"],
        "s_sink": f"{(side + 2 * PACKAGE_OVERHANG_MM) * 1e-3:.10g}",
        "t_sink": f"{SINK_LINK_THICKNESS_UM * 1e-6:.10g}",
        "k_sink": parameters["spreader_k"], "p_sink": parameters["spreader_cv"],
    }
    (folder / "hotspot.config").write_text("".join(f"-{key} {val}\n" for key, val in settings.items()))


def read_grids(path, grid):
    layers = {}
    with path.open() as raw:
        for line in raw:
            if line.startswith("Layer "):
                number = int(line.split()[1].rstrip(":"))
                if number in layers:
                    raise ValueError(f"Duplicate layer {number} in {path}")
                layers[number] = []
                continue
            if not line.strip():
                continue
            index, kelvin = line.split()
            value = float(kelvin)
            if int(index) != len(layers[number]) or not math.isfinite(value):
                raise ValueError(f"Invalid grid cell in {path}: {line.strip()}")
            layers[number].append(value)
    if set(layers) != set(range(7)) or any(len(cells) != grid**2 for cells in layers.values()):
        raise ValueError(f"Expected seven {grid}×{grid} layers in {path}")
    return layers


def run_case(hotspot, out, config, parameters, tiers, name, grid, scale=1, tim_scale=1):
    folder = out / name
    write_inputs(folder, config, parameters, tiers, grid, scale, tim_scale)
    # The pinned build parses these global flags before reading the config file.
    command = [str(hotspot), "-c", "hotspot.config", "-p", "power.ptrace",
               "-detailed_3D", "on", "-use_microchannels", "0", "-d", "resolved.config"]
    (folder / "command.json").write_text(json.dumps(command, indent=2) + "\n")
    with (folder / "hotspot.log").open("w") as log:
        result = subprocess.run(command, cwd=folder, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        raise SystemExit(f"HotSpot exited {result.returncode} for {name}. See {folder / 'hotspot.log'}.")
    resolved = dict(line.split() for line in (folder / "resolved.config").read_text().splitlines()
                    if line.strip())
    if resolved.get("-detailed_3D") != "on" or resolved.get("-use_microchannels") != "0":
        raise ValueError(f"Incorrect C1 solver settings in {folder}")
    layers = read_grids(folder / "grid.steady", grid)
    active = {"lower": layers[1], "upper": layers[3]}
    kelvin, tier, index = max((temp, tier, i) for tier, cells in active.items()
                              for i, temp in enumerate(cells))
    row, col = divmod(index, grid)
    cell_mm = config["footprint_mm"] / grid
    rise = kelvin - KELVIN_OFFSET - float(parameters["coolant_inlet"])
    summary = {
        "run": name, "grid": grid, "power_W": config["total_power_W"] * scale,
        "peak_C": round(kelvin - KELVIN_OFFSET, 2), "rise_K": round(rise, 2),
        "peak_tier": tier, "peak_row": row, "peak_col": col,
        "peak_x_mm": round((col + 0.5) * cell_mm, 6),
        "peak_y_mm": round((grid - row - 0.5) * cell_mm, 6),
    }
    print(f"{name}: {summary['peak_C']:.2f} °C, {summary['rise_K']:.2f} K rise ({tier})",
          flush=True)
    return summary, active


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hotspot", type=Path, default=DEFAULT_HOTSPOT)
    parser.add_argument("--out", type=Path, default=ROOT / "results/phase3_baseline")
    parser.add_argument("--suite", action="store_true", help="Run convergence and numerical checks")
    parser.add_argument("--grids", type=int, nargs=3, metavar="N",
                        help="Override the three refinement grids in --suite mode")
    args = parser.parse_args()
    if args.grids and (not args.suite or args.grids != sorted(set(args.grids))
                       or any(n < 2 or n & (n - 1) for n in args.grids)):
        parser.error("--grids requires --suite and three increasing powers of two")
    if args.out.exists() or not args.hotspot.expanduser().is_file():
        parser.error("Use a fresh --out path and an existing --hotspot binary")
    config, parameters, baseline = load_design("P1")
    hotspot = args.hotspot.expanduser().resolve()
    resolutions = [config["grid_cells_per_side_candidate"]]
    if args.suite:
        resolutions = args.grids or config["grid_refinement_candidates"]
    summaries = []
    runs = {}
    for grid in resolutions:
        summary, active = run_case(hotspot, args.out, config, parameters, baseline,
                                   f"C1-P1-T1-{grid}", grid)
        summaries.append(summary)
        runs[grid] = active
    finest = summaries[-1]
    for summary in summaries:
        summary["relative_rise_vs_finest_pct"] = round(
            abs(summary["rise_K"] - finest["rise_K"]) / abs(finest["rise_K"]) * 100, 5
        ) if args.suite and finest["rise_K"] else None
    selected = next((r["grid"] for r in summaries
                     if args.suite and r["grid"] != finest["grid"]
                     and r["relative_rise_vs_finest_pct"] is not None
                     and r["relative_rise_vs_finest_pct"] < 1), None)
    width = config["footprint_mm"] * 1e-3
    # One-dimensional, full-footprint estimate across the main top heat path.
    resistances = sum(float(parameters[thickness]) * 1e-6 / (float(parameters[k]) * width**2)
                      for thickness, k in (("active_silicon_thickness", "silicon_k"),
                                           ("bonding_thickness", "bonding_k"),
                                           ("top_TIM_thickness", "top_TIM_k"),
                                           ("spreader_thickness", "spreader_k")))
    hand_rise = config["total_power_W"] * (float(parameters["cold_plate_boundary_R"]) + resistances)
    checks = {
        "above_coolant": finest["rise_K"] > 0,
        "hand_estimate_factor_two": 0.5 <= finest["rise_K"] / hand_rise <= 2,
    }
    if args.suite:
        grid = selected or finest["grid"]
        base = next(r for r in summaries if r["grid"] == grid)
        ambient = float(parameters["ambient"]) + KELVIN_OFFSET
        zero, zero_grid = run_case(hotspot, args.out, config, parameters, baseline,
                                   "zero-power", grid, scale=0)
        double, _ = run_case(hotspot, args.out, config, parameters, baseline,
                             "double-power", grid, scale=2)
        thick, _ = run_case(hotspot, args.out, config, parameters, baseline,
                            "double-top-tim", grid, tim_scale=2)
        _, _, p3 = load_design("P3")
        reversed_p3 = {"lower": p3["upper"], "upper": p3["lower"]}
        near, _ = run_case(hotspot, args.out, config, parameters, p3, "hot-tier-near", grid)
        far, _ = run_case(hotspot, args.out, config, parameters, reversed_p3, "hot-tier-far", grid)
        summaries.extend((zero, double, thick, near, far))
        symmetry_error = max(abs(cells[r * grid + c] - cells[(grid - 1 - r) * grid + c])
                             for cells in runs[grid].values()
                             for r in range(grid // 2) for c in range(grid))
        checks.update({
            "grid_convergence": selected is not None,
            "zero_power_at_coolant": max(abs(temp - ambient) for cells in zero_grid.values()
                                         for temp in cells) <= 0.05,
            "linear_power_rise": abs(double["rise_K"] - 2 * base["rise_K"]) <= 0.05,
            "P1_y_mirror_symmetry": symmetry_error <= 0.05,
            "thicker_top_TIM_raises_peak": thick["peak_C"] > base["peak_C"],
            "hot_tier_farther_from_C1_raises_peak": far["peak_C"] > near["peak_C"],
        })
    summary = {
        "case": "C1-P1-T1", "selected_grid": selected, "hand_rise_K": round(hand_rise, 3),
        "temperature_limit_C": config["temperature_limit_C"],
        "hotspot_sha256": hashlib.sha256(hotspot.read_bytes()).hexdigest(),
        "gate2": "open: independent validation pending", "checks": checks, "runs": summaries,
    }
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(checks, indent=2))
    print(f"Summary: {args.out / 'summary.json'}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
