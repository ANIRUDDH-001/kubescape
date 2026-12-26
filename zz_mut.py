import subprocess,re
F='core/pkg/fixhandler/kustomize_overlay.go'; S=open(F,encoding='utf-8',newline='').read()
M={'later patches ignore rename':('\ttargetName = selectableName(meta, targetName)','\t_ = selectableName(meta, targetName)'),
'replacements ignore rename':('selectableName(meta, fix.Resource.GetName())','fix.Resource.GetName()'),
'update ignores rename':('fix.Resource.GetKind(), selectableName(kustMeta, fix.Resource.GetName()), patchFileName','fix.Resource.GetKind(), fix.Resource.GetName(), patchFileName'),
'no overlap downwards':('for i, part := range parts[:min(len(parts), len(fixParts))] {','if len(parts) > len(fixParts) { return false }; for i, part := range parts {')}
for n,(a,b) in M.items():
    assert S.count(a)==1,n; open(F,'w',encoding='utf-8',newline='').write(S.replace(a,b))
    o=subprocess.run(['go','test','./core/pkg/fixhandler/','-count=1'],capture_output=True,text=True); t=o.stdout+o.stderr
    print('MUT',n,'->','CAUGHT' if o.returncode else 'SURVIVED',re.findall(r'--- FAIL: (\S+)',t)[:4],[l for l in t.splitlines() if '.go:' in l and 'Trace' not in l and '_test.go' not in l][:2],flush=True)
open(F,'w',encoding='utf-8',newline='').write(S)
