import subprocess,sys
p='core/pkg/fixhandler/kustomize_overlay.go'; o=open(p,encoding='utf-8',newline='').read()
R='''	if renamedLater {
		return kustomizeTarget{}, fmt.Errorf("unsupported: cannot resolve resource identity at Kustomize patches stage: patchesJson6902 may rename %s/%s after the remediation", renderedKind, renderedName)
	}
'''
O='	// 1. Try to resolve from origin manifest on disk if available\n'
M=[
('unknown kind matches nothing','tKind != "" && kind != "" &&','tKind != "" &&'),
('kind set by a JSON patch is missed','allowed || jsonPatchCanSet(p, "/kind", kind, overlayDir, sourceRoot)','allowed'),
('allowKindChange is ignored','allowed || jsonPatchCanSet(p, "/kind", kind, overlayDir, sourceRoot)','jsonPatchCanSet(p, "/kind", kind, overlayDir, sourceRoot)'),
('name set by a JSON patch is missed','allowed || jsonPatchCanRename(p, kind, name, overlayDir, sourceRoot)','allowed'),
('rename ignores the kind change','	kind = selectableKind(meta, kind, overlayDir, sourceRoot)\n',''),
('rename of another kind counts','(!ok || patchTargetsResource(target, kind, "")) && ','_ = ok; '),
('every new name counts','!ok || strings.Contains(value, set)','!ok || set != "" || strings.Contains(value, set)'),
('later kind change is accepted','if jsonPatchCanSet(p, "/kind", renderedKind, overlayDir, sourceRoot) {','if false {'),
('later rename is accepted',R,''),
('later rename is refused with an origin',O,R+O),
]
part=int(sys.argv[1]); bad=0
for i,(n,a,b) in enumerate(M):
    if i%2!=part: continue
    if n=='rename of another kind counts':
        a='''	target, ok := entry["target"].(map[string]interface{})
	return (!ok || patchTargetsResource(target, kind, "")) && '''; b='	return '
    assert o.count(a)==1,(n,o.count(a))
    open(p,'w',encoding='utf-8',newline='').write(o.replace(a,b))
    r=subprocess.run(['go','test','-count=1','./core/pkg/fixhandler/'],capture_output=True,text=True); s=r.stdout+r.stderr
    f=[l.strip() for l in s.splitlines() if '--- FAIL' in l]; ok=r.returncode!=0 and bool(f); bad+=not ok
    print('CAUGHT' if ok else 'MISSED', n, '|', len(f), f[:3] if f else s[-400:],flush=True)
open(p,'w',encoding='utf-8',newline='').write(o); sys.exit(bad)
