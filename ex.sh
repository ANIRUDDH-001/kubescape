#!/bin/bash
# exceptions with "scan control" and "scan framework", printed raw
K=$1; export KS_SKIP_UPDATE_CHECK=1; W=$(mktemp -d); cd "$W"; mkdir in
cat > in/a.yaml <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: a
  namespace: default
spec:
  selector:
    matchLabels: {app: a}
  template:
    metadata:
      labels: {app: a}
    spec:
      containers:
        - name: app
          image: nginx:1.29
Y
for act in alertOnly disable; do for attr in '"kind":"Deployment","namespace":"default"' '"name":"a"' '"name":"zzz"'; do
echo "[{\"name\":\"x\",\"policyType\":\"postureExceptionPolicy\",\"actions\":[\"$act\"],\"resources\":[{\"designatorType\":\"Attributes\",\"attributes\":{$attr}}],\"posturePolicies\":[{\"controlID\":\"C-0017\"}]}]" > ex.json
for mode in "control C-0017,C-0013" "framework nsa"; do rm -f e.json; "$K" scan $mode in --keep-local --exceptions ex.json --format json --output e.json > log 2>&1; echo "exit $? | $act | $attr | $mode"
python3 - <<'P'
import json
d=json.load(open('e.json'))
for r in d.get('results',[]):
    for c in r['controls']:
        if c['controlID']=='C-0017': print('   ',json.dumps(c.get('status')),[ (x.get('status'),[e.get('name') for e in x.get('exception',[])]) for x in c.get('rules',[])])
s=d['summaryDetails']['controls'].get('C-0017',{}); print('    summary',json.dumps(s.get('statusInfo')),json.dumps(s.get('ResourceCounters')))
P
grep -iE 'exception|warn|error' log | head -3; done; done; done
