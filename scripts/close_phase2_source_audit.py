#!/usr/bin/env python3
'''Record the researcher's explicit 2026-12-03 confirmation of all eight source groups.
Run from the root of the existing Phase 2 repository. Standard library only.
Does not change model inputs, claim experimental validation, or mark design-only
assumptions as published facts. Refuses to alter CSVs with changed reviewed content.
'''
import csv
import hashlib
import io
import json
from pathlib import Path

ROOT = Path.cwd()
DATE = '2026-12-03'
EXPECTED = {'phase2_parameters.csv': '74e1940a1fc212653f5f9fe8d2ec39da890468ab81f816be3cc805dbe00e61b8', 'phase2_source_verification_queue.csv': '5561b83da297dbf7c501445440103c783ad8a1a657feb7abc9eb21c3cba0df56', 'phase2_validation_benchmark.csv': '3b9207f5bbeaaceb32ff97b03073358ef809e81347c0a0bada3e194ce0b0affe', 'phase2_validation_targets.csv': 'd982d68965bf7516a7492c66c5b0f8f24402d1723ca976e4a397bfad27cf28dd'}
GROUPS = {'HAN','MFIT','HS','HS4','NU','AMD','BOYD','STL','IBM'}

def load_csv(name):
    path = ROOT / 'data' / name
    with path.open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        return path, reader.fieldnames, rows

