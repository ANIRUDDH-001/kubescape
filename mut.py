s=open('core/pkg/fixhandler/kustomize_overlay.go',encoding='utf-8',newline='').read().replace('\r\n','\n')
M={'m1-origin-always':('(!changesAfterRemediation(meta, selectKind, selectName, selfPatchName) ||\n\t\t\thasPreceding','(false ||\n\t\t\thasPreceding'),
'm2-preceding-ignored':('hasPrecedingContainerPatches(meta, selectKind, selectName, selfPatchName, overlayDir, sourceRoot)) {\n\t\toriginObj','false) {\n\t\toriginObj'),
'm3-no-parent-check':('if originObj != nil && renderedOnlyParent(','if false && renderedOnlyParent('),
'm4-transformers-ignored':('if len(meta.Transformers) > 0 {','if false {'),
'm5-json6902-ignored':('append(slices.Clone(patchesAfterSelf(meta, selfPatchName).Patches), meta.PatchesJson6902...) {\n\t\tp, _ := raw.(map[string]interface{})\n\t\ttarget','append(slices.Clone(patchesAfterSelf(meta, selfPatchName).Patches), []interface{}{}...) {\n\t\tp, _ := raw.(map[string]interface{})\n\t\ttarget'),
'm6-after-self-ignored':('append(slices.Clone(patchesAfterSelf(meta, selfPatchName).Patches), meta.PatchesJson6902...) {\n\t\tp, _ := raw.(map[string]interface{})\n\t\ttarget','append([]interface{}{}, meta.PatchesJson6902...) {\n\t\tp, _ := raw.(map[string]interface{})\n\t\ttarget')}
M.update({'m7-transformers-may-move':('return len(meta.Transformers) > 0 ||\n','return false ||\n'),
'm8-replacement-ignored':('if replacementOverwrites(replacements, targetKind, targetName, path) {','if false {'),
'm9-metadata-ignored':('(meta.CommonLabels != nil || meta.CommonAnnotations != nil || meta.Labels != nil)','false'),
'm10-common-labels':('meta.CommonLabels != nil || ',''),'m11-common-annotations':('meta.CommonAnnotations != nil || ',''),'m12-labels':(' || meta.Labels != nil',''),
'm13-any-metadata':('func(p yamlPathPart) bool { return p.key == "metadata" }','func(p yamlPathPart) bool { return true }'),
'm14-refuse-without-later-write':('parent != "" && writtenAfterPatches(meta, replacements, selectKind, selectName, parent)','parent != ""')})
M.update({'m15-injected-ignored':('parent := containerFieldParent(efp.Path)','parent := ""'),'m16-injected-origin-index':('err == nil {\n\t\t\t\t\tparent = renderedOnlyParent(','err == nil || true {\n\t\t\t\t\tparent = renderedOnlyParent(')})
M.update({'m17-earlier-fix-ignored':('!remediationAddsParent(remapped.Path, selfPatchName, overlayDir, sourceRoot)','true'),'m18-any-earlier-fix':('return op.Op == "add" && strings.HasPrefix(pointer, op.Path+"/")','return true')})
for n,(a,b) in M.items():
    assert s.count(a)==1,(n,s.count(a)); open(f'/tmp/m/{n}.go','w',encoding='utf-8',newline='').write(s.replace(a,b))
