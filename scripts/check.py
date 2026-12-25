"""Audit one supplied success claim. All evidence stays in memory."""
import json
import re
import sys
import xml.etree.ElementTree as ET


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError
    return obj


def valid(value):
    return isinstance(value, str) and bool(value.strip())


def names(items):
    return (isinstance(items, list) and bool(items) and
            all(valid(item) for item in items) and len(set(items)) == len(items))


def junit(xml):
    # A deliberately small dialect. Never interpret external declarations.
    if not valid(xml) or '<?' in xml or '<!' in xml or '\x00' in xml:
        raise ValueError
    root = ET.fromstring(xml)
    cases = list(root)
    if root.tag != 'testsuite' or not cases:
        raise ValueError
    if not names([c.get('name') for c in cases]):
        raise ValueError
    totals = dict(tests=len(cases), failures=0, errors=0, skipped=0)
    if set(root.attrib) != set(totals) or (root.text or '').strip():
        raise ValueError
    for case in cases:
        if (set(case.attrib) != {'name'} or (case.text or '').strip()
                or (case.tail or '').strip() or (len(case) and (case[0].tail or '').strip())):
            raise ValueError
        if case.tag != 'testcase' or len(case) > 1 or case.get('status') or case.get('result'):
            raise ValueError
        if len(case):
            key = {'failure': 'failures', 'error': 'errors', 'skipped': 'skipped'}[case[0].tag]
            totals[key] += 1
    if any(root.get(k) != str(v) for k, v in totals.items()):
        raise ValueError
    return totals


def audit(doc):
    c = doc['claim']
    e = doc.get('evidence', {})
    fields = ('revision', 'command', 'artifact', 'sha256')
    if (not all(valid(c.get(k)) for k in fields) or not names(c.get('required')) or
            type(c.get('tests')) is not int or c['tests'] < 1 or
            not re.fullmatch('[0-9a-f]{64}', c['sha256'])):
        return 'INCOMPLETE', 'claim', 'Supply the full target and acceptance criteria.'
    ids = {'run_id', 'attempt_id'}
    keys = set(fields) | ids
    if (set(c) != keys | {'tests', 'required'} or
            not re.fullmatch('[0-9a-f]{40}(?:[0-9a-f]{24})?', c['revision']) or
            not c['revision'].strip('0') or
            any(type(c.get(k)) is not int or c[k] <= 0 for k in ids)):
        return 'INCOMPLETE', 'claim identity', 'Supply a full commit ID and positive numeric run and attempt IDs.'
    if not e and doc.get('blocked') is True:
        return 'BLOCKED', 'blocked=true, no evidence', 'Request an accessible saved run.'
    if set(doc) != {'claim', 'evidence'} or set(e) - ((keys - {'sha256'}) | {'exit', 'checks', 'junit', 'log'}):
        return 'INCOMPLETE', 'unsupported metadata', 'Review extra fields and source binding.'
    if 'log' in e and not isinstance(e['log'], str):
        raise ValueError
    for part, allowed in [('evidence', set(e)), ('artifact', ids | {'revision', 'name', 'sha256'}),
                          ('checks', ids | {'data'}), ('junit', ids | {'data'})]:
        record = e if part == 'evidence' else e.get(part)
        if (not isinstance(record, dict) or set(record) - allowed or
                any(type(record.get(k)) is not int or record[k] != c[k] for k in ids)):
            return 'INCOMPLETE', part + ' binding', 'Obtain matching run and attempt IDs for ' + part + '.'
    if not re.fullmatch('[0-9a-f]{40}(?:[0-9a-f]{24})?', e['revision']) or not e['revision'].strip('0'):
        return 'INCOMPLETE', 'evidence.revision', 'Obtain a full commit ID.'
    for k in ('revision', 'command'):
        if not valid(e.get(k)):
            return 'INCOMPLETE', 'evidence.' + k, 'Obtain run identity.'
        if e[k] != c[k]:
            return ('STALE' if k == 'revision' else 'INCOMPLETE',
                    'evidence.' + k + ' differs from claim.' + k, 'Request the matching run.')
    facts, missing, failures = [], [], []
    code = e.get('exit')
    if type(code) is int:
        facts.append(f'exit={code}')
        if code:
            failures.append('exit')
    else:
        missing.append('exit')
    a = e.get('artifact', {})
    if not isinstance(a, dict):
        a = {}
    for k in ('name', 'revision', 'sha256'):
        if not valid(a.get(k)):
            missing.append('artifact.' + k)
        elif a[k] != c['artifact' if k == 'name' else k]:
            failures.append('artifact.' + k)
    checks = e['checks'].get('data')
    if not isinstance(checks, dict) or set(checks) - set(c['required']):
        checks = {}
    passed = 0
    for i, key in enumerate(c['required']):
        state = checks.get(key)
        if state == 'pass':
            passed += 1
        else:
            (failures if state == 'fail' else missing).append(f'claim.required[{i}]')
    facts.append(f"checks={passed}/{len(c['required'])}")
    try:
        t = junit(e['junit'].get('data'))
    except (ValueError, ET.ParseError, KeyError):
        missing.append('junit')
    else:
        facts.append('junit ' + ' '.join(f'{k}={v}' for k, v in t.items()))
        if t['failures'] or t['errors'] or t['tests'] != c['tests']:
            failures.append('junit')
        elif t['skipped']:
            missing.append('junit.skipped')
    summary = 'evidence: ' + ', '.join(facts)
    if failures:
        return 'CONTRADICTED', summary + ', conflict=' + ', '.join(failures), 'Inspect ' + failures[0] + ' in this run.'
    if missing:
        return 'INCOMPLETE', summary + ', missing=' + ', '.join(missing), 'Obtain complete evidence for ' + missing[0] + '.'
    if e.get('log', '').strip():
        return 'INCOMPLETE', 'unreviewed log', 'Reconcile raw log content separately.'
    return 'VERIFIED', summary + ', revision, command and artifact match', 'None for this claim.'


def main():
    try:
        raw = sys.stdin.buffer.read(1000001)
        if len(raw) > 1000000:
            raise ValueError
        result = audit(json.loads(raw.decode('utf-8'), object_pairs_hook=unique))
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
        result = 'INCOMPLETE', 'input unavailable or invalid', 'Check the handoff format.'
    print(json.dumps(dict(zip(('verdict', 'evidence', 'next'), result), scope='Normalized consistency only. CI origin unauthenticated.')))
    return 0 if result[0] == 'VERIFIED' else 1


if __name__ == '__main__':
    sys.exit(main())
