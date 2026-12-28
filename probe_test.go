package fixhandler

import "testing"

func TestProbeParentRemovedLater(t *testing.T) {
	root, overlayDir := writeHardenedOverlay(t, "patches:\n  - path: harden.yaml\n", "patchesJson6902:\n  - target: {group: apps, version: v1, kind: Deployment, name: my-app}\n    patch: |-\n      - {op: remove, path: /spec/template/spec/containers/0/securityContext}\n")
	n, errs := fixOverlayPathFrom(t, root, overlayDir, "base/deployment.yaml", "spec.template.spec.containers[0].securityContext.readOnlyRootFilesystem")
	t.Logf("PROBE changed=%d errs=%v app=%v", n, errs, overlayContainersByName(t, renderOverlay(t, overlayDir))["app"])
}
