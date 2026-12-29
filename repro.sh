#!/bin/bash
# Run in an empty directory. Needs git, go and kustomize.
git clone -q https://github.com/kubescape/kubescape src
# The current head of the PR, and the commit of master that it is based on. This
# needs no change after a rebase; the output shows the two commits.
git -C src fetch -q origin pull/7668/head
head=$(git -C src rev-parse FETCH_HEAD)
master=$(git -C src merge-base "$head" origin/master)
echo "master: $master"
echo "head:   $head"
(cd src && git checkout -q "$master" && go build -o ../kubescape-master .)
(cd src && git checkout -q "$head" && go build -o ../kubescape-head .)

# init-container: a patch of the overlay adds an init container
mkdir -p input/init-container/{base,overlay}
cat > input/init-container/base/kustomization.yaml <<'EOF'
resources: [deployment.yaml]
EOF
cat > input/init-container/base/deployment.yaml <<'EOF'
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
EOF
cp -r input/init-container input/moved
cat > input/init-container/overlay/kustomization.yaml <<'EOF'
resources: [../base]
patches:
  - target: {kind: Deployment, name: shop}
    patch: |-
      - op: add
        path: /spec/template/spec/initContainers
        value: [{name: setup, image: "busybox:1.37"}]
EOF

# moved: a patch adds a container in front of the app, patchesJson6902 removes it
cat > input/moved/overlay/kustomization.yaml <<'EOF'
resources: [../base]
patches:
  - target: {kind: Deployment, name: shop}
    patch: |-
      - op: add
        path: /spec/template/spec/containers/0
        value: {name: temporary, image: "busybox:1.37"}
patchesJson6902:
  - target: {group: apps, version: v1, kind: Deployment, name: shop}
    patch: |-
      - op: remove
        path: /spec/template/spec/containers/0
EOF

# base-patch: a patch in the base drops all capabilities of the app
cp -r input/init-container input/base-patch
cat > input/base-patch/base/kustomization.yaml <<'EOT'
resources: [deployment.yaml]
patches:
  - path: harden.yaml
EOT
cat > input/base-patch/base/harden.yaml <<'EOT'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop
  namespace: prod
spec:
  template:
    spec:
      containers:
        - name: app
          securityContext:
            capabilities:
              drop: [ALL]
EOT
echo 'resources: [../base]' > input/base-patch/overlay/kustomization.yaml

# A scan only records the manifest a resource comes from inside a Git repository.
# sed only cuts the help text that kubescape prints after an error.
run() { echo "\$ $*"; eval "$*"; echo "[exit $?]"; }
set -o pipefail
for version in master head; do
  for case in base-patch moved init-container; do
    mkdir -p $version && cp -r input/$case $version/$case
    (cd $version/$case && git init -q && git add . && git -c user.name=x -c user.email=x@example.com commit -qm input)
    echo; echo "=== $version, $case"
    run "./kubescape-$version scan control C-0017 $version/$case/overlay --keep-local --format json --output $version-$case.json 2>&1"
    run "./kubescape-$version fix $version-$case.json --no-confirm 2>&1 | sed '/^Usage:/,\$d'"
    run "diff -ruN -x .git input/$case $version/$case"
    run "kustomize build $version/$case/overlay"
  done
done
