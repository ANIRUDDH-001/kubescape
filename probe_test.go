package fixhandler

import "testing"

func TestProbeMetadataOverwritten(t *testing.T) {
	root, overlayDir := writeHardenedOverlay(t, "commonAnnotations: {other: v}\n", "commonAnnotations: {owner: team}\n")
	n, errs := fixOverlayPathFrom(t, root, overlayDir, "base/deployment.yaml", "metadata.annotations.owner")
	t.Logf("PROBE metadata: changed=%d errs=%v metadata=%v", n, errs, renderOverlay(t, overlayDir)["metadata"])
}

func TestProbeSecondRun(t *testing.T) {
	root, overlayDir := writeHardenedOverlay(t, "", "transformers:\n  - |-\n    apiVersion: builtin\n    kind: PatchJson6902Transformer\n    metadata: {name: replicas}\n    target: {group: apps, version: v1, kind: Deployment, name: my-app}\n    jsonOp: '[{\"op\": \"add\", \"path\": \"/spec/replicas\", \"value\": 3}]'\n")
	for _, f := range []string{"runAsNonRoot", "readOnlyRootFilesystem"} {
		n, errs := fixOverlayPathFrom(t, root, overlayDir, "base/deployment.yaml", "spec.template.spec.containers[0].securityContext."+f)
		t.Logf("PROBE second run, %s: changed=%d errs=%v app=%v", f, n, errs, overlayContainersByName(t, renderOverlay(t, overlayDir))["app"])
	}
}
