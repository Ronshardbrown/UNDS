import unittest
import server as g

class FinalPolish(unittest.TestCase):
 def setUp(self):
  self.r=g.room_create(); self.ps=[g.join(self.r,'Student '+str(i),'','Major') for i in range(4)]
 def submit(self,p,**kw):g.submit(self.r,p,dict(version=self.r['version'],**kw))
 def test_practice_trivia_private_and_ungraded(self):
  r=self.r;g.start_course(r,'trivia');m=r['missions'][0];p=r['players'][m['pid']];other=next(x for x in self.ps if x!=p)
  with self.assertRaises(g.Error):self.submit(p,practice=True,choice=1,wager=2)
  self.submit(p,missionAck=True)
  with self.assertRaises(g.Error):self.submit(p,ready=True)
  self.assertNotIn('correct',g.view(r,p)['practice']);self.assertNotIn('practice',g.view(r));self.assertNotIn('mission',g.view(r,other))
  self.submit(p,practice=True,choice=1,wager=2)
  self.assertEqual(g.view(r,p)['practice']['result'][p['id']]['points'],100);self.assertNotIn('result',g.view(r,other)['practice']);self.assertEqual(p['grades'],{});self.assertEqual(p['stats']['right'],0);self.assertEqual(g.gpa(p),4)
  with self.assertRaises(g.Error):self.submit(p,practice=True,choice=0,wager=0)
  self.submit(p,ready=True);self.assertEqual(r['phase'],'intro')
 def test_practice_probation_does_not_spend_shield(self):
  r=self.r;g.start_course(r,'probation');p=r['players'][r['missions'][0]['pid']];self.submit(p,missionAck=True);self.submit(p,practice=True,choice=0,shield=True)
  result=g.view(r,p)['practice']['result'][p['id']];self.assertEqual(result['blocked'],25);self.assertEqual(result['personal'],-.1);self.assertTrue(p['immunity']);self.assertEqual(p['grades'],{});self.assertEqual(g.gpa(p),4);self.assertNotIn('adjustment',p)
 def test_no_practice_other_courses(self):
  for c in ('project','defense'):
   g.start_course(self.r,c)
   for p in self.ps:
    v=g.view(self.r,p);self.assertNotIn('practice',v)
    if v.get('mission'):self.submit(p,missionAck=True)
    self.submit(p,ready=True)
   g.tick(self.r);self.assertEqual(self.r['phase'],'countdown')
 def test_each_team_gets_preparation(self):
  r=self.r;g.start_course(r,'project');g.advance(r);g.advance(r);g.advance(r);g.advance(r)
  for tid in ('1','2'):
   self.assertEqual(r['phase'],'pitchprep');self.assertAlmostEqual(r['deadline']-g.now(),15,places=0);self.assertEqual(g.view(r)['round']['pitch'],tid);g.advance(r);self.assertEqual(r['phase'],'pitch');self.assertAlmostEqual(r['deadline']-g.now(),60,places=0);g.advance(r)
  self.assertEqual(r['phase'],'vote');self.assertIsNone(r['deadline'])
if __name__=='__main__':unittest.main()
