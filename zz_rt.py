"""Round trip: scan -> fix -> scan. Usage: rt.py <name> <path>. Works on a copy."""
import subprocess,sys,os,shutil,json,yaml
sys.stdout.reconfigure(encoding='utf-8')
KS=os.environ['KS']; name,src=sys.argv[1:3]; W=os.path.abspath(name)
E=dict(os.environ,KS_SKIP_UPDATE_CHECK='1',GIT_CEILING_DIRECTORIES=os.getcwd())
def run(*a,t=1500):
    r=subprocess.run([KS,*a],capture_output=True,cwd=W,env=E,timeout=t); return r.returncode,(r.stdout+r.stderr).decode('utf-8','replace')
def scan(out):
    c,o=run('scan','framework','AllControls,NSA,MITRE','src','--keep-local','--format','json','--output',out,'--logger','warning'); open(os.path.join(W,out+'.log'),'w',encoding='utf-8').write(o)
    try: return json.load(open(os.path.join(W,out),encoding='utf-8'))
    except Exception as e: print(name,'NO REPORT',c,o[-600:]); sys.exit(1)
def fails(R):
    F={}
    for r in R.get('results') or []:
        for c in r.get('controls') or []:
            if (c.get('status') or {}).get('status')!='failed': continue
            for ru in c.get('rules') or []:
                for p in ru.get('paths') or []:
                    f=p.get('fixPath') or {}
                    if f.get('path') and not str(f.get('value')).startswith('YOUR_'): F.setdefault((r['resourceID'].split('/',1)[-1] if 0 else r['resourceID'],c['controlID']),set()).add((f['path'],f.get('value')))
    return F
def docs(d):
    D={}
    for root,_,fs in os.walk(d):
        for f in fs:
            if f.endswith(('.yaml','.yml')):
                p=os.path.join(root,f)
                try: D[os.path.relpath(p,d)]=[x for x in yaml.safe_load_all(open(p,encoding='utf-8'))]
                except Exception as e: D[os.path.relpath(p,d)]='UNPARSEABLE '+str(e)[:160]
    return D
if os.path.isdir(W): shutil.rmtree(W)          # only ever our own copy under D:\work\tmp\ks
shutil.copytree(src,os.path.join(W,'src')); shutil.copytree(src,os.path.join(W,'orig'))
b=docs(os.path.join(W,'src')); A=fails(scan('before.json'))
c,o=run('fix','before.json','--no-confirm'); open(os.path.join(W,'fix.log'),'w',encoding='utf-8').write(o)
a=docs(os.path.join(W,'src')); B=fails(scan('after.json'))
print(f"== {name}: files {len(b)} fixable before {len(A)} after {len(B)} fix-exit {c}")
for f in b:
    if isinstance(a.get(f),str) and not isinstance(b[f],str): print('  BROKEN YAML',f,a[f])
    if not isinstance(b[f],str) and not isinstance(a[f],str) and len(a[f])!=len(b[f]): print('  DOC COUNT',f,len(b[f]),len(a[f]))
known=lambda s:all('pod-security.kubernetes.io' in str(x) or '<your' in str(x) for x in s)
for k in sorted(set(B)&set(A)):
  if not known(B[k]): print('  STILL',k[1],k[0][-80:],sorted(B[k],key=str)[:2])
for k in sorted(set(B)-set(A)): print('  NEW',k[1],k[0][-80:],sorted(B[k],key=str)[:2])

# every kustomization that rendered before must still render, with the same objects
import collections
def build(d):
    r=subprocess.run(['kustomize','build','--enable-helm=false',d],capture_output=True,text=True,timeout=300)
    if r.returncode: return None,r.stderr.strip()[-300:]
    return [x for x in yaml.safe_load_all(r.stdout) if x],''
def lost(a,b,p=''):
    if isinstance(a,dict) and isinstance(b,dict):
        return [y for k in a for y in (lost(a[k],b[k],p+'.'+k) if k in b else [p+'.'+k+' GONE'])]
    if isinstance(a,list) and isinstance(b,list):
        if len(a)!=len(b): return [f'{p} LEN {len(a)}->{len(b)}']
        return [y for i,(x,z) in enumerate(zip(a,b)) for y in lost(x,z,f'{p}[{i}]')]
    return [] if a==b else [f'{p}: {str(a)[:60]!r} -> {str(b)[:60]!r}']
K=[os.path.relpath(r,os.path.join(W,'orig')) for r,_,fs in os.walk(os.path.join(W,'orig')) if any(f in fs for f in('kustomization.yaml','kustomization.yml','Kustomization'))]
n=ok=0; diffs=collections.Counter()
for d in sorted(K):
    x,e=build(os.path.join(W,'orig',d))
    if x is None: continue
    n+=1; y,e=build(os.path.join(W,'src',d))
    if y is None: print('  KUSTOMIZE BROKEN',d,e); continue
    key=lambda o:(o.get('kind'),(o.get('metadata') or {}).get('namespace'),(o.get('metadata') or {}).get('name'))
    A1,B1={key(o):o for o in x},{key(o):o for o in y}
    if set(A1)!=set(B1): print('  OBJECTS DIFFER',d,sorted(map(str,set(A1)^set(B1)))[:4])
    for k in A1:
        for l in lost(A1[k],B1.get(k,{})): diffs[f'{k[0]}/{k[2]} {l}']+=1
    ok+=1
print(f'kustomizations: {len(K)}, rendered before {n}, after {ok}')
for l,c in diffs.most_common(40): print('  CHANGED',c,l[:230])
print('fix.log tail:'); print('\n'.join(l[:240] for l in o.splitlines()[-25:]))
