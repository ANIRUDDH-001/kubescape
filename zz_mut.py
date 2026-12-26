import subprocess,re
F='httphandler/handlerequests/v1/requestshandlerutils.go'; S=open(F,encoding='utf-8',newline='').read(); a='if p.Bits() < 96 {'
assert S.count(a)==1
for b in('if p.Bits() < 95 {','if p.Bits() <= 96 {'):
    open(F,'w',encoding='utf-8',newline='').write(S.replace(a,b))
    o=subprocess.run(['go','test','./handlerequests/v1/','-count=1','-run','CallbackAllowlist'],capture_output=True,text=True,cwd='httphandler'); t=o.stdout+o.stderr
    print('MUT',b,'->','CAUGHT' if o.returncode else 'SURVIVED',re.findall(r'--- FAIL: (\S+)',t)[:4],flush=True)
open(F,'w',encoding='utf-8',newline='').write(S)
