"""Writes the six small overlays used for the output before and after."""
import os
base='''apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop
  namespace: %s
spec:
  selector:
    matchLabels: {app: shop}
  template:
    metadata:
      labels: {app: shop}
    spec:
      containers:
        - name: %s
          image: nginx:1.29
          securityContext:
            runAsUser: 1000
        - name: sidecar
          image: busybox:1.37
          securityContext:
            runAsUser: 1000
            readOnlyRootFilesystem: true
'''
src='''apiVersion: v1
kind: ConfigMap
metadata:
  name: source
  annotations:
    config.kubernetes.io/local-config: "true"
securityContext:
  runAsUser: 2000
%s'''
safe='  readOnlyRootFilesystem: true\n'
rep='''replacements:
  - source: {kind: ConfigMap, name: source, fieldPath: securityContext}
    targets:
      - select: {kind: Deployment, name: shop%s}
        fieldPaths: ["spec.template.spec.containers.%s.securityContext"]
'''
def w(p,s):
    os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w',newline='\n').write(s)
def case(n,app,value,extra,replacement,ns='prod',basekust=''):
    w(n+'/base/deployment.yaml',base%(ns,app)); w(n+'/base/kustomization.yaml',basekust+'resources: [deployment.yaml]\n')
    w(n+'/overlay/source.yaml',src%value+extra); w(n+'/overlay/kustomization.yaml','resources: [../base, source.yaml]\n'+replacement)
staging='---\n'+(base%('staging','app')).replace('runAsUser: 1000\n        - name: sidecar','runAsUser: 1000\n            readOnlyRootFilesystem: true\n        - name: sidecar')
case('1-other-container','app',safe,'',rep%('','[name=sidecar]'))
case('2-other-namespace','app',safe,staging,rep%(', namespace: staging','[name=app]'))
case('3-same-container','app','','',rep%('','[name=app]'))
case('4-name-in-comment','app # not the sidecar','','',rep%('','[name=sidecar]'))
case('5-moved-by-base','app','','',rep%(', namespace: staging','[name=app]'),'staging','namespace: prod\n')
case('6-renamed-by-base','app','','',(rep%('','[name=app]')).replace('shop','legacy'),basekust='''patches:
  - target: {kind: Deployment}
    patch: '[{"op": "replace", "path": "/metadata/name", "value": "shop"}]'
''')
w('6-renamed-by-base/base/deployment.yaml',(base%('prod','app')).replace('  name: shop\n','  name: legacy\n'))
