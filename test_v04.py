import unittest
import server as g
class Tests(unittest.TestCase):
 def setUp(self):
  self.r=g.room_create();self.ps=[g.join(self.r,str(i),'','Major') for i in range(5)]
 def submit(self,p,**kw):g.submit(self.r,p,dict(version=self.r['version'],**kw))
 def start(self,c):g.start_course(self.r,c);g.advance(self.r);g.advance(self.r)
 def test_ready(self):
  r=self.r;g.advance(r);self.assertEqual(r['phase'],'intro')
  for p in self.ps:
   if g.view(r,p).get("mission"):self.submit(p,missionAck=True)
   self.submit(p,practice=True,choice=0,wager=1);self.submit(p,ready=True)
  g.tick(r);self.assertEqual(r['phase'],'countdown');self.assertAlmostEqual(r['deadline']-g.now(),3,places=0)
  r['deadline']=g.now()-1;g.tick(r);self.assertEqual(r['phase'],'question')
  for p in self.ps:self.submit(p,choice=r['round']['q'][3],wager=2)
  g.tick(r);self.assertEqual(r['phase'],'reveal');self.assertIsNone(r['deadline'])
 def test_gpa(self):
  p=self.ps[0];p['grades']={'trivia':[100],'probation':[100],'project':[50],'defense':[0]};self.assertEqual(g.gpa(p),2.13)
 def test_probation(self):
  self.start('probation');r=self.r;rd=r['round'];rd['targets'][self.ps[0]['id']]=self.ps[1]['id'];rd['q']=('case',[('target',90,-25),('safe',80,0),('all',100,-10,'all'),('safe',60,0)])
  for i,p in enumerate(self.ps):self.submit(p,choice=0 if i==0 else 2 if i==2 else 1,shield=i==1)
  g.tick(r);self.assertEqual(r['phase'],'reveal');self.assertIsNone(r['deadline']);v=g.view(r,self.ps[1])['round']['result'];self.assertEqual(list(v),[self.ps[1]['id']]);me=v[self.ps[1]['id']];self.assertEqual(me['blocked'],35);self.assertEqual(me['points'],80);self.assertEqual(len(me['penalties']),2);self.assertNotIn('sources',me);self.assertEqual(g.view(r)['round']['result'],{});self.assertFalse(self.ps[1]['immunity'])
  for p in self.ps:self.submit(p,ready=True)
  g.tick(r);self.assertEqual(r['phase'],'question')
 def test_teams(self):
  self.start('project');r=self.r;rd=r['round'];self.assertEqual(sorted(len(t['members']) for t in rd['teams']),[2,3]);self.assertEqual(len(r['projects']),1);self.assertEqual(len({t['q'][0] for t in rd['teams']}),2)
  for p in self.ps:self.submit(p,ready=True)
  g.tick(r);self.assertEqual(r['phase'],'plan');g.advance(r)
  while r['phase'] in ('pitchprep','pitch'):g.advance(r)
  self.assertIsNone(r['deadline']);
  for p in self.ps:self.submit(p,votes={t['id']:4 for t in rd['teams'] if p['id'] not in t['members']})
  g.tick(r);self.assertEqual(r['phase'],'reveal');g.advance(r);self.assertEqual(r['phase'],'standings');g.advance(r);self.assertEqual(r['course'],'defense')
 def test_defense(self):
  self.start('defense');r=self.r;self.assertAlmostEqual(r['deadline']-g.now(),15,places=0);g.advance(r);self.assertAlmostEqual(r['deadline']-g.now(),60,places=0);g.advance(r);self.assertIsNone(r['deadline'])
  for p in self.ps:
   if p['id'] in r['round']['eligible']:self.submit(p,rating=5)
  g.tick(r);self.assertEqual(r['phase'],'vote');g.admin(r,{'action':'skipjudge'});g.tick(r);self.assertEqual(r['phase'],'reveal')
 def test_single_team(self):
  for p in self.ps[2:]:p['status']='withdrawn'
  self.start('project');r=self.r;self.assertEqual(len(r['round']['teams']),1);g.advance(r);g.advance(r);g.advance(r);g.advance(r);g.tick(r);self.assertEqual(r['phase'],'vote');g.admin(r,{'action':'judge','team':'1','rating':4,'version':r['version']});g.tick(r);self.assertEqual(r['phase'],'reveal')
if __name__=='__main__':unittest.main()
