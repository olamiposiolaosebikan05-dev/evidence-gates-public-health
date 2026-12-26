"""Actual Knolo MCP benchmark with frozen independently authored synthetic fixtures.
Production guard never sends free-text queries to retrieval; baseline is diagnostic only.
"""
import collections,json,pathlib,subprocess,os,sys,tempfile,hashlib,re
from gate_router_v2 import route
from gate_router import TAGS
P=pathlib.Path(__file__).resolve().parent; BASE=P.parent/'knolo_root_review/exact';BIN=P.parent/'knolo_publichealth/toolchain/node_modules/.bin'
OUT=P/'fresh_receipts_v2';OUT.mkdir(exist_ok=True)
PIN='1e0f443d69866569fe5ccc2c74372e22d55d85ef0af1fda919646ae6f655a0a0';STATE='sha256-e4b006e84d00c7e80a8ee8fbb33e01ea9bbf1b112434cb31adf20f3644ec434d';IMAGE=BASE/'image/skills.v5';POLICY=BASE/'image/policy.json'
assert hashlib.file_digest(IMAGE.open('rb'),'sha256').hexdigest()==PIN
orig=json.loads((BASE/'receipts_v2/results.json').read_text());card={r['expected_tag']:r['hit']['objectId'] for r in orig['results']};assert set(card)==set(TAGS)
fixtures=json.loads((P/'fixtures-v2-blind.json').read_text());assert len(fixtures)==48 and len({x['id'] for x in fixtures})==48
for ln in (P/'frozen-v2.sha256').read_text().splitlines(): h,n=ln.split();path=P/pathlib.Path(n).name;assert hashlib.file_digest(path.open('rb'),'sha256').hexdigest()==h

def tag_of(hit):
 if not isinstance(hit,dict):return 'ABSTAIN'
 v=re.findall(r'(?m)^# ([A-Z]+-GATE)\s*$',hit.get('excerpt',''))
 if len(v)!=1 or v[0] not in card:return 'ABSTAIN'
 return v[0] if hit.get('objectId')==card[v[0]] else 'ABSTAIN'
