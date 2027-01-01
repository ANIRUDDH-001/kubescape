#!/bin/bash
# usage: bash limit.sh <commit>    (in an empty directory; needs git and go)
set -x
git clone -q https://github.com/kubescape/kubescape src
cd src
git fetch -q origin "$1"
git checkout -q "$1"
git rev-parse HEAD
sed -i 's/if encodedSize <= scanResultsMaxBytes {/if true {/; s/if encodedSize > scanResultsMaxBytes {/if false {/; s/ || s.bytes > scanResultsMaxBytes-encodedSize//' cmd/mcpserver/image_scan.go
git diff
go test ./cmd/mcpserver -v -run '^TestScanImage_SyncEvictedAndOversizedOmitContinuation$'
echo "exit code: $?"
