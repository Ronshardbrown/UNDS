import unittest
import server as g
class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.r=g.room_create(); self.ps=[g.join(self.r,str(i),'','My own major') for i in range(5)]
    def submit(self,p,**kw):g.submit(self.r,p,dict(version=self.r['version'],**kw))
    def start(self,c):g.start_course(self.r,c);g.advance(self.r)
    def test_readiness_and_early_trivia(self):
        r=self.r;g.advance(r);self.assertEqual(r['phase'],'intro');self.assertIsNone(r['deadline']);self.assertNotIn('correct',g.view(r)['rules'])
        with self.assertRaises(g.Error):self.submit(self.ps[0],ready=True,demo=0)
        for p in self.ps[:-1]:self.submit(p,ready=True,demo=2)
        g.tick(r);self.assertEqual(r['phase'],'intro');self.ps[-1]['status']='withdrawn';g.tick(r);self.assertEqual(r['phase'],'question')
        for p in self.ps[:-1]:self.submit(p,choice=r['round']['q'][3],wager=2)
        g.tick(r);self.assertEqual(r['phase'],'reveal');self.assertIsNone(r['deadline'])
        for p in self.ps[:-1]:self.submit(p,ready=True)
        g.tick(r);self.assertEqual(r['phase'],'question')
    def test_shield(self):
        self.start('probation');r=self.r;rd=r['round'];rd['targets'][self.ps[0]['id']]=self.ps[1]['id'];rd['q']=('case',[('snitch',90,-25),('no',80,0),('no',70,0),('no',60,0)])
        for i,p in enumerate(self.ps):self.submit(p,choice=0 if i==0 else 1,shield=i==1)
        g.tick(r);self.assertEqual(rd['result'][self.ps[1]['id']]['blocked'],25);self.assertFalse(self.ps[1]['immunity'])
    def test_project(self):
        self.start('project');r=self.r;self.assertEqual(r['phase'],'gather');self.assertNotEqual(r['round']['teams'][0]['q'],r['round']['teams'][1]['q']);self.assertFalse(g.view(r,self.ps[0])['round']['question'])
        for p in self.ps:self.submit(p,ready=True)
        g.tick(r);self.assertEqual(r['phase'],'plan');self.assertTrue(g.view(r,self.ps[0])['round']['question']);self.assertFalse(g.view(r)['round']['question']);g.advance(r)
        while r['phase']=='pitch':g.advance(r)
        self.assertIsNone(r['deadline'])
        for p in self.ps:self.submit(p,votes={t['id']:4 for t in g.repair_teams(r) if p['id'] not in t['members']})
        g.tick(r);self.assertEqual(r['phase'],'reveal')
    def test_defense_and_final(self):
        self.start('defense');r=self.r;g.advance(r);g.advance(r);self.assertIsNone(r['deadline'])
        for p in self.ps:
            if p['id'] in r['round']['eligible']:self.submit(p,rating=5)
        g.tick(r);self.assertEqual(r['phase'],'reveal');self.ps[0]['grades']={'trivia':[10],'project':[10],'defense':[10]};self.ps[1]['grades']={'trivia':[90],'project':[90],'defense':[90]};g.start_course(r,'final');self.assertEqual(g.awards(r)[self.ps[0]['id']],'Expelled');self.assertEqual(g.awards(r)[self.ps[1]['id']],'Valedictorian');g.advance(r);self.assertEqual(r['phase'],'ranking');g.advance(r);self.assertEqual(r['phase'],'champion')
    def test_dean_private_and_powers(self):
        self.start('trivia');r=self.r;self.assertNotIn('deanPrivate',g.view(r));self.assertIn('correct',g.view(r,None,True)['deanPrivate']);g.admin(r,{'action':'misconduct','pid':self.ps[0]['id']});self.assertEqual(g.gpa(self.ps[0]),3.75);g.admin(r,{'action':'pardon','pid':self.ps[0]['id']});self.assertEqual(g.gpa(self.ps[0]),4)
if __name__=='__main__':unittest.main()
