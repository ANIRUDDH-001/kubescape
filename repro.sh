#!/bin/bash
# Run in an empty directory. Needs git, go, python3 and jq. Every name in it is made up.
OLD=${OLD:-9efd73be9cb1d8b812fbf2e7081bb72982e4c74f} NEW=${NEW:-5cf590b43eb86accc91db4586539b0a1e0786a79}
git clone -q "${REPO:-https://github.com/kubescape/kubescape}" src
for c in $OLD $NEW; do git -C src fetch -q origin $c; done
(cd src && git checkout -q $OLD && go build -o ../kubescape-old .)
(cd src && git checkout -q $NEW && go build -o ../kubescape-new .)

cat > app.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: app
  namespace: default
spec:
  containers:
  - name: app
    image: nginx:1.29
  volumes:
  - name: data
    csi:
      driver: csi.example.com
      nodePublishSecretRef:
        name: shared-login
---
apiVersion: v1
kind: PersistentVolume
metadata:
  name: disk
spec:
  capacity:
    storage: 1Gi
  accessModes: [ReadWriteOnce]
  csi:
    driver: csi.example.com
    volumeHandle: disk-1
    nodeStageSecretRef:
      name: shared-login
      namespace: default
---
apiVersion: example.com/v1
kind: Storage
metadata:
  name: custom
  namespace: default
spec:
  volumes:
  - name: data
    csi:
      nodePublishSecretRef:
        name: made-up-credential
EOF

# No control of the library fixes these fields, so this one does.
python3 - <<'EOF'
import json
rule = '''package armo_builtins

import rego.v1

deny contains msga if {
	paths := {
		"Pod": ["spec.volumes[0].csi.nodePublishSecretRef.name", "spec.volumes[0].csi.nodePublishSecretRef.raw"],
		"PersistentVolume": ["spec.csi.nodeStageSecretRef.name"],
		"Storage": ["spec.volumes[0].csi.nodePublishSecretRef.name"],
	}
	obj := input[_]
	msga := {
		"alertMessage": "the volume uses a shared Secret",
		"packagename": "armo_builtins",
		"alertScore": 5,
		"failedPaths": [],
		"fixPaths": [{"path": path, "value": "app-login"} | some path in paths[obj.kind]],
		"alertObject": {"k8sApiObjects": [obj]},
	}
}
'''
control = {"name": "Volumes use their own Secret", "controlID": "C-9001", "description": "x", "remediation": "Use a Secret of its own",
           "baseScore": 5, "scanningScope": {"matches": ["cluster", "file"]}, "rulesIDs": [""],
           "rules": [{"name": "own-secret", "rule": rule, "ruleLanguage": "Rego", "ruleQuery": "armo_builtins",
                      "match": [{"apiGroups": ["", "example.com"], "apiVersions": ["v1"],
                                 "resources": ["Pod", "PersistentVolume", "Storage"]}]}]}
json.dump(control, open("control.json", "w"))
EOF
echo '{"unused": ["x"]}' > inputs.json
echo '[]' > exceptions.json

scan() { # <binary> <report> [flags]
	local bin=$1 out=$2; shift 2
	echo "\$ ./$bin scan control C-9001 app.yaml --use-from control.json --controls-config inputs.json --exceptions exceptions.json --keep-local --format sarif --output $out $*"
	./$bin scan control C-9001 app.yaml --use-from control.json --controls-config inputs.json --exceptions exceptions.json --keep-local --format sarif --output $out "$@"
	echo "exit code $?"
	echo "\$ jq -r '.runs[].results[] | .message.text, (.fixes // [] | \"fixes: \" + tojson)' $out"
	jq -r '.runs[].results[] | .message.text, (.fixes // [] | "fixes: " + tojson)' $out
	echo
}
echo "=== master $OLD"; scan kubescape-old old.sarif
echo "=== this PR $NEW"; scan kubescape-new new.sarif
echo "=== this PR $NEW, --show-secrets"; scan kubescape-new new-show.sarif --show-secrets
