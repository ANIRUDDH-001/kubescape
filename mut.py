"""Takes one part of the fix out at a time. Prints one overlay JSON per breakage into argv[1]."""
import sys, json, os
D='core/pkg/fixhandler/'; A,B=D+'kustomize_overlay.go',D+'kustomize_overlay_replacement.go'
src={f:open(f,encoding='utf-8',newline='').read().replace('\r\n','\n') for f in (A,B)}
M={
'sources-only-for-replacements':(A,'if len(replacements) > 0 || len(meta.Replicas) > 0 {','if len(replacements) > 0 {'),
'replicas-ignored':(A,'return resource.mayHaveHadName(name)','return false && resource.mayHaveHadName(name)'),
'renamed-ignored':(B,'	if t.name == "" || t.mayChange(yamlPathPart{key: "metadata"}, yamlPathPart{key: "name"}) {\n		return true\n	}\n	if t.sources == nil {\n		return strings.Contains','	if t.sources == nil {\n		return strings.Contains'),
'rename-by-the-fix':(B,' || t.mayChange(yamlPathPart{key: "metadata"}, yamlPathPart{key: "name"})',''),
'unread-sources-exact':(B,'return strings.Contains(t.name, name)','return t.name == name'),
'always-a-part':(B,'	if t.sources == nil {\n		return strings.Contains','	if true {\n		return strings.Contains'),
'no-prefixes':(B,'s.prefixes = append(s.prefixes, meta.NamePrefix)','_ = s.prefixes'),
'no-suffixes':(B,'s.suffixes = append(s.suffixes, meta.NameSuffix)','_ = s.suffixes'),
'date-prefix':(B,'s.prefixes = append(s.prefixes, meta.NamePrefix)','text, _ := value.(string)\n\t\t\ts.prefixes = append(s.prefixes, text)'),
'date-suffix':(B,'s.suffixes = append(s.suffixes, meta.NameSuffix)','text, _ := value.(string)\n\t\t\ts.suffixes = append(s.suffixes, text)'),
'one-prefix-only':(B,'strings.Join(quoted, "|") + ")*"','strings.Join(quoted, "|") + ")?"'),
'no-start':(B,'"^"+anyOf(t.sources.prefixes)','anyOf(t.sources.prefixes)'),
'no-end':(B,'anyOf(t.sources.suffixes)+"$"','anyOf(t.sources.suffixes)'),
'not-quoted':(B,'quoted[i] = regexp.QuoteMeta(text)','quoted[i] = text'),
}
for n,(f,a,b) in M.items():
    assert src[f].count(a)==1,(n,src[f].count(a))
    g=os.path.join(sys.argv[1],n+'.go'); open(g,'w',encoding='utf-8',newline='').write(src[f].replace(a,b))
    json.dump({'Replace':{os.path.join(os.getcwd(),f):os.path.abspath(g)}},open(os.path.join(sys.argv[1],n+'.json'),'w'))
print(len(M),'breakages')
