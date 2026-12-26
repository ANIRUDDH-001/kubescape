# builds a small module with only the path functions and the test that writes through each link
import re,os
u=open('core/pkg/policytest/update.go',encoding='utf-8').read().replace('\r\n','\n'); t=open('core/pkg/policytest/update_test.go',encoding='utf-8').read().replace('\r\n','\n')
import glob
al='\n'.join(open(f,encoding='utf-8').read().replace('\r\n','\n') for f in glob.glob('core/pkg/policytest/*.go'))
def fn(n):
    m=re.search(r'(?m)^func '+n+r'\(.*?^}\n',al,re.S); assert m,n; return m[0]
os.makedirs('probe',exist_ok=True)
open('probe/go.mod','w').write('module probe\n\ngo 1.24\n')
x=re.search(r'(?m)^func TestExpectedDestinationIsTheFileThatIsWritten.*?^}\n',t,re.S)[0]
x=x.replace('require.NoError(t, ','must(t, ').replace('require.NoFileExists(t, destination)','if _, e := os.Lstat(destination); e == nil { t.Fatal("exists") }').replace('assert.FileExists(t, destination)','if _, e := os.Stat(destination); e != nil { t.Errorf("not written: %s", destination) }')
s='package probe\n\nimport ("fmt";"os";"path/filepath";"runtime";"strings";"testing")\nconst expectedFileName = "expected.json"\ntype Case struct{ Name, Dir string }\nfunc must(t *testing.T, e error) { t.Helper(); if e != nil { t.Fatal(e) } }\nfunc symlinkOrSkip(t *testing.T, a, b string) { must(t, os.Symlink(a, b)) }\nfunc WriteExpected(c Case, _ any) (bool, error) { return true, os.WriteFile(filepath.Join(c.Dir, expectedFileName), nil, 0o600) }\n'
s+='\n'.join(fn(n) for n in('expectedDestination','resolvePath','rootForVolume','splitPathComponents'))+x
open('probe/p_test.go','w',encoding='utf-8',newline='\n').write(s)
