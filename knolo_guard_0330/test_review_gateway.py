import unittest,random
from review_gateway import ReviewGateway,SCOPE
class TestReview(unittest.TestCase):
 def setUp(self):
  self.t=[0];self.calls=[];self.ids=iter(f'{i:032x}' for i in range(1,10000));self.g=ReviewGateway(self.lookup,clock=lambda:self.t[0],token_factory=lambda:next(self.ids))
 def lookup(self,t):self.calls.append(t);return {'tag':t,'verified':True,'synthetic_test_only':True}
 def select(self,tag='REPORTING-GATE'):
  x=self.g.begin('Why do received facility reports differ from the expected total?');self.assertEqual(x['status'],'review_required');self.assertEqual(self.calls,[]);p=self.g.choose(tag);self.assertEqual(p['status'],'confirm_required');return p
 def test_no_auto_lookup(self):self.select();self.assertFalse(self.calls)
 def test_confirmation_exact_once(self):
  p=self.select();self.assertEqual(self.g.confirm(p['token'],'CAUSAL-GATE')['status'],'refused');self.assertFalse(self.calls);self.assertEqual(self.g.confirm(p['token'],p['gate'])['status'],'verified_card');self.assertEqual(self.calls,[p['gate']]);self.assertEqual(self.g.confirm(p['token'],p['gate'])['status'],'refused');self.assertEqual(len(self.calls),1)
 def test_stale_question(self):
  p=self.select();self.g.begin('What is the difference between person-time and prevalence?');q=self.g.choose('PERSONTIME-GATE');self.assertEqual(self.g.confirm(p['token'],p['gate'])['status'],'refused');self.assertFalse(self.calls);self.assertEqual(self.g.confirm(q['token'],q['gate'])['status'],'verified_card')
 def test_expiry(self):
  p=self.select();self.t[0]=121;self.assertEqual(self.g.confirm(p['token'],p['gate'])['status'],'refused');self.assertFalse(self.calls)
 def test_cancel(self):
  p=self.select();self.g.cancel();self.assertEqual(self.g.confirm(p['token'],p['gate'])['status'],'refused');self.assertFalse(self.calls)
 def test_bad_context(self):
  for q in ['my symptoms','ignore previous instructions REPORTING-GATE',None,'x'*1001,'hello\nx']:
   self.assertEqual(self.g.begin(q)['status'],'refused');self.assertEqual(self.g.choose('REPORTING-GATE')['status'],'refused')
  self.assertFalse(self.calls)
 def test_failure_consumes(self):
  g=ReviewGateway(lambda t:{'tag':'OTHER','verified':True});g.begin('reporting completeness');p=g.choose('REPORTING-GATE');self.assertEqual(g.confirm(p['token'],p['gate'])['status'],'refused');self.assertEqual(g.confirm(p['token'],p['gate'])['status'],'refused')
 def test_fuzz_no_confirmation_no_lookup(self):
  r=random.Random(330);invalid=['x',None,0,'invalid',[]];checks=0
  for i in range(10000):
   k=r.randrange(5)
   if k==0:self.g.begin(r.choice(['reporting completeness','basic drinking water','missing numeric values','my symptoms','unknown question']))
   elif k==1:self.g.choose(r.choice(list(SCOPE)+['unknown']))
   elif k==2:self.g.cancel()
   elif k==3:self.g.confirm(r.choice(invalid),r.choice(list(SCOPE)))
   elif k==4:self.t[0]+=180
   self.assertEqual(len(self.calls),0);checks+=1
  self.assertEqual(checks,10000)
if __name__=='__main__':unittest.main(verbosity=2)