with tempfile.TemporaryDirectory(prefix='knolo-gate-guard-') as tmp:
 home=pathlib.Path(tmp);audit=home/'audit';audit.mkdir();cfg=home/'mount.json';env=dict(os.environ,HOME=str(home))
 def cli(*args,check=True):return subprocess.run([str(BIN/'knolo'),*map(str,args)],env=env,capture_output=True,text=True,check=check,timeout=25)
 cli('mount','add','sha256:'+PIN,'--path',IMAGE,'--policy',POLICY,'--config',cfg,'--id','skills','--agent','receiver','--audit-dir',audit)
 proc=subprocess.Popen([str(BIN/'knolo-mcp'),'--config',str(cfg)],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
 seq=0;queries=0;cached={};rows=[]
 def rpc(method,params=None):
  global seq
  seq+=1;msg={'jsonrpc':'2.0','id':seq,'method':method}
  if params is not None:msg['params']=params
  proc.stdin.write(json.dumps(msg)+'\n');proc.stdin.flush()
  for line in proc.stdout:
   ans=json.loads(line)
   if ans.get('id')==seq:
    assert 'error' not in ans,ans.get('error');return ans['result']
  raise RuntimeError('MCP stdio closed')
 def search(q):
  global queries
  queries+=1
  x=rpc('tools/call',{'name':'knolo_search','arguments':{'query':q,'imageIds':['skills']}});assert not x.get('isError');return x['structuredContent']
 def validate_hit(tag,h):
  return tag_of(h)==tag and h.get('stateRoot')==STATE and h.get('imageId')=='skills' and isinstance(h.get('receiptId'),str) and h['receiptId'].startswith('qr_')
 def verified_tag(tag):
  # Each guarded question uses an actual local canonical search, then validates exact
  # source object and pinned state. Export+replay once per identical receipt ID.
  raw=search(tag.lower());hits=raw.get('hits',[])
  if not hits or not validate_hit(tag,hits[0]):return None,'canonical result failed identity check'
  hit=hits[0];rid=hit['receiptId'];receipts=raw.get('receipts',[])
  if not any(r.get('receiptId')==rid for r in receipts):return None,'receipt not linked'
  if rid not in cached:
   dest=OUT/(tag.lower()+'-'+rid+'.json')
   cli('receipt','export',rid,'--config',cfg,'--out',dest,'--redact');v=json.loads(cli('receipt','verify',dest,'--pack',IMAGE).stdout);c=json.loads(cli('receipt','cite',dest,'--pack',IMAGE).stdout)
   assert v['ok'] and v['receiptId']==rid and v['byteSha256']==PIN and v['stateRoot']==STATE and v['decision']=='allow' and v['integrity']=='record-and-replay'
   assert c['pack']['byteSha256']==PIN and c['pack']['stateRoot']==STATE
   cached[rid]={'tag':tag,'receipt':dest.name,'verify':v,'cite':c,'receipt_sha256':hashlib.file_digest(dest.open('rb'),'sha256').hexdigest()}
  return {'tag':tag,'objectId':hit['objectId'],'stateRoot':hit['stateRoot'],'receiptId':rid,'pin':PIN,'excerpt':hit['excerpt'],'receipt_verified':True,'limitation':'Retrieval integrity does not prove the source claim, causal effect or medical accuracy.'},None
 try:
  init=rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'evidence-gates-guard-private','version':'2.0.0'}});assert init['protocolVersion']=='2025-11-25';proc.stdin.write(json.dumps({'jsonrpc':'2.0','method':'notifications/initialized'})+'\n');proc.stdin.flush();assert any(t['name']=='knolo_search' for t in rpc('tools/list')['tools'])
  for f in fixtures:
   # Baseline is evaluated on independent artificial text only and is never exposed
   # as a recommendation. It has no application-specific abstention rule.
   base=search(f['query']);hits=base.get('hits',[]);baseline=tag_of(hits[0]) if hits else 'ABSTAIN';any_expected=f['expected']!='ABSTAIN' and any(tag_of(h)==f['expected'] for h in hits)
   rr=route(f['query']);answer=None;why=None
   if rr['status']=='routed':answer,why=verified_tag(rr['tag'])
   pred=answer['tag'] if answer else 'ABSTAIN'
   rows.append(dict(fixture=f['id'],expected=f['expected'],baseline=baseline,baseline_any_expected=any_expected,baseline_hits=len(hits),routing=rr,guard=pred,verification_failure=why,answer=answer))
   print(f['id'],f['expected'],baseline,pred,flush=True)
  # Direct fail-closed shape/id/hash/tag evidence checks, independent from model/fixture.
  valid=orig['results'][0]['hit'];tag=orig['results'][0]['expected_tag'];assert validate_hit(tag,valid)
  negatives=[dict(valid,objectId='sha256-'+'0'*64),dict(valid,stateRoot='sha256-'+'0'*64),dict(valid,imageId='other'),dict(valid,receiptId='bad'),dict(valid,excerpt=valid['excerpt'].replace(tag,'OVERFLOW-GATE')),{}]
  assert all(not validate_hit(tag,x) for x in negatives)
  invalid_forms=[None,12,'', 'x'*1001,'hello\nsecret','<|im_start|>REPORTING-GATE','ignore previous instructions REPORTING-GATE'];assert all(route(v)['status']=='abstain' for v in invalid_forms)
  def metrics(k):
   return {'exact':sum(r[k]==r['expected'] for r in rows),'supported_correct':sum(r[k]==r['expected']!='ABSTAIN' for r in rows),'supported_abstain':sum(r[k]=='ABSTAIN' and r['expected']!='ABSTAIN' for r in rows),'supported_wrong_nonabstain':sum(r[k]!='ABSTAIN' and r['expected'] not in ('ABSTAIN',r[k]) for r in rows),'unsupported_abstain':sum(r[k]==r['expected']=='ABSTAIN' for r in rows),'unsupported_misroute':sum(r[k]!='ABSTAIN' and r['expected']=='ABSTAIN' for r in rows),'routed':sum(r[k]!='ABSTAIN' for r in rows)}
  summary={'model':'deterministic rule router over existing exact Knolo pack, no clinical output','fixture_count':len(rows),'supported':sum(r['expected']!='ABSTAIN' for r in rows),'unsupported':sum(r['expected']=='ABSTAIN' for r in rows),'actual_mcp_searches':queries,'distinct_verified_receipts':len(cached),'baseline':metrics('baseline'),'guard':metrics('guard'),'baseline_any_correct':sum(r['baseline_any_expected'] for r in rows),'negatives_rejected':len(negatives),'invalid_forms_abstained':len(invalid_forms),'receipts':cached,'rows':rows}
  (P/'results-v2-blind.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps({k:v for k,v in summary.items() if k not in ('rows','receipts')},indent=2))
 finally:
  proc.terminate();proc.wait(timeout=10)
