import unittest, time
import server as g
class GameTest(unittest.TestCase):
    def test_full_semester(self):
        r=g.room_create();p=[g.join(r,'Student '+str(i),'') for i in range(6)];g.advance(r)
        self.assertEqual(r['course'],'trivia');self.assertEqual(len(r['trivia']),10)
        self.assertNotIn('correct',g.view(r,p[0],True)['round'])
        late=g.join(r,'Late arrival','');self.assertFalse(g.view(r,late)['round']['eligible'])
        p[5]['status']='withdrawn';self.assertEqual(g.view(r)['round']['expected'],5)
        g.submit(r,p[0],{'version':r['version'],'choice':r['round']['q'][3],'wager':2});g.advance(r)
        self.assertEqual(g.view(r,p[0])['round']['result'][p[0]['id']]['points'],100)
        g.advance(r);self.assertTrue(g.view(r,late)['round']['eligible'])
        while r['course']=='trivia':g.advance(r)
        self.assertEqual(r['course'],'probation');g.submit(r,p[0],{'version':r['version'],'choice':0,'shield':True});g.advance(r);self.assertFalse(p[0]['immunity'])
        while r['course']=='probation':g.advance(r)
        self.assertEqual(r['course'],'project');self.assertIsNone(g.view(r)['round']['role']);self.assertIsNotNone(g.view(r,p[0])['round']['role'])
        team=next(t for t in r['round']['teams'] if p[0]['id'] in t['members']);g.submit(r,p[0],{'version':r['version'],'text':'A plan'});self.assertEqual(team['submission'],'A plan');self.assertEqual(next(t for t in g.view(r)['round']['teams'] if t['id']==team['id'])['submission'],'')
        g.advance(r);self.assertEqual(r['phase'],'pitch')
        while r['phase']=='pitch':g.advance(r)
        self.assertEqual(r['phase'],'vote')
        for x in p[:5]+[late]:
            votes={t['id']:4 for t in g.repair_teams(r) if x['id'] not in t['members']};g.submit(r,x,{'version':r['version'],'votes':votes})
        g.advance(r);self.assertEqual(r['phase'],'reveal');self.assertTrue(all(v==80 for v in r['round']['result'].values()))
        while r['course']=='project':g.advance(r)
        self.assertEqual(r['course'],'defense');self.assertEqual(g.view(r)['round']['topic'],'');speaker=r['players'][r['round']['speaker']];self.assertTrue(g.view(r,speaker)['round']['topic']);g.advance(r);g.advance(r);voter=next(x for x in p[:5]+[late] if x!=speaker);g.submit(r,voter,{'version':r['version'],'rating':5});g.advance(r);self.assertEqual(r['round']['result'],100)
        while r['course']=='defense':g.advance(r)
        self.assertEqual(r['course'],'final');self.assertEqual(len(g.view(r)['awards']),7);self.assertTrue(g.view(r)['song'])
    def test_timer_and_security(self):
        r=g.room_create();a=g.join(r,'A','');b=g.join(r,'B','');g.advance(r);g.admin(r,{'action':'pause'});self.assertTrue(r['paused']);g.admin(r,{'action':'extend'});g.admin(r,{'action':'pause'});self.assertFalse(r['paused']);self.assertGreater(r['deadline']-time.time(),55)
        with self.assertRaises(g.Error):g.host_auth(r,'bad')
        a['seen']=time.time()-100;g.tick(r);self.assertEqual(a['status'],'disconnected');a['status']='active';a['seen']=time.time();self.assertTrue(g.available(r,a['id']))
        r['deadline']=time.time()-1;g.tick(r);self.assertEqual(r['phase'],'reveal')
if __name__=='__main__':unittest.main()
