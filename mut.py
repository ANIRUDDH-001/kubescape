s=open('core/pkg/fixhandler/kustomize_overlay.go',encoding='utf-8',newline='').read().replace('\r\n','\n')
M={'m1-origin-always':('(!changesAfterRemediation(meta, selectKind, selectName, selfPatchName) ||\n\t\t\thasPreceding','(false ||\n\t\t\thasPreceding'),
'm2-preceding-ignored':('hasPrecedingContainerPatches(meta, selectKind, selectName, selfPatchName, overlayDir, sourceRoot)) {\n\t\toriginObj','false) {\n\t\toriginObj'),
'm3-no-parent-check':('if originObj != nil && createsRenderedParent(','if false && createsRenderedParent('),
'm4-transformers-ignored':('if len(meta.Transformers) > 0 {','if false {'),
'm5-json6902-ignored':('append(slices.Clone(patchesAfterSelf(meta, selfPatchName).Patches), meta.PatchesJson6902...) {\n\t\tp, _ := raw.(map[string]interface{})\n\t\ttarget','append(slices.Clone(patchesAfterSelf(meta, selfPatchName).Patches), []interface{}{}...) {\n\t\tp, _ := raw.(map[string]interface{})\n\t\ttarget'),
'm6-after-self-ignored':('append(slices.Clone(patchesAfterSelf(meta, selfPatchName).Patches), meta.PatchesJson6902...) {\n\t\tp, _ := raw.(map[string]interface{})\n\t\ttarget','append([]interface{}{}, meta.PatchesJson6902...) {\n\t\tp, _ := raw.(map[string]interface{})\n\t\ttarget')}
for n,(a,b) in M.items():
    assert s.count(a)==1,(n,s.count(a)); open(f'/tmp/m/{n}.go','w',encoding='utf-8',newline='').write(s.replace(a,b))
