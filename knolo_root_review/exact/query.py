"""Offline genuine Knolo MCP retrieval, export, verify and cite."""
import json, pathlib, subprocess, os, sys, tempfile
from pathlib import Path
root=Path(__file__).resolve().parent
bin_dir=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='evidence-gates-') as tmp:
 home=Path(tmp); audit=home/'audit';audit.mkdir()
 env=dict(os.environ,HOME=str(home))
 cfg=home/'mount.json'
 image=root/'image'/'skills.v5'
 policy=root/'image'/'policy.json'
 def cli(*args,check=True):
  return subprocess.run([str(bin_dir/'knolo'),*map(str,args)],env=env,capture_output=True,text=True,check=check)
 import hashlib
 pin=hashlib.sha256(image.read_bytes()).hexdigest()
 assert pin=='1e0f443d69866569fe5ccc2c74372e22d55d85ef0af1fda919646ae6f655a0a0'
 cli('mount','add','sha256:'+pin,'--path',image,'--policy',policy,'--config',cfg,'--id','skills','--agent','receiver','--audit-dir',audit)
 p=subprocess.Popen([str(bin_dir/'knolo-mcp'),'--config',str(cfg)],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
 i=0
 def call(method,params=None):
  global i
  i+=1
  msg={'jsonrpc':'2.0','id':i,'method':method}
  if params is not None:msg['params']=params
  p.stdin.write(json.dumps(msg)+'\n');p.stdin.flush()
  for line in p.stdout:
   ans=json.loads(line)
   if ans.get('id')==i:
    assert 'error' not in ans,ans
    return ans['result']
  raise RuntimeError(p.stderr.read())
 try:
  init=call('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'evidence-gates-private-demo','version':'1.0.0'}})
  assert init['protocolVersion']=='2025-11-25'
  p.stdin.write(json.dumps({'jsonrpc':'2.0','method':'notifications/initialized'})+'\n'); p.stdin.flush()
  tools=call('tools/list'); assert any(t['name']=='knolo_search' for t in tools['tools'])
  results=[]
  qs=[('reporting-gate','REPORTING-GATE'),('persontime-gate','PERSONTIME-GATE'),('ageweight-gate','AGEWEIGHT-GATE'),('overflow-gate','OVERFLOW-GATE'),('headcount-gate','HEADCOUNT-GATE'),('waterlevel-gate','WATERLEVEL-GATE'),('censor-gate','CENSOR-GATE'),('causal-gate','CAUSAL-GATE')]
  for q,tag in qs:
   resp=call('tools/call',{'name':'knolo_search','arguments':{'query':q,'imageIds':['skills']}})
   assert not resp.get('isError'),resp
   s=resp['structuredContent']; hit=s['hits'][0]
   assert tag.lower() in json.dumps(hit).lower(),(q,hit)
   r=s['receipts'][0]['receiptId']; assert r.startswith('qr_')
   bundle=out/(q+'.json')
   cli('receipt','export',r,'--config',cfg,'--out',bundle,'--redact')
   ver=cli('receipt','verify',bundle,'--pack',image)
   cite=cli('receipt','cite',bundle,'--pack',image)
   assert json.loads(ver.stdout)['ok']
   results.append({'query':q,'expected_tag':tag,'receiptId':r,'hit':hit,'verify':json.loads(ver.stdout),'citation_output':cite.stdout})
  # Additional natural-language retrieval diagnostic, never interpreted as clinical accuracy.
  natural=[]
  probes=[('expected reports received timely','REPORTING-GATE'),('incidence person-time rate prevalence','PERSONTIME-GATE'),('common reference age weights crude','AGEWEIGHT-GATE'),('administrative vaccination coverage above 100','OVERFLOW-GATE'),('modeled unserved headcount population coverage','HEADCOUNT-GATE'),('basic drinking water contamination','WATERLEVEL-GATE'),('suppressed missing numeric interval','CENSOR-GATE'),('before-after causal attribution','CAUSAL-GATE')]
  for q,tag in probes:
   resp=call('tools/call',{'name':'knolo_search','arguments':{'query':q,'imageIds':['skills']}})
   assert not resp.get('isError'),resp
   hits=resp['structuredContent']['hits']
   natural.append({'query':q,'expected_tag':tag,'top1_expected':bool(hits and tag.lower() in json.dumps(hits[0]).lower()),'any_expected':any(tag.lower() in json.dumps(h).lower() for h in hits),'hits':len(hits)})
  # Independent negative test: changed image must fail, without editing actual pack.
  tampered=home/'tampered.v5'; b=bytearray(image.read_bytes());b[-1]^=1;tampered.write_bytes(b)
  rejected=cli('receipt','verify',out/'reporting-gate.json','--pack',tampered,check=False)
  assert rejected.returncode!=0
  (out/'results.json').write_text(json.dumps({'results':results,'tampered_image_rejected':True,'negative_exit_code':rejected.returncode,'natural_language_diagnostic':natural},indent=2)+'\n')
  print('natural-language top1',sum(r['top1_expected'] for r in natural),'of',len(natural),'any-hit',sum(r['any_expected'] for r in natural)); print('8 distinct retrievals, 8 exported verified replay receipts, 8 citation outputs, tampered image rejected')
 finally:
  p.terminate();p.wait(timeout=10)
