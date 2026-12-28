"""Same manifests, every output format and option: do the answers agree? Runs in WSL. hunt.py BINARY OUT"""
import json,os,re,subprocess,sys,tempfile,shutil,xml.etree.ElementTree as ET
K=sys.argv[1]; out=open(sys.argv[2],'w'); W=tempfile.mkdtemp(prefix='a-kh.',dir='/tmp'); os.chdir(W); os.environ['KS_SKIP_UPDATE_CHECK']='1'
def say(*a): print(*a,file=out,flush=True)
def dep(n,ns='prod',kind='Deployment',extra=''): return f"apiVersion: apps/v1\nkind: {kind}\nmetadata:\n  name: {n}\n  namespace: {ns}\n  labels: {{team: {n}}}\nspec:\n  selector:\n    matchLabels: {{app: {n}}}\n  template:\n    metadata:\n      labels: {{app: {n}}}\n    spec:\n      containers:\n        - name: app\n          image: nginx:1.29\n{extra}"
def w(p,s,**k): os.makedirs(os.path.dirname(p) or '.',exist_ok=True); open(p,'w',newline='',**k).write(s)
F={'plain/a.yaml':dep('a'),'multi/a.yaml':dep('a')+'---\n# only a comment\n---\n'+dep('b')+'---\n'+dep('a','dev'),'crlf/a.yaml':(dep('a')+'---\n'+dep('b')).replace('\n','\r\n'),
 'bom/a.yaml':'\ufeff'+dep('a'),'space/my dir/a b.yaml':dep('a'),'hash/a#1.yaml':dep('a'),'uni/ä ü.yaml':dep('a'),'percent/a%20b.yaml':dep('a'),'colon/a:b.yaml':dep('a'),'yml/a.yml':dep('a'),'upper/A.YAML':dep('a'),
 'list/a.yaml':'apiVersion: v1\nkind: List\nitems:\n'+''.join('- '+dep(n).replace('\n','\n  ').rstrip(' ') for n in 'ab'),'json/a.json':json.dumps({"apiVersion":"apps/v1","kind":"Deployment","metadata":{"name":"a","namespace":"prod"},"spec":{"selector":{"matchLabels":{"app":"a"}},"template":{"metadata":{"labels":{"app":"a"}},"spec":{"containers":[{"name":"app","image":"nginx:1.29"}]}}}},indent=2),
 'broken/a.yaml':dep('a')+'---\nfoo: [bar\n---\n'+dep('b'),'cron/a.yaml':'apiVersion: batch/v1\nkind: CronJob\nmetadata: {name: a, namespace: prod}\nspec:\n  schedule: "* * * * *"\n  jobTemplate:\n    spec:\n      template:\n        spec:\n          restartPolicy: Never\n          containers:\n            - {name: app, image: nginx:1.29}\n','pod/a.yaml':'apiVersion: v1\nkind: Pod\nmetadata: {name: a}\nspec:\n  containers:\n    - {name: app, image: nginx:1.29}\n'}
for p,s in F.items(): w('in/'+p,s,encoding='utf-8')
def ks(*a):
    r=subprocess.run([K,*a],capture_output=True,text=True,errors='replace',timeout=120); return r.returncode,r.stdout+r.stderr
C='C-0017,C-0013,C-0004'
def js(p):
    d=json.load(open(p)); f={(r['resourceID'],c['controlID']) for r in d.get('results',[]) for c in r.get('controls',[]) if c['status']['status']=='failed'}
    src=sorted({(x.get('source') or {}).get('relativePath','') for x in d.get('resources',[])}); return d,f,src
for c in sorted({p.split('/')[0] for p in F}):
    r,o=ks('scan','control',C,'in/'+c,'--keep-local','--format','json,sarif,junit','--output','o-'+c)
    try:
        d,f,src=js(f'o-{c}.json'); s=json.load(open(f'o-{c}.sarif')); sr=[x for run in s['runs'] for x in run.get('results',[])]
        locs=sorted({(l['physicalLocation']['artifactLocation']['uri'],l['physicalLocation'].get('region',{}).get('startLine')) for x in sr for l in x.get('locations',[])},key=str)
        j=ET.parse(f'o-{c}.xml').getroot() if os.path.exists(f'o-{c}.xml') else None; jf=len(list(j.iter('failure'))) if j is not None else 'none'
        say(f'{c}: exit {r} | json failed {len(f)} resources {len(d.get("resources",[]))} {src} | sarif {len(sr)} {locs[:6]} | junit failures {jf}')
    except Exception as e: say(f'{c}: exit {r} PROBLEM {e!r}\n   {o[-500:]}')
    w1=[l for l in o.split('\n') if re.search('warn|error',l,re.I)]; [say('   ',l[:260]) for l in w1[:3]]
    # fix, then scan again
    shutil.copytree('in/'+c,'fx/'+c); r1,_=ks('scan','control',C,'fx/'+c,'--keep-local','--format','json','--output','f1.json'); r2,o2=ks('fix','f1.json','--no-confirm'); r3,_=ks('scan','control',C,'fx/'+c,'--keep-local','--format','json','--output','f2.json')
    try: say(f'    fix: exit {r2}, failed before {len(js("f1.json")[1])} after {len(js("f2.json")[1])}', re.findall(r'Fixed [^"\n]*',o2)[:1])
    except Exception as e: say('    fix PROBLEM',repr(e),o2[-300:])
say('--- thresholds')
for a in (['--severity-threshold','low'],['--severity-threshold','high'],['--severity-threshold','critical'],['--compliance-threshold','100'],['--compliance-threshold','0'],['--compliance-threshold','50.5'],['--severity-threshold','HIGH'],['--severity-threshold','nope']): r,o=ks('scan','control',C,'in/plain','--keep-local',*a); say(a,'exit',r,[l[:160] for l in o.split('\n') if 'rror' in l][:1])
say('--- exceptions')
def ex(attrs,ctl=None): return [{"name":"x","policyType":"postureExceptionPolicy","actions":["alertOnly"],"resources":[{"designatorType":"Attributes","attributes":attrs}],"posturePolicies":[{"controlID":ctl} if ctl else {"frameworkName":".*"}]}]
for n,a,ctl in (('none matches',{'name':'zzz'},'C-0017'),('by name',{'name':'a'},'C-0017'),('by namespace',{'namespace':'dev'},'C-0017'),('by kind',{'kind':'Deployment'},'C-0017'),('by label',{'team':'b'},'C-0017'),('name+ns',{'name':'a','namespace':'dev'},'C-0017'),('regex name',{'name':'a|b'},'C-0017'),('name prefix must not match',{'name':'.'},'C-0017'),('lower control id',{'name':'a'},'c-0017'),('all controls',{'name':'a'},None)):
    json.dump(ex(a,ctl),open('ex.json','w')); r,o=ks('scan','control',C,'in/multi','--keep-local','--exceptions','ex.json','--format','json','--output','e.json')
    try: d,f,_=js('e.json'); say(n,a,ctl,'exit',r,'failed',len(f),sorted((i.split('/')[-4:],c) for i,c in f if c=='C-0017')[:4])
    except Exception as e: say(n,'PROBLEM',repr(e),o[-300:])
os.chdir('/'); shutil.rmtree(W)
