import unittest
import server as g
class V7(unittest.TestCase):
 def setUp(self):
  self.r=g.room_create();self.ps=[g.join(self.r,'Student '+str(i),'','M') for i in range(4)]
 def test_mission_private_and_ready(self):
  r=self.r;g.start_course(r,'trivia');m=r['missions'][0];p=r['players'][m['pid']];other=next(x for x in self.ps if x!=p)
  self.assertEqual(g.view(r,p)['mission']['title'],m['title']);self.assertNotIn('mission',g.view(r,other));self.assertNotIn('missionReveal',g.view(r));self.assertNotIn('deanPrivate',g.view(r));self.assertEqual(g.view(r,None,True)['deanPrivate']['missions'][0],m)
  g.submit(r,p,{'missionClaim':True});self.assertTrue(m['claimed']);self.assertEqual(r['phase'],'intro');self.assertEqual(r['ready'],{})
  g.admin(r,{'action':'missionVerdict','course':'trivia','verdict':'success'});self.assertEqual(p.get('adjustment',0),0)
  for x in self.ps:
   if x==p:g.submit(r,x,{'version':r['version'],'missionAck':True})
   g.submit(r,x,{'version':r['version'],'practice':True,'choice':0,'wager':1});g.submit(r,x,{'version':r['version'],'ready':True})
  g.tick(r);self.assertEqual(r['phase'],'countdown');g.start_course(r,'probation');self.assertNotEqual(r['missions'][1]['pid'],m['pid']);self.assertNotEqual(r['missions'][1]['title'],m['title'])
  with self.assertRaises(g.Error):g.submit(r,p,{'missionClaim':True})
  g.start_course(r,'final');self.assertNotIn('missionReveal',g.view(r));g.advance(r);self.assertEqual(p['adjustment'],.2);g.settle_missions(r);self.assertEqual(p['adjustment'],.2);g.advance(r);g.advance(r);self.assertEqual(r['phase'],'champion');r['deadline']=g.now()-1;g.advance(r);self.assertEqual(r['phase'],'missions');self.assertEqual(len(g.view(r)['missionReveal']),2)
 def test_award_window(self):
  r=self.r;p=self.ps[0];q=self.ps[1];p['positive_dean']=3;q['trouble']=5;g.start_course(r,'final');self.assertAlmostEqual(r['deadline']-g.now(),45,places=0);self.assertEqual(g.view(r,None,True)['deanPrivate']['recommendations']['Dean’s Favorite'],p['id']);self.assertEqual(g.view(r)['deanAwards'],{})
  g.admin(r,{'action':'award','award':'Dean’s Favorite','pid':q['id']});g.admin(r,{'action':'award','award':'Federal Liability of the Year','pid':''});r['deadline']=g.now()-1;g.tick(r);self.assertEqual(r['dean_awards']['Dean’s Favorite'],q['id']);self.assertNotIn('Federal Liability of the Year',r['dean_awards']);self.assertEqual(r['phase'],'personal')
 def test_personal_gpa_and_shield(self):
  r=self.r;g.start_course(r,'probation');g.advance(r);g.advance(r);rd=r['round'];rd['q']=g.PROBATION[0];a,b=self.ps[:2];rd['targets'][b['id']]=a['id'];g.submit(r,a,{'version':r['version'],'choice':2,'shield':True});g.submit(r,b,{'version':r['version'],'choice':1});g.advance(r);self.assertEqual(a['adjustment'],-.1);self.assertEqual(b['adjustment'],.1);self.assertEqual(rd['result'][a['id']]['blocked'],25);self.assertEqual(rd['result'][a['id']]['personal'],-.1)
 def test_team_four(self):
  r=self.r;g.start_course(r,'project');g.advance(r);g.advance(r);self.assertEqual(len(g.view(r)['round']['teams']),2);self.assertEqual([len(t['members']) for t in r['round']['teams']],[2,2]);g.advance(r);g.advance(r);self.assertEqual(g.view(r)['round']['pitch'],'1');team_b=r['round']['teams'][1]
  for pid in team_b['members']:r['players'][pid]['status']='disconnected'
  g.advance(r);g.advance(r);self.assertEqual(g.view(r)['round']['pitch'],'2');self.assertEqual(len(g.view(r)['round']['teams']),2);g.advance(r);g.advance(r);self.assertEqual(r['phase'],'vote')
 def test_question_counts(self):
  r=self.r;self.assertEqual(len(r['trivia']),10);self.assertEqual(len(r['probation']),6);self.assertEqual(len(g.TRIVIA),40);self.assertEqual(len(g.DEFENSE),30);self.assertEqual(len(g.PROJECTS),12);self.assertEqual(len(g.PROBATION),24)
if __name__=='__main__':unittest.main()
