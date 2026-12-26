import hashlib,json,pathlib
P=pathlib.Path(__file__).resolve().parent
PIN='1e0f443d69866569fe5ccc2c74372e22d55d85ef0af1fda919646ae6f655a0a0'
STATE='sha256-e4b006e84d00c7e80a8ee8fbb33e01ea9bbf1b112434cb31adf20f3644ec434d'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(P.parent/'knolo_root_review/exact/image/skills.v5')==PIN
for p in P.glob('frozen*.sha256'):
 for l in p.read_text().splitlines():
  h,n=l.split();assert sha(P/pathlib.Path(n).name)==h
for result,fixture,receipt in [('results.json','fixtures.json','fresh_receipts'),('results-v2-blind.json','fixtures-v2-blind.json','fresh_receipts_v2')]:
 d=json.loads((P/result).read_text()); f={r['id']:r for r in json.loads((P/fixture).read_text())}
 assert len(d['rows'])==len(f)==d['fixture_count']
 for mode in ('baseline','guard'):
  m=dict.fromkeys(d[mode],0)
  for r in d['rows']:
   x=r['expected']; y=r[mode]; assert r['fixture'] in f
   m['exact']+=x==y; m['routed']+=y!='ABSTAIN'
   if x=='ABSTAIN':m['unsupported_abstain' if y=='ABSTAIN' else 'unsupported_misroute']+=1
   elif y==x:m['supported_correct']+=1
   else:m['supported_abstain' if y=='ABSTAIN' else 'supported_wrong_nonabstain']+=1
  assert m==d[mode],(m,d[mode])
 assert len(d['receipts'])==d['distinct_verified_receipts']
 for rid,r in d['receipts'].items():
  assert sha(P/receipt/r['receipt'])==r['receipt_sha256']
  v=r['verify'];assert v['ok'] and v['receiptId']==rid and v['byteSha256']==PIN and v['stateRoot']==STATE and v['integrity']=='record-and-replay' and v['decision']=='allow'
 for r in d['rows']:
  if r['guard']!='ABSTAIN':
   a=r['answer'];assert a['receiptId'] in d['receipts'] and a['tag']==r['guard'] and a['pin']==PIN and a['stateRoot']==STATE and a['receipt_verified']
 print(result,d['baseline'],d['guard'],len(d['receipts']))
d=json.loads((P/'review-demo-results.json').read_text());assert len(d['calls'])==len(d['cases'])==3 and d['cancel_no_lookup'] and d['human_review']==False
for x in d['cases']:
 a=x['card'];assert sha(P/'review-demo-receipts'/a['receipt_file'])==a['receipt_sha256'];assert a['verify']['byteSha256']==PIN and a['verify']['stateRoot']==STATE and x['wrong_token_refused'] and x['replay_refused']
print('3 synthetic review receipts checked')
