# Architecture–Cooling Co-Design for 3D-Stacked AI Accelerators

INTEREGR 397 research project. Compare 2 cooling methods × 3 placements × 3 throttling policies (18 primary cases). Phase 1 functional testing complete; accelerator selection and scientific validation pending.

## Repository layout

- `data/`: sourced parameters and provenance
- `models/`: floorplans and layer stacks
- `configs/`: simulation configurations
- `runs/`: archived inputs and raw outputs (examples 1, 4, 5)
- `results/`, `figures/`: processed outputs and plots
- `scripts/`: execution and analysis scripts
- `docs/`: commitments, logs, environment and reports

## Reproduce the environment

Ubuntu/WSL; see `docs/software_environment.txt` for exact versions.

```bash
sudo apt install build-essential git make python3 python3-venv libblas-dev libsuperlu-dev
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p ~/research/tools
git clone https://github.com/uvahotspot/HotSpot.git ~/research/tools/HotSpot
cd ~/research/tools/HotSpot
git checkout f18831e48cef5d62580585cca0d7fab6c71bc3cc
make clean
make SUPERLU=1
```

Run each bundled example from its original directory (`examples/example1`, `examples/example4`, `examples/example5`) using `bash run.sh`. These scripts overwrite their original output files. Archived scripts retain upstream relative executable paths and are not directly runnable from `runs/`. Preserve archived results. Native microchannel mode requires `-model_type grid -detailed_3D on -use_microchannels 1`.

## Method and status

Proposed: HotSpot detailed 3D grid, effective cold-plate boundary and native microchannel layer; steady-state active-layer maxima and external power control. 3D-ICE is a fallback. No physical validation or final accelerator parameters established yet. See decision log and completion report. Review upstream license for copied examples; retain the upstream license in `runs/HotSpot_LICENSE`.

## Part 1 completion

Part 1 research is complete under the documented
directional validation fallback.

Final research documentation:

- [Completion report](docs/Part1_Completion_Report.md)
- [Final recommendation](docs/phase9_final_recommendation.md)
- [Research commitment audit](docs/phase9_commitment_audit.md)
- [Master research summary](docs/phase9_master_research_summary.md)
- [Researcher approval](docs/phase9_researcher_approval.md)
- [Final audit](results/phase9_final/final_audit.json)

The original experimental validation target was
not fully achieved. Results should be interpreted
as directional engineering comparisons.

