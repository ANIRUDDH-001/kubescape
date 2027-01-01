#!/bin/bash
# usage: bash proof.sh <commit>    (in an empty directory; needs git, go and 4 CPUs)
echo "nproc: $(nproc)"; go version
set -x
git clone -q https://github.com/kubescape/kubescape src
cd src
git fetch -q origin "$1"
git checkout -q "$1"
git rev-parse HEAD
go test -race -c -o mcp.test ./cmd/mcpserver
cd cmd/mcpserver
for i in $(seq 12); do taskset -c 0-3 yes > /dev/null & done
sleep 1
uptime
taskset -c 0-3 ../../mcp.test -test.v -test.count=3 -test.run '^TestScanImage_SyncEvictedAndOversizedOmitContinuation$'
echo "exit code: $?"
kill $(jobs -p)
