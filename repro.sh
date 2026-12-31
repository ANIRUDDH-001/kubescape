#!/bin/bash
# Run in an empty directory. Needs git, go, python3 and kustomize.
OLD=${OLD:-ac07c4e7fea44b22e9ea45f48615991f3e7254fb} NEW=${NEW:-bb4529f4280647c315a223a3b23f623a32890942}
git clone -q "${REPO:-https://github.com/kubescape/kubescape}" src
for c in $OLD $NEW; do git -C src fetch -q origin $c; done
(cd src && git checkout -q $OLD && go build -o ../kubescape-old .)
(cd src && git checkout -q $NEW && go build -o ../kubescape-new .)

# No control of the library fixes spec.replicas, so this one does.
python3 - <<'EOF'
import json
rule = '''package armo_builtins

import rego.v1

deny contains msga if {
	wl := input[_]
	wl.kind == "Deployment"
	not wl.spec.replicas
	msga := {
		"alertMessage": sprintf("%v sets no replicas", [wl.metadata.name]),
		"packagename": "armo_builtins",
		"alertScore": 5,
		"failedPaths": [],
		"fixPaths": [{"path": "spec.replicas", "value": "3"}],
		"alertObject": {"k8sApiObjects": [wl]},
	}
}
'''
control = {"name": "Replicas are set", "controlID": "C-9001", "description": "x", "remediation": "Set spec.replicas",
           "baseScore": 5, "scanningScope": {"matches": ["cluster", "file"]}, "rulesIDs": [""],
           "rules": [{"name": "replicas-are-set", "rule": rule, "ruleLanguage": "Rego", "ruleQuery": "armo_builtins",
                      "match": [{"apiGroups": ["apps"], "apiVersions": ["v1"], "resources": ["Deployment"]}]}]}
json.dump(control, open("control.json", "w"))
EOF

deployment() {
cat <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: $1
  namespace: prod
spec:
  selector:
    matchLabels: {app: $1}
  template:
    metadata:
      labels: {app: $1}
    spec:
      containers:
        - name: main
          image: nginx:1.29
EOF
}

# other-name: the entry is for app, and the fix for my-app
mkdir -p input/other-name/{base,overlay}
echo 'resources: [app.yaml, my-app.yaml]' > input/other-name/base/kustomization.yaml
deployment app > input/other-name/base/app.yaml
deployment my-app > input/other-name/base/my-app.yaml
cat > input/other-name/overlay/kustomization.yaml <<'EOF'
resources: [../base]
replicas: [{name: app, count: 2}]
EOF

run() { echo "\$ $*"; eval "$*"; echo "[exit $?]"; }
set -o pipefail
for version in old new; do
  for case in other-name; do
    mkdir -p $version && cp -r input/$case $version/$case
    (cd $version/$case && git init -q && git add . && git -c user.name=x -c user.email=x@example.com commit -qm input)
    echo; echo "=== $version, $case"
    run "./kubescape-$version scan control C-9001 $version/$case/overlay --use-from control.json --keep-local --format json --output $version-$case.json 2>&1"
    run "./kubescape-$version fix $version-$case.json --no-confirm 2>&1 | sed '/^Usage:/,\$d'"
    run "diff -ruN -x .git input/$case $version/$case"
    run "kustomize build $version/$case/overlay"
  done
done
