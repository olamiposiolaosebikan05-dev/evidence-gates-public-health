"""Local two-stage evidence-card REVIEW, not proof that an inference is true.
Untrusted natural-language routing only proposes an interpretation; explicit
selection and a single-use confirmation are required before lookup.
"""
from dataclasses import dataclass
import hashlib,secrets,time
from gate_router_v2 import route
from gate_router import TAGS,normalize
SCOPE={
 'REPORTING-GATE':'Facility-period report completeness and timeliness, not service delivery.',
 'PERSONTIME-GATE':'Incidence proportion, person-time event rate and prevalence.',
 'AGEWEIGHT-GATE':'Age-standardized versus crude rate using a common reference.',
 'OVERFLOW-GATE':'Administrative vaccination coverage above 100% or denominator discrepancy.',
 'HEADCOUNT-GATE':'Modeled unserved headcount from a comparable population and coverage.',
 'WATERLEVEL-GATE':'At-least-basic versus safely managed JMP drinking-water service.',
 'CENSOR-GATE':'Published missing, suppressed or interval-valued numeric data.',
 'CAUSAL-GATE':'Aggregate association or before-after comparison without causal certainty.'}
assert set(SCOPE)==set(TAGS)
@dataclass(frozen=True)
class Draft:
 token:str; gate:str; question_digest:str; expires:float
class ReviewGateway:
 def __init__(self,lookup,clock=time.monotonic,token_factory=lambda:secrets.token_hex(16)):
  self._lookup=lookup;self._clock=clock;self._token=token_factory;self._current=None;self._question_digest=None;self._suggestions=();self._selectable=False
 def begin(self,question):
  self.cancel();r=route(question)
  try:q=normalize(question)
  except ValueError:return {'status':'refused','reason':'invalid text','suggestions':[]}
  if r['reason'].startswith('outside') or r['reason'].startswith('invalid'):return {'status':'refused','reason':'outside aggregate-method scope','suggestions':[]}
  self._question_digest=hashlib.sha256(q.encode()).hexdigest();self._suggestions=tuple(r['candidates']);self._selectable=True
  return {'status':'review_required','suggestions':list(self._suggestions),'catalog':SCOPE.copy(),'meaning':'Select one methodology card, not a claim of truth. Nothing retrieved yet.'}
 def choose(self,gate):
  self._current=None
  if not self._selectable or gate not in SCOPE:return {'status':'refused','reason':'no active question or valid explicit card selected'}
  t=self._token(); assert isinstance(t,str) and len(t)>=16
  self._current=Draft(t,gate,self._question_digest,self._clock()+120)
  return {'status':'confirm_required','token':t,'gate':gate,'scope':SCOPE[gate],'meaning':'Only this named card will be queried. Receipt authenticates retrieval, not correctness or clinical safety.'}
 def confirm(self,token,gate):
  d=self._current
  if d is None:return {'status':'refused','reason':'no pending review'}
  if self._clock()>d.expires:
   self.cancel();return {'status':'refused','reason':'expired review'}
  if not secrets.compare_digest(str(token),d.token) or gate!=d.gate:return {'status':'refused','reason':'confirmation does not match the selected card'}
  self.cancel() # consume before calling; ambiguous result never retried automatically
  try:v=self._lookup(d.gate)
  except Exception as e:return {'status':'refused','reason':'retrieval integrity or local runtime check failed; no answer'}
  if not isinstance(v,dict) or v.get('tag')!=d.gate or v.get('verified') is not True:return {'status':'refused','reason':'unverified or mismatched retrieval output'}
  return {'status':'verified_card','question_digest':d.question_digest,**v,'limitation':'A receipt does not establish source truth, clinical accuracy or a causal finding.'}
 def cancel(self):
  self._current=None;self._question_digest=None;self._suggestions=();self._selectable=False
