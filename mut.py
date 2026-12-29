import sys
s=open('core/pkg/fixhandler/kustomize_overlay.go',encoding='utf-8',newline='').read().replace('\r\n','\n')
M={
'no-field-check':('if overlayFieldWrites(meta, selectKind, selectName, fix.Resource.GetName(), efp.Path) ||','if'),
'no-later-patch':('if laterPatchCreates(','if false && laterPatchCreates('),
'no-parent-fields':('if parent != "" && writtenAfterPatches(','if parent != "" && replacementOverwrites(replacements, selectKind, selectName, parent) && writtenAfterPatches('),
'no-replicas':('if fieldPathCovers("spec.replicas", parts) &&','if false &&'),
'no-namespace':('if meta.Namespace != "" &&','if false &&'),
'no-selectors':('if m.selectors && !part.sequence {','if false {'),
'no-parent-of-selector':('|| part.key == "selector" && m.selectors',''),
'no-custom-fields':('for _, field := range m.fields {','for _, field := range m.fields[:0] {'),
'no-buildmetadata':('range meta.BuildMetadata {','range meta.BuildMetadata[:0] {'),
'no-map-content':('for key := range value {\n				if !slices','for key := range map[string]bool{} {\n				if !slices'),
'no-list-content':('			if len(value) > 0 {\n				return false','			if false {\n				return false'),
'templates-always':('(i == 1 || inTemplates)','true'),
'templates-never':('(i == 1 || inTemplates)','(i == 1)'),
'any-key':('return written','return written || true'),
}
M.update({'m1-origin-always':('(!changesAfterRemediation(meta, selectKind, selectName, selfPatchName) ||\n\t\t\thasPreceding','(false ||\n\t\t\thasPreceding'),
'm2-preceding-ignored':('hasPrecedingContainerPatches(meta, selectKind, selectName, selfPatchName, overlayDir, sourceRoot)) {\n\t\toriginObj','false) {\n\t\toriginObj'),
'm3-no-parent-check':('if originObj != nil && renderedOnlyParent(','if false && renderedOnlyParent('),
'm4-transformers-ignored':('if len(meta.Transformers) > 0 {','if false {'),
'm5-json6902-ignored':('append(slices.Clone(patchesAfterSelf(meta, selfPatchName).Patches), meta.PatchesJson6902...) {\n\t\tp, _ := raw.(map[string]interface{})\n\t\ttarget','append(slices.Clone(patchesAfterSelf(meta, selfPatchName).Patches), []interface{}{}...) {\n\t\tp, _ := raw.(map[string]interface{})\n\t\ttarget'),
'm6-after-self-ignored':('append(slices.Clone(patchesAfterSelf(meta, selfPatchName).Patches), meta.PatchesJson6902...) {\n\t\tp, _ := raw.(map[string]interface{})\n\t\ttarget','append([]interface{}{}, meta.PatchesJson6902...) {\n\t\tp, _ := raw.(map[string]interface{})\n\t\ttarget')})
M.update({'m7-transformers-may-move':('return len(meta.Transformers) > 0 ||\n','return false ||\n'),
'm8-replacement-ignored':('return replacementOverwrites(replacements, targetKind, targetName, path) ||','return (false && replacementOverwrites(replacements, targetKind, targetName, path)) ||'),
'm9-metadata-ignored':('(meta.CommonLabels != nil || meta.CommonAnnotations != nil || meta.Labels != nil)','false'),
'm10-common-labels':('meta.CommonLabels != nil || ',''),'m11-common-annotations':('meta.CommonAnnotations != nil || ',''),'m12-labels':(' || meta.Labels != nil',''),
'm13-any-metadata':('func(p yamlPathPart) bool { return p.key == "metadata" }','func(p yamlPathPart) bool { return true }'),
'm14-refuse-without-later-write':('parent != "" && writtenAfterPatches(meta, replacements, selectKind, selectName, parent)','parent != ""')})
M.update({'m15-injected-ignored':('parent, fields := containerFieldParent(efp.Path), []string(nil)','parent, fields := "", []string(nil)'),'m16-injected-origin-index':('err == nil {\n\t\t\t\t\tparent = renderedOnlyParent(','err == nil || true {\n\t\t\t\t\tparent = renderedOnlyParent(')})
M.update({'m17-earlier-fix-ignored':('!remediationAddsParent(remapped.Path, selfPatchName, overlayDir, sourceRoot)','true'),'m18-any-earlier-fix':('return op.Op == "add" && strings.HasPrefix(pointer, op.Path+"/")','return true')})
for n in [n for n in M if n.startswith(('m9-', 'm10-', 'm11-', 'm12-', 'm13-', 'm14-', 'm18-'))]: del M[n]
M['parent-check-ignores-prefix']=('if op.Op != "add" || !strings.HasPrefix(pointer, op.Path+"/") {','if op.Op != "add" || (false && !strings.HasPrefix(pointer, op.Path+"/")) {')
M['template-metadata-always']=('(i == 0 || inTemplates)','true')
M['only-the-outermost-parent']=('for _, field := range fields {','for _, field := range fields[:min(1, len(fields))] {')
M['no-shifted-element']=('case op.Op != "replace" && shiftsListElement(op.Path, pointer),','case false && shiftsListElement(op.Path, pointer),')
M['replace-shifts']=('case op.Op != "replace" && shiftsListElement(op.Path, pointer),','case shiftsListElement(op.Path, pointer),')
M['move-from-ignored']=('op.Op == "move" && shiftsListElement(op.From, pointer):','false && shiftsListElement(op.From, pointer):')
M['shift-below-only']=('changed <= index','changed < index')
M['shift-any-index']=('changed <= index','(changed <= index || true)')
M['added-ignored']=('part.index >= len(list)-added[pointer]','part.index >= len(list)')
M['copy-not-added']=('op.Op == "add" || op.Op == "copy" ||','op.Op == "add" ||')
M['added-too-strict']=('part.index >= len(list)-added[pointer]','len(list) > 0 && added[pointer] > 0')
M['images-ignored']=(' || overlayImagesChange(meta.Images, efp)','')
M['images-always']=('kyaml.GetValue(node.Field("image").Value) != fp.Value','len(images) > 0')
M['images-first-only']=('range images {','range images[:min(1, len(images))] {')
M['image-volume-ignored']=('return parts[n-3].sequence && parts[n-4].key == "volumes"','return false')
M['image-any-field']=('return n > 2 && parts[n-1].key == "image" && parts[n-2].sequence &&\n\t\t(parts[n-3].key == "containers" || parts[n-3].key == "initContainers")','return n > 2 && parts[n-1].key == "image"')
M['image-init-ignored']=('(parts[n-3].key == "containers" || parts[n-3].key == "initContainers")','(parts[n-3].key == "containers")')
C='m.claims && slices.ContainsFunc(parts, func(part yamlPathPart) bool { return part.key == "volumeClaimTemplates" })'
M['claims-count-for-all-templates']=(C,'m.claims'); M['claims-ignored']=(C,'false')
M={k:M[k] for k in ('shift-any-index','added-too-strict')}
part,parts=int(sys.argv[1]),int(sys.argv[2])
bad=[(n,s.count(a)) for n,(a,b) in M.items() if s.count(a)!=1]
assert not bad,bad
for i,(n,(a,b)) in enumerate(M.items()):
    if i%parts==part: open(f'{sys.argv[3]}/{n}.go','w',encoding='utf-8',newline='').write(s.replace(a,b))
print(len(M),'breakages in all')
