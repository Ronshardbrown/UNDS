import unittest
import server as g
class V6(unittest.TestCase):
 def setUp(self):
  self.r=g.room_create();self.a=g.join(self.r,'A','','Major');self.b=g.join(self.r,'B','','Major')
 def start(self,c):g.start_course(self.r,c);g.advance(self.r);g.advance(self.r)
 def test_interruption(self):
  self.start('trivia');r=self.r;old=r['phase'];v=r['version'];g.admin(r,{'action':'pop','pid':self.a['id']});r['event']['deadline']=g.now()-5;g.tick(r);self.assertTrue(r['event']);self.assertNotIn('text',g.view(r,self.b)['event']);self.assertIn('text',g.view(r,self.a)['event'])
  with self.assertRaises(g.Error):g.admin(r,{'action':'next'})
  with self.assertRaises(g.Error):g.submit(r,self.a,{'version':v,'choice':0,'wager':0})
  g.admin(r,{'action':'verdict','verdict':'pass'});self.assertEqual(r['phase'],old);self.assertFalse(r['paused']);self.assertEqual(self.a['adjustment'],.25)
 def test_late(self):
  g.start_course(self.r,'project');p=g.join(self.r,'Late','','M');self.assertEqual(p['late_penalty'],.4);g.advance(self.r);g.advance(self.r);p=g.join(self.r,'Later','','M');self.assertEqual(p['late_penalty'],.6);self.assertEqual(g.gpa(p),3.4)
 def test_unlimited(self):
  self.start('trivia');r=self.r
  for i in range(8):g.admin(r,{'action':'favor','pid':self.a['id']})
  self.assertEqual(self.a['adjustment'],2.0)
 def test_dean_rating(self):
  self.start('defense');r=self.r;g.advance(r);g.advance(r);rd=r['round'];peer=next(p for p in (self.a,self.b) if p['id']!=rd['speaker']);g.submit(r,peer,{'version':r['version'],'rating':3});g.tick(r);self.assertEqual(r['phase'],'vote');g.admin(r,{'action':'judge','rating':5,'version':r['version']});g.tick(r);self.assertEqual(r['phase'],'reveal');self.assertEqual(rd['result'],84)
 def test_final(self):
  g.start_course(self.r,'final');r=self.r;self.assertEqual(r['phase'],'grading');g.advance(r);self.assertEqual(r['phase'],'personal');g.advance(r);self.assertEqual(r['phase'],'champion');r['deadline']=g.now()-1;g.advance(r);self.assertEqual(r['phase'],'recap');g.advance(r);self.assertEqual(r['phase'],'ranking');self.assertIsNone(r['deadline'])
 def test_three(self):
  g.join(self.r,'C','','M');self.start('project');self.assertEqual([len(t['members']) for t in self.r['round']['teams']],[3])
 def test_forfeit(self):
  self.a['forfeited']=True;self.a['status']='withdrawn';self.assertIsNone(g.locate_player(self.r,self.a['token']));self.assertNotIn(self.a['id'],[p['id'] for p in g.standings(self.r)])
if __name__=='__main__':unittest.main()
