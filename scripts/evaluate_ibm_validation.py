"""Compare matched sensor-line rise predictions to the candidate experimental readings. Numerical check only."""
import csv, math, sys
from pathlib import Path
if len(sys.argv)!=2: raise SystemExit('Usage: python scripts/evaluate_ibm_validation.py predictions.csv')
root=Path(__file__).resolve().parents[1]
with (root/'data/phase2_validation_targets.csv').open(newline='') as f: refs={r['sensor_id']:r for r in csv.DictReader(f)}
with open(sys.argv[1],newline='') as f: rows=list(csv.DictReader(f))
if len(rows)!=len(refs) or {r['sensor_id'] for r in rows}!=set(refs): raise SystemExit('Exactly one row for each reference sensor is required.')
passed=True
for r in rows:
    ref=refs[r['sensor_id']]; observed=float(ref['reference_rise_K']); predicted=float(r['predicted_rise_K']);
    if not math.isfinite(predicted): raise SystemExit('Nonfinite prediction')
    err=100*abs(predicted-observed)/observed; ok=err<=10; passed &= ok
    print(f"{r['sensor_id']}: ref~{observed:.2f} K, pred={predicted:.2f} K, error={err:.2f}%, {'PASS' if ok else 'FAIL'}")
print('Numerical criterion:', 'PASS' if passed else 'FAIL', '(not scientific validation or Gate 2 approval)')
raise SystemExit(0 if passed else 1)
