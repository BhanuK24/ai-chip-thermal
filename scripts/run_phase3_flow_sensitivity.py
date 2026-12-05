"""Complete the C2 nominal and reversed flow comparison."""

import json

from run_phase3_microchannel import (
    run,
    ROOT,
    DEFAULT_HOTSPOT,
)

out = ROOT / "results/phase3_flow_sensitivity"

out.mkdir(parents=True, exist_ok=True)

summary_path = out / "summary.json"

if summary_path.exists():
    cases = json.loads(summary_path.read_text())
else:
    cases = []

existing = {r["run"] for r in cases}

for placement in ["P1", "P2", "P3"]:

    for reverse in [False, True]:

        name = (
            f"{placement}_reversed"
            if reverse
            else f"{placement}_nominal"
        )

        if name in existing:
            print(f"Reusing completed case: {name}")
            continue

        result = run(
            DEFAULT_HOTSPOT.resolve(),
            out / name,
            placement,
            1,
            1,
            reverse=reverse,
        )

        cases.append(result)

        summary_path.write_text(
            json.dumps(cases, indent=2) + "\n"
        )

print("\nComplete flow-direction comparison:")
print("=" * 65)

for placement in ["P1", "P2", "P3"]:

    nominal = next(
        r for r in cases
        if r["run"] == f"{placement}_nominal"
    )

    reversed_case = next(
        r for r in cases
        if r["run"] == f"{placement}_reversed"
    )

    difference = (
        reversed_case["peak_C"] - nominal["peak_C"]
    )

    print(
        f"{placement}: "
        f"Nominal={nominal['peak_C']:.2f} C, "
        f"Reversed={reversed_case['peak_C']:.2f} C, "
        f"Change={difference:+.2f} C"
    )
