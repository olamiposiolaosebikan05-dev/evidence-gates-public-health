"""Interactive review of a fixed original Knolo evidence image. Local-only.
`--demo` runs synthetic review-control smoke tests; no human consent claimed.
No personal data is forwarded: only explicitly selected card tag is sent to MCP.
"""
import pathlib,os,subprocess,tempfile,json,hashlib,sys
from review_gateway import ReviewGateway,SCOPE
P=pathlib.Path(__file__).resolve().parent
# Override these paths explicitly if relocating; no network installs here.
BASE=pathlib.Path(os.environ.get('KNOLO_PACK',P.parent/'knolo_root_review/exact'));BIN=pathlib.Path(os.environ.get('KNOLO_BIN',P.parent/'knolo_publichealth/toolchain/node_modules/.bin'))
IMAGE=BASE/'image/skills.v5';POLICY=BASE/'image/policy.json';PIN='1e0f443d69866569fe5ccc2c74372e22d55d85ef0af1fda919646ae6f655a0a0';STATE='sha256-e4b006e84d00c7e80a8ee8fbb33e01ea9bbf1b112434cb31adf20f3644ec434d'
assert hashlib.file_digest(IMAGE.open('rb'),'sha256').hexdigest()==PIN
orig=json.loads((BASE/'receipts_v2/results.json').read_text());CARDS={r['expected_tag']:r['hit']['objectId'] for r in orig['results']};assert set(CARDS)==set(SCOPE)
class LocalLookup:
 def __init__(self,out):self.out=pathlib.Path(out);self.out.mkdir(exist_ok=True);self.calls=[]
 def __call__(self,tag):
  if tag not in CARDS:raise ValueError('invalid gate')
  self.calls.append(tag)
  with tempfile.TemporaryDirectory(prefix='knolo-review-') as tmp:
   home=pathlib.Path(tmp);audit=home/'audit';audit.mkdir();cfg=home/'mount.json';env=dict(os.environ,HOME=str(home))
   def cli(*a):return subprocess.run([str(BIN/'knolo'),*map(str,a)],env=env,capture_output=True,text=True,check=True,timeout=25).stdout
   cli('mount','add','sha256:'+PIN,'--path',IMAGE,'--policy',POLICY,'--config',cfg,'--id','skills','--agent','receiver','--audit-dir',audit)
   p=subprocess.Popen([str(BIN/'knolo-mcp'),'--config',str(cfg)],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
   i=0
   def rpc(method,params=None):
    nonlocal i;i+=1;m={'jsonrpc':'2.0','id':i,'method':method}
    if params is not None:m['params']=params
    p.stdin.write(json.dumps(m)+'\n');p.stdin.flush()
    for line in p.stdout:
     x=json.loads(line)
     if x.get('id')==i:
      if 'error' in x:raise ValueError('local tool error')
      return x['result']
    raise ValueError('local MCP closed')
   try:
    assert rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'evidence-gates-review','version':'2.0.0'}})['protocolVersion']=='2025-11-25';p.stdin.write(json.dumps({'jsonrpc':'2.0','method':'notifications/initialized'})+'\n');p.stdin.flush()
    response=rpc('tools/call',{'name':'knolo_search','arguments':{'query':tag.lower(),'imageIds':['skills']}});assert not response.get('isError');s=response['structuredContent'];h=s['hits'][0];rid=h['receiptId']
    assert h['imageId']=='skills' and h['objectId']==CARDS[tag] and h['stateRoot']==STATE and ('# '+tag+'\n') in h['excerpt'] and any(x['receiptId']==rid for x in s['receipts'])
    d=self.out/(rid+'.json');cli('receipt','export',rid,'--config',cfg,'--out',d,'--redact');v=json.loads(cli('receipt','verify',d,'--pack',IMAGE));c=json.loads(cli('receipt','cite',d,'--pack',IMAGE));assert v['ok'] and v['decision']=='allow' and v['integrity']=='record-and-replay' and v['receiptId']==rid and v['byteSha256']==PIN and v['stateRoot']==STATE;assert c['pack']['byteSha256']==PIN and c['pack']['stateRoot']==STATE
    return {'tag':tag,'verified':True,'card':h['excerpt'],'receiptId':rid,'pin':PIN,'sourceObjectId':h['objectId'],'receipt_file':d.name,'receipt_sha256':hashlib.file_digest(d.open('rb'),'sha256').hexdigest(),'verify':v,'cite':c}
   finally:p.terminate();p.wait(timeout=10)

if __name__=='__main__':
 if '--demo' in sys.argv:
  l=LocalLookup(P/'review-demo-receipts');g=ReviewGateway(l);out=[]
  for q,tag in [('How does the number of expected clinic reports affect completeness?','REPORTING-GATE'),('The drinking-water service and population estimates differ; I want to review the water-service definition only.','WATERLEVEL-GATE'),('A published estimate is a range rather than one precise value.','CENSOR-GATE')]:
   begin=g.begin(q);assert begin['status']=='review_required';prior=len(l.calls);prop=g.choose(tag);assert prop['status']=='confirm_required' and len(l.calls)==prior
   refused=g.confirm('incorrect',tag);assert refused['status']=='refused' and len(l.calls)==prior
   ans=g.confirm(prop['token'],tag);assert ans['status']=='verified_card' and len(l.calls)==prior+1
   replay=g.confirm(prop['token'],tag);assert replay['status']=='refused' and len(l.calls)==prior+1
   out.append({'synthetic_scope':tag,'suggestions':begin['suggestions'],'wrong_token_refused':True,'replay_refused':True,'card':ans})
  a=g.begin('report completeness');p=g.choose('REPORTING-GATE');g.cancel();assert g.confirm(p['token'],p['gate'])['status']=='refused' and len(l.calls)==3
  (P/'review-demo-results.json').write_text(json.dumps({'calls':l.calls,'cases':out,'cancel_no_lookup':True,'human_review':False},indent=2)+'\n');print('3 confirmed synthetic card selections; 3 actual MCP retrievals, export/verify/cite; wrong token/replay/cancel refused; no actual user')
 else:
  q=input('Enter one aggregate-method question (no personal data): ');l=LocalLookup(P/'review-receipts');g=ReviewGateway(l);begin=g.begin(q)
  if begin['status']!='review_required':print(begin['reason']);sys.exit(0)
  print('Suggested, not validated:',', '.join(begin['suggestions']) or '(none)');print('Method cards:')
  for t,v in SCOPE.items():print(f'{t}: {v}')
  selected=input('Choose exact card tag, or press Enter to cancel: ').strip().upper()
  if not selected:g.cancel();sys.exit(0)
  prop=g.choose(selected)
  if prop['status']!='confirm_required':print(prop['reason']);sys.exit(0)
  print('Review:',prop['scope']);decision=input(f'Type REVIEW {prop["token"]} {selected} to query this single card: ')
  if decision!=f'REVIEW {prop["token"]} {selected}':g.cancel();print('Cancelled.');sys.exit(0)
  ans=g.confirm(prop['token'],selected)
  print(json.dumps(ans,indent=2))
