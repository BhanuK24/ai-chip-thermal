"""Numerical checks only. Never equate source status with scientific validation."""
import csv,json,math,itertools
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def read(name):
    with (root/'data'/name).open(newline='') as f: return list(csv.DictReader(f))
rows=read('phase2_parameters.csv'); p={r['parameter']:r for r in rows}
assert len(p)==len(rows), 'duplicate parameters'
sources={r['id'] for r in read('phase2_sources.csv')}
for r in rows:
    assert r['source_id'] in sources, r
    if r['low'] and r['high']:
        assert float(r['low']) <= float(r['value']) <= float(r['high']), r
cfg=json.loads((root/'configs/phase2_research_config.json').read_text())
side=cfg['footprint_mm']; total=cfg['total_power_W']; blocks=read('phase2_placements.csv')
for c,placement in itertools.product(cfg['cooling'],cfg['placements']):
    subset=[b for b in blocks if (b['cooling'],b['placement'])==(c,placement)]
    assert len(subset)==8 and len({b['chiplet'] for b in subset})==8
    for b in subset:
        for k in ('x_mm','y_mm','width_mm','height_mm','power_W'):b[k]=float(b[k]);assert math.isfinite(b[k])
        x,y,w,h,power=(b[k] for k in ('x_mm','y_mm','width_mm','height_mm','power_W'))
        assert x>=0 and y>=0 and w>0 and h>0 and power>0 and x+w<=side+1e-8 and y+h<=side+1e-8
    assert sorted(b['power_W'] for b in subset)==[15]*4+[50]*4
    assert math.isclose(sum(b['power_W'] for b in subset),total)
    for tier in ('upper','lower'):
        bb=[b for b in subset if b['tier']==tier];assert len(bb)==4
        for a,b in itertools.combinations(bb,2):
            ox=min(a['x_mm']+a['width_mm'],b['x_mm']+b['width_mm'])-max(a['x_mm'],b['x_mm'])
            oy=min(a['y_mm']+a['height_mm'],b['y_mm']+b['height_mm'])-max(a['y_mm'],b['y_mm'])
            assert ox<=1e-8 or oy<=1e-8,'overlap'
        if placement=='P3': assert all(b['power_W']==(50 if tier==('upper' if c=='C1' else 'lower') else 15) for b in bb)
    print(f'PASS {c}-{placement}: 8 blocks, {total:g} W, bounded, no overlaps')
assert len(blocks)==48
assert math.isclose(float(p['interposer_thickness']['value']),float(p['channel_height']['value'])+2*float(p['interposer_cap_base_each']['value']))
assert len(list(itertools.product(cfg['cooling'],cfg['placements'],cfg['throttling'])))==18
q=float(p['reference_flow']['value'])*1e-6/60; cv=float(p['water_cv']['value']); rise=total/(q*cv)
print(f'Energy sanity check at literature flow (not simulation): coolant rise {rise:.1f} K, outlet {float(p["coolant_inlet"]["value"])+rise:.1f} C if all power enters water.')
print(f'Parameter records: {len(rows)}; numeric source checks by researcher: {sum(r["verified_by_researcher"]=="yes" for r in rows)}')

bench=read('phase2_validation_benchmark.csv'); targets=read('phase2_validation_targets.csv')
assert len({r['parameter'] for r in bench})==len(bench)
assert {r['sensor_id'] for r in targets}=={f'top_HS{i}' for i in range(1,5)}
assert all(float(r['reference_rise_K'])>0 for r in targets)
assert cfg['assumptions_approval']=='2026-12-03'
print('IBM experimental candidate: 4 graph-derived measured targets; not validated.')
queue=read('phase2_source_verification_queue.csv')
verified=sum(r['verified_by_researcher']=='yes' for r in queue)
closed=(len(queue)==64 and verified==64
        and all(r['verified_by_researcher']=='yes' for r in rows if r['source_id']!='DESIGN')
        and all(r['verified_by_researcher']=='yes' for r in bench+targets)
        and cfg.get('researcher_verified_parameter_values') is True)
print(f'Source audit queue: {verified}/{len(queue)} confirmed by researcher.')
print('Gate 1 geometry/power: PASS (approved representative design). Assumptions approved; individual source audit '+('CLOSED' if closed else 'OPEN')+'. Gate 2 OPEN.')
if cfg.get('status')=='phase2_complete_source_audit_closed' and not closed:
    raise SystemExit('ERROR: audit closure status inconsistent with records.')
