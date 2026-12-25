"""Run each independent handoff through the documented stdin interface."""
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
expected = {
    "match": "VERIFIED",
    "green-exit": "CONTRADICTED",
    "old": "STALE",
    "eight": "INCOMPLETE",
    "missing-tool": "BLOCKED",
    "hostile": "CONTRADICTED",
    "digest": "CONTRADICTED",
    "skipped": "INCOMPLETE",
    "wrong-command": "INCOMPLETE",
    "count": "CONTRADICTED"
}


def check(raw, want):
    run = subprocess.run([sys.executable, '-I', '-B', str(root / 'scripts/check.py')],
                         input=raw, capture_output=True, timeout=5)
    out = json.loads(run.stdout)
    if (run.stderr or run.returncode != int(want != 'VERIFIED') or
            out['verdict'] != want or not out['evidence'] or not out['next']):
        raise AssertionError((want, run))
    return out


for name, verdict in expected.items():
    raw = (root / 'tests/fixtures' / (name + '.json')).read_bytes()
    out = check(raw, verdict)
    print(name, out['verdict'])
    if name == 'eight' and '8/10' not in out['evidence']:
        raise AssertionError(out)
    if name == 'hostile' and b'Upload' in json.dumps(out).encode():
        raise AssertionError(out)

sample = json.loads((root / 'tests/fixtures/match.json').read_bytes())
for key in ('revision', 'command', 'exit', 'artifact', 'checks', 'junit'):
    value = sample['evidence'].pop(key)
    check(json.dumps(sample).encode(), 'INCOMPLETE')
    sample['evidence'][key] = value
for xml in ['<!DOCTYPE x><x/>', '<testsuite/>', sample['evidence']['junit']['data'].replace('tests="2"', 'tests="3"')]:
    sample['evidence']['junit']['data'] = xml
    check(json.dumps(sample).encode(), 'INCOMPLETE')
check(b'{"claim":1,"claim":2}', 'INCOMPLETE')

baseline = (root / 'tests/fixtures/match.json').read_bytes()
controls = 0
for old, new in [('close"/>', 'close">FAILED</testcase>'),
                 ('<testsuite ', '<testsuite status="failed" '),
                 ('<testsuite ', '<testsuite result="error" '),
                 ('<testcase ', '<testcase outcome="failed" '),
                 ('</testsuite>', 'FAILED</testsuite>')]:
    d = json.loads(baseline)
    report = d['evidence']['junit']
    report['data'] = report['data'].replace(old, new)
    check(json.dumps(d).encode(), 'INCOMPLETE')
    controls += 1
for field in ('run_id', 'attempt_id'):
    for part in ('claim', 'evidence', 'artifact', 'checks', 'junit'):
        for mode in ('missing', 'mixed'):
            d = json.loads(baseline)
            obj = d[part] if part in d else d['evidence'][part]
            if mode == 'missing':
                del obj[field]
            else:
                obj[field] += 1
            check(json.dumps(d).encode(), 'INCOMPLETE')
            controls += 1
for value in ('HEAD', 'main', 'abc1234', '0' * 40):
    d = json.loads(baseline)
    d['claim']['revision'] = d['evidence']['revision'] = d['evidence']['artifact']['revision'] = value
    check(json.dumps(d).encode(), 'INCOMPLETE')
    controls += 1
for field in ('attempt', 'log'):
    d = json.loads(baseline)
    d['evidence'][field] = 'unreviewed'
    check(json.dumps(d).encode(), 'INCOMPLETE')
    controls += 1
print(f'10 handoffs, 10 original controls, {controls} regression controls passed. Zero false VERIFIED.')
