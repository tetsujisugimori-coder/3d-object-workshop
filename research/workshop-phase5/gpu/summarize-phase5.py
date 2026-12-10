"""Summarize experiment raw rows, without converting missing metrics into zero."""
import json, sys, statistics
from collections import defaultdict
rows = json.load(open(sys.argv[1], encoding='utf-8'))['rows']
d = defaultdict(list)
for r in rows:
    d[(r['kind'],r['n'],r['mode'],r['moving'])].append(r)
print('object,n,mode,moving,measured_trials/planned_trials,calls,triangles,rAF_median_of_trial_medians_ms,trial_median_min,trial_median_max,p95_median_of_trials,p99_median_of_trials,CPU_submit_median_of_trials_ms,LOD_transitions')
for k,v in d.items():
    rs=[r for r in v if r['status']=='PASS_MEASURED']
    if not rs:
        print(*k,f'0/{len(v)}','null','null','null','null','null','null','null','null','null',sep=',')
        continue
    col=lambda attr:[r[attr] for r in rs]
    med=lambda attr:round(statistics.median(col(attr)),2)
    calls=[f['calls'] for r in rs for f in r['frames']]
    tri=[f['triangles'] for r in rs for f in r['frames']]
    span=lambda v:str(v[0]) if min(v)==max(v) else f'{min(v)}–{max(v)}'
    print(*k,f'{len(rs)}/{len(v)}',span(calls),span(tri),med('frameMedianMs'),min(col('frameMedianMs')),max(col('frameMedianMs')),med('frameP95Ms'),med('frameP99Ms'),med('cpuSubmitMedianMs'),span(col('lodTransitions')),sep=',')
