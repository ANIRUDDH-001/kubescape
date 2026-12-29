#!/bin/bash
# Run in an empty directory. Needs git, go and kustomize.
git clone -q https://github.com/kubescape/kubescape src
# The current head of the PR, and the commit of master that it is based on. This
# needs no change after a rebase; the output shows the two commits.
git -C src fetch -q origin pull/7638/head
head=$(git -C src rev-parse FETCH_HEAD)
master=$(git -C src merge-base "$head" origin/master)
echo "master: $master"
echo "head:   $head"
(cd src && git checkout -q "$master" && go build -o ../kubescape-master .)
(cd src && git checkout -q "$head" && go build -o ../kubescape-head .)

# other-container: the replacement writes the sidecar, the fix is for the app
mkdir -p input/other-container/base input/other-container/overlay
cat > input/other-container/base/kustomization.yaml <<'EOF'
resources: [deployment.yaml]
EOF
cat > input/other-container/base/deployment.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop
  namespace: prod
spec:
  selector:
    matchLabels: {app: shop}
  template:
    metadata:
      labels: {app: shop}
    spec:
      containers:
        - name: app
          image: nginx:1.29
          securityContext:
            runAsUser: 1000
        - name: sidecar
          image: busybox:1.37
          securityContext:
            runAsUser: 1000
            readOnlyRootFilesystem: true
EOF
cat > input/other-container/overlay/source.yaml <<'EOF'
apiVersion: v1
kind: ConfigMap
metadata:
  name: source
  annotations:
    config.kubernetes.io/local-config: "true"
securityContext:
  runAsUser: 2000
  readOnlyRootFilesystem: true
EOF
cat > input/other-container/overlay/kustomization.yaml <<'EOF'
resources: [../base, source.yaml]
replacements:
  - source: {kind: ConfigMap, name: source, fieldPath: securityContext}
    targets:
      - select: {kind: Deployment, name: shop}
        fieldPaths: ["spec.template.spec.containers.[name=sidecar].securityContext"]
EOF

# renamed: the base renames legacy to shop, the replacement selects legacy and
# writes the app container, without readOnlyRootFilesystem
cp -r input/other-container input/renamed
sed -i 's/^  name: shop$/  name: legacy/' input/renamed/base/deployment.yaml
sed -i '/readOnlyRootFilesystem/d' input/renamed/overlay/source.yaml
sed -i 's/name: shop}/name: legacy}/; s/name=sidecar/name=app/' input/renamed/overlay/kustomization.yaml
cat >> input/renamed/base/kustomization.yaml <<'EOF'
patches:
  - target: {kind: Deployment}
    patch: '[{"op": "replace", "path": "/metadata/name", "value": "shop"}]'
EOF

# The same commands with both versions. sed only cuts the help text that
# kubescape prints after an error.
run() { echo "\$ $*"; eval "$*"; echo "[exit $?]"; }
set -o pipefail
for version in master head; do
  for case in other-container renamed; do
    mkdir -p $version && cp -r input/$case $version/$case
    echo; echo "=== $version, $case"
    run "./kubescape-$version scan control C-0017 $version/$case/overlay --format json --output $version-$case.json 2>&1"
    run "./kubescape-$version fix $version-$case.json --no-confirm 2>&1 | sed '/^Usage:/,\$d'"
    run "diff -ruN input/$case $version/$case"
    run "kustomize build $version/$case/overlay"
  done
done