def fingerprint(rows):
    clean = [{k:v for k,v in r.items() if k!='verified_by_researcher'} for r in rows]
    return hashlib.sha256(json.dumps(clean,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def encode_csv(fields, rows):
    out = io.StringIO(newline='')
    writer = csv.DictWriter(out, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()

# Prepare all changes and verify the reviewed inputs before writing anything.
updates = {}
loaded = {}
for name, expected in EXPECTED.items():
    path, fields, rows = load_csv(name)
    if fingerprint(rows) != expected:
        raise SystemExit(f'STOP: reviewed content differs in {path}; no files changed. Ask for a revised audit script.')
    loaded[name] = (path, fields, rows)

for name, (path, fields, rows) in loaded.items():
    for row in rows:
        eligible = (name == 'phase2_validation_targets.csv' or row.get('source_id') in GROUPS)
        if eligible:
            row['verified_by_researcher'] = 'yes'
    updates[path] = encode_csv(fields, rows)

p = loaded['phase2_parameters.csv'][2]
q = loaded['phase2_source_verification_queue.csv'][2]
b = loaded['phase2_validation_benchmark.csv'][2]
t = loaded['phase2_validation_targets.csv'][2]
count = lambda rows: sum(r['verified_by_researcher']=='yes' for r in rows)
assert (count(p), len(p), count(q), len(q), count(b), count(t)) == (35,53,64,64,25,4)
assert all(r['verified_by_researcher']=='no' for r in p if r['source_id']=='DESIGN')

path, fields, rows = load_csv('phase2_sources.csv')
for row in rows:
    if row['id'] in GROUPS:
        row['researcher_status'] = f'Source values / stated antecedents checked by researcher {DATE}; applicability and validation separate'
    elif row['id']=='DESIGN':
        row['researcher_status'] = f'Engineering assumptions approved {DATE}; not published values'
# CP is an optional independent cold-plate candidate, not in this audit.
updates[path] = encode_csv(fields, rows)

path = ROOT/'configs'/'phase2_research_config.json'
cfg = json.loads(path.read_text(encoding='utf-8'))
if cfg.get('gate1_geometry_power')!='pass' or cfg.get('gate2')!='open':
    raise SystemExit('STOP: gate state differs from Phase 2 handoff; no files changed.')
cfg.update(status='phase2_complete_source_audit_closed', researcher_verified_parameter_values=True,
           source_audit_date=DATE, source_audit_records_verified=64,
           source_audit_records_total=64, source_audit_scope='Source values, antecedents and derivations confirmed; design-only assumptions not published; optional CP source excluded')
updates[path] = json.dumps(cfg,indent=2)+'\n'

# Update the checker so its displayed status reflects the actual records.
path = ROOT/'scripts'/'check_phase2_review.py'
s = path.read_text(encoding='utf-8')
old = "print('Gate 1 geometry/power: PASS (approved representative design). Assumptions approved; individual source audit OPEN. Gate 2 OPEN.')"
new = '''queue=read('phase2_source_verification_queue.csv')
verified=sum(r['verified_by_researcher']=='yes' for r in queue)
closed=(len(queue)==64 and verified==64
        and all(r['verified_by_researcher']=='yes' for r in rows if r['source_id']!='DESIGN')
        and all(r['verified_by_researcher']=='yes' for r in bench+targets)
        and cfg.get('researcher_verified_parameter_values') is True)
print(f'Source audit queue: {verified}/{len(queue)} confirmed by researcher.')
print('Gate 1 geometry/power: PASS (approved representative design). Assumptions approved; individual source audit '+('CLOSED' if closed else 'OPEN')+'. Gate 2 OPEN.')
if cfg.get('status')=='phase2_complete_source_audit_closed' and not closed:
    raise SystemExit('ERROR: audit closure status inconsistent with records.')'''
if old in s:
    s=s.replace(old,new,1)
elif new not in s:
    raise SystemExit('STOP: checker differs from expected version; no files changed.')
updates[path]=s

path = ROOT/'docs'/'phase2_review_readme.md'
s=path.read_text(encoding='utf-8')
old='All previously proposed design assumptions approved. Gate 1 geometry/power passes for the representative design; individual source verification is still outstanding (see `data/phase2_source_verification_queue.csv`). Approval is not a source audit. Mark `verified_by_researcher=yes` only after checking the exact value, unit, location and scope. The queue is a convenience list; update the source records in the primary CSVs as well. The IBM candidate benchmark has been extracted, but no actual simulation or independent validation has been run. Phase 2 design handoff ready; final source audit remains open. Gate 2 open.'
new='All previously proposed design assumptions approved. Gate 1 geometry/power passes for the representative design. On 2026-12-03 the researcher separately confirmed all eight source groups with no discrepancies reported. The 64 queue entries are confirmed; the 35 source-linked primary records, 25 IBM setup/model records and four approximate graph readings are updated. The 18 design-only primary records retain their non-published classification. A yes flag on adapted/derived/assumption records confirms the source antecedent and stated derivation, not a published measurement of the target design. The optional cold-plate experimental source CP is outside this audit. Phase 2 source audit closed. The IBM benchmark remains a candidate; no actual validation simulation has been run. Gate 2 open.'
if old in s: s=s.replace(old,new,1)
elif new not in s: raise SystemExit('STOP: readme differs from expected version; no files changed.')
updates[path]=s

path = ROOT/'docs'/'phase2_decision_addendum.md'
s=path.read_text(encoding='utf-8')
heading='## Source audit closure — 2026-12-03'
if heading not in s:
    s=s.replace('All source checks remain separately tracked.', 'At the time of initial handoff, source checks remained separately tracked; see the dated closure below.')
    s+='\n'+heading+'\n\nThe researcher explicitly confirmed the values in all eight groups: Han et al.; MFIT; HotSpot examples 4 and 5; rectangular-duct heat transfer correlation; AMD temperature threshold; Boyd cold-plate data; STL Partners cost reference; IBM experimental validation paper. No discrepancies or questions were reported.\n\n64/64 queue records confirmed (35 primary source-linked parameters, 25 IBM benchmark records, four approximate graph-derived targets). Pure design records remain engineering assumptions or derived geometry; adapted values are not reclassified as published measurements. Optional cold-plate experimental candidate CP was not audited. Phase 2 closed for the selected design and source set; Gate 1 passed, Gate 2 open. Benchmark reconstruction, independent validation, cold-plate model applicability, grid convergence and physical cooling checks remain Phase 3 work.\n\nAI-use: ChatGPT grouped the audit, prepared and tested a script to record the researcher’s confirmations, and updated the status documentation. The researcher performed the personal checks and reported the results; AI did not claim to conduct them on the researcher’s behalf. No numerical inputs changed and no HotSpot simulation was run for this audit.\n'
updates[path]=s

for path, content in updates.items():
    path.write_text(content,encoding='utf-8',newline='')
print('PASS: Phase 2 source audit recorded — 2026-12-03')
print('Primary source-linked parameters: 35/35; design-only parameters: 18 (not published)')
print('IBM benchmark records: 25/25; approximate graph targets: 4/4')
print('Source verification queue: 64/64 confirmed')
print('No numerical values or model assumptions changed. Gate 2 remains OPEN.')
print('Run: python scripts/check_phase2_review.py')
