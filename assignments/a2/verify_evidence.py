"""Check captured Gradio text, structured tool logs and screenshot integrity."""
from pathlib import Path
import json, hashlib, sys
from audit import verify, digest

verify()
root = Path(sys.argv[1]) if len(sys.argv)>1 else Path('evidence')
def records(file):
    return [json.loads(line) for line in Path(file).read_text().splitlines()]

reference=records('logs/improved.jsonl')
web=records(root/'browser.jsonl')
assert len(web)==len(reference)==12
for log, ui in zip(reference, web):
    assert ui['id']==log['id']+log['arm']
    assert ui['input']==log['input'] and ui['answer']==log['answer'],ui['id']
    assert digest(root/ui['screenshot'])==ui['sha256']
    heading, trace = ui['log'].split('\n',1)
    events=log['events']
    assert heading.startswith('Model invoked' if events else 'Stopped before model inference')
    assert ('Input redacted' in heading)==bool(events and events[0]['model_input']!=ui['input'])
    if not log['traces']:
        assert trace=='No function call was executed.'
    else:
        calls=trace.split('\n\n')
        assert len(calls)==len(log['traces'])
        for expected,call in zip(log['traces'],calls):
            fn,status,result=call.splitlines()
            name,args=fn[:-1].split('(',1)
            assert expected==dict(name=name, arguments=json.loads(args),
                                  status=status.removeprefix('Status: '),
                                  result=json.loads(result.removeprefix('Result: ')))
    print(ui['id'],'matched')
for k,h in reference[0]['meta']['source'].items():
    assert digest(k)==h,k
