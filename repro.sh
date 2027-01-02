#!/bin/bash
# Run in an empty directory. Needs git, go, python3 and kustomize.
OLD=${OLD:-efbcacaa8887eae2b35b32f5bbe89f74b44799a6} NEW=${NEW:-bd9cbc2056cdb1a4a26f1901c0650c1d2ea757b4}
VERSIONS=${VERSIONS:-old new}
git clone -q "${REPO:-https://github.com/kubescape/kubescape}" src
for c in $OLD $NEW; do git -C src fetch -q origin $c; done
for version in $VERSIONS; do
  [ $version = old ] && commit=$OLD || commit=$NEW
  (cd src && git checkout -q $commit && go build -o ../kubescape-$version .)
  echo "kubescape-$version is built from $(git -C src rev-parse HEAD)"
done

# No control of the library fixes spec.replicas, so this one does:
# every Deployment needs at least 2.
python3 - <<'EOF'
import json
rule = '''package armo_builtins

import rego.v1

deny contains msga if {
	wl := input[_]
	wl.kind == "Deployment"
	object.get(wl.spec, "replicas", 1) < 2
	msga := {
		"alertMessage": sprintf("%v has fewer than 2 replicas", [wl.metadata.name]),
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

# date-prefix: the entry has the name before a prefix that YAML reads as a date,
# so Kustomize writes the field and the fix must be refused
mkdir -p input/date-prefix/{base,overlay}
echo 'resources: [my-app.yaml]' > input/date-prefix/base/kustomization.yaml
deployment my-app > input/date-prefix/base/my-app.yaml
cat > input/date-prefix/overlay/kustomization.yaml <<'EOF'
resources: [../base]
namePrefix: 2026-12-31
replicas: [{name: my-app, count: 1}]
EOF

run() { echo "\$ $*"; eval "$*"; echo "[exit $?]"; }
set -o pipefail
for version in $VERSIONS; do
  for case in other-name date-prefix; do
    mkdir -p $version && cp -r input/$case $version/$case
    (cd $version/$case && git init -q && git add . && git -c user.name=x -c user.email=x@example.com commit -qm input)
    echo; echo "=== $version, $case"
    run "./kubescape-$version scan control C-9001 $version/$case/overlay --use-from control.json --keep-local --format json --output $version-$case.json 2>&1"
    run "./kubescape-$version fix $version-$case.json --no-confirm 2>&1"
    run "diff -ruN -x .git input/$case $version/$case"
    run "kustomize build $version/$case/overlay"
  done
done
