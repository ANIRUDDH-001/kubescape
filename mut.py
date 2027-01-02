"""Takes one part of the change out at a time. Prints one overlay JSON per breakage into argv[1]."""
import sys, json, os
F='core/pkg/resultshandling/printer/v2/pathvalue.go'
src=open(F,encoding='utf-8',newline='').read().replace('\r\n','\n')
M={
'any-field-shown':('return len(below) == 1 && below[0].Index < 0 && slices.Contains(r.fields, below[0].Key)','return true'),
'values-below-the-name':('len(below) == 1 && below[0].Index < 0','len(below) >= 1 && below[0].Index < 0'),
'name-as-a-list':(' && below[0].Index < 0 && slices',' && slices'),
'list-shape-ignored':('if rule.list != (block.Index >= 0) || !rule','if !rule'),
'pod-namespace-shown':('fields:        []string{"name"},','fields:        []string{"name", "namespace"},'),
'pv-namespace-hidden':('fields:        []string{"name", "namespace"},','fields:        []string{"name"},'),
'volumes-as-an-object':('podSpecParents: []parentSegment{{key: "volumes", list: true}, {key: source}}','podSpecParents: []parentSegment{{key: "volumes"}, {key: source}}'),
'pv-rule-on-a-pod':('kinds: []string{"PersistentVolume"}, parents','kinds: []string{"PersistentVolume", "MyCustomResource"}, parents'),
'no-pod-csi':('append(podVolumeReferenceRules("nodePublishSecretRef", "csi"), persistentVolumeReferenceRules("nodePublishSecretRef", "csi")...)','persistentVolumeReferenceRules("nodePublishSecretRef", "csi")'),
'any-block-spelling':('return path[len(want)].Key == r.key','return true'),
'any-parent-spelling':('if path[i].Key != want[i].key','if false'),
'stage-on-a-pod':('"nodestagesecretref":         persistentVolumeReferenceRules("nodeStageSecretRef", "csi")','"nodestagesecretref":         append(podVolumeReferenceRules("nodeStageSecretRef", "csi"), persistentVolumeReferenceRules("nodeStageSecretRef", "csi")...)'),
}
for r in ('nodestage','nodeexpand','controllerpublish','controllerexpand'):
    line=[l for l in src.split('\n') if l.startswith('\t"%ssecretref":'%r)][0]; M['no-'+r]=(line+'\n','')
for i,fn in enumerate(('podVolume','persistentVolume')):
    for s in ("cephfs","cinder","flexVolume","iscsi","rbd","scaleIO","storageos"):
        a=fn+'ReferenceRules("secretRef", "cephfs", "cinder", "flexVolume", "iscsi", "rbd", "scaleIO", "storageos")'
        M['no-%s-%s'%(fn,s)]=(a,a.replace('"%s"'%s,'"nfs"'))
for n,(a,b) in M.items():
    assert src.count(a)==1,(n,src.count(a))
    g=os.path.join(sys.argv[1],n+'.go'); open(g,'w',encoding='utf-8',newline='').write(src.replace(a,b))
    json.dump({'Replace':{os.path.join(os.getcwd(),F):os.path.abspath(g)}},open(os.path.join(sys.argv[1],n+'.json'),'w'))
print(len(M),'breakages')
