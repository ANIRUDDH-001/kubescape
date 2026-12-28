#!/bin/bash
# Usage: evidence.sh <kubescape binary>. Prints each command and its unedited output.
export KS=$1; export KS_SKIP_UPDATE_CHECK=true
run() { echo "\$ $*"; bash -c "$*" 2>&1; echo "[exit $?]"; }
work=$(mktemp -d); cp "$(dirname "$0")/make.py" "$work"; cd "$work" || exit 1; python3 make.py; rm make.py
git init -q .; git config user.name demo; git config user.email demo@example.com; git add .; git commit -qm input
kubescape() { "$KS" "$@"; }; export -f kubescape
for c in */; do c=${c%/}; echo; echo "######## $c"
  [ -n "$INPUTS" ] && for f in $(git ls-files "$c"); do run "cat $f"; done
  run "kubescape scan control C-0017 $c/overlay --format json --output $c.json"
  run "set -o pipefail; kubescape fix $c.json --no-confirm 2>&1 | sed '/^Usage:/,\$d'"
  run "git diff -- $c"
  run "kustomize build $c/overlay"
done
