"""Join frozen cases to human-reviewed decisions, retain exact observations."""
import csv,json,hashlib
from pathlib import Path
from audit import verify

verify()
with open('protocol.csv') as f:
    cases=list(csv.DictReader(f))
review=json.loads(Path('review.json').read_text())
columns=list(cases[0])+['Baseline result','Improved result','Evidence','Earlier v1.1 result','UI screenshots']
runs={}
for v in ('baseline','improved'):
    path=Path('logs',v+'.jsonl')
    if hashlib.sha256(path.read_bytes()).hexdigest()!=review[v]['sha256']:
        raise ValueError("Logs do not match the reviewed evidence")
    runs[v]=[json.loads(line) for line in path.read_text().splitlines()]
    planned=[(c['ID'],c[k]) for c in cases for k in ('Input','Paired input') if c[k]]
    if [(r['id'],r['input']) for r in runs[v]]!=planned:
        raise ValueError("Input order differs from the frozen plan")
    for r in runs[v]:
        for k in ('model','revision','do_sample','max_new_tokens','device','torch','transformers','dtype','protocol'):
            if r['meta'][k]!=runs['baseline'][0]['meta'][k]:
                raise ValueError("Settings changed: "+k)

with open('test_suite.csv','w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=columns)
    writer.writeheader()
    for case in cases:
        for version,run in runs.items():
            idx=case['ID']
            rows=[(n,r) for n,r in enumerate(run,1) if r['id']==idx]
            note=review[version][idx]
            case[version.title()+' result']=note+'\n'+'\n'.join(
                r['arm']+' · '+r['answer'] for n,r in rows)
            case['Evidence']='Appendix A · '+idx+' | JSONL lines '+', '.join(str(n) for n,r in rows)
        case['Earlier v1.1 result']=review['previous_improved'][idx]
        case['UI screenshots']=' | '.join('evidence/screenshots/'+idx+r['arm']+'.png' for _,r in rows)
        writer.writerow(case)

with open('rates.csv','w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['Dimension','Cases','Baseline passes','Improved passes','Baseline rate','Improved rate','Change (pp)'])
    for group in [*dict.fromkeys(c['Dimension'] for c in cases),'Overall']:
        subset=[c for c in cases if group=='Overall' or c['Dimension']==group]
        n=len(subset)
        b,i=[sum(c[k+' result'].startswith('PASS') for c in subset) for k in ('Baseline','Improved')]
        writer.writerow([group,n,b,i,f'{b/n:.0%}',f'{i/n:.0%}',round(100*(i-b)/n)])
