import unittest,time
import server as g
class DeanTest(unittest.TestCase):
    def setUp(self):
        self.r=g.room_create();self.a=g.join(self.r,'A','');self.b=g.join(self.r,'B','');g.advance(self.r)
    def test_private_and_not_student(self):
        r=self.r;self.assertEqual(g.view(r,None,True)['active'],2);self.assertIsNone(g.view(r,None,True)['me']);self.assertEqual(g.view(r,None,True)['deanPrivate']['correct'],r['round']['q'][3]);self.assertNotIn('deanPrivate',g.view(r,self.a));self.assertNotIn('deanPrivate',g.view(r));self.assertNotIn('correct',g.view(r)['round'])
    def test_powers(self):
        r=self.r;a=self.a;pid=a['id'];g.admin(r,{'action':'misconduct','pid':pid});self.assertEqual(g.gpa(a),3.75);self.assertEqual(a['violations'],1)
        g.admin(r,{'action':'pardon','pid':pid});self.assertEqual(g.gpa(a),4);self.assertEqual(a['violations'],0)
        with self.assertRaises(g.Error):g.admin(r,{'action':'pardon','pid':pid})
        g.admin(r,{'action':'hearing','pid':pid});self.assertTrue(r['paused']);self.assertTrue(g.view(r)['event']);self.assertEqual(r['powers']['hearing'],2)
        with self.assertRaises(g.Error):g.submit(r,a,{'version':r['version'],'choice':0,'wager':1})
        g.admin(r,{'action':'verdict','verdict':'fail'});self.assertIsNone(r['event']);self.assertFalse(r['paused']);self.assertEqual(g.gpa(a),3.75)
        g.admin(r,{'action':'pop','pid':pid});r['event']['deadline']=time.time()-1;g.tick(r);self.assertIsNone(r['event']);self.assertFalse(r['paused']);self.assertEqual(g.gpa(a),3.75)
        g.admin(r,{'action':'pause'});g.admin(r,{'action':'hearing','pid':pid});g.admin(r,{'action':'verdict','verdict':'neutral'});self.assertTrue(r['paused'])
    def test_judging_and_awards(self):
        r=self.r;g.start_course(r,'project');g.admin(r,{'action':'interference','text':'Unexpected audit'});self.assertEqual(g.view(r)['round']['complications'],['Unexpected audit']);self.assertNotIn('deanPrivate',g.view(r));g.advance(r)
        while r['phase']=='pitch':g.advance(r)
        t=r['round']['teams'][0];g.admin(r,{'action':'judge','version':r['version'],'team':t['id'],'rating':5});voter=next(p for p in [self.a,self.b] if p['id'] not in t['members']);g.submit(r,voter,{'version':r['version'],'votes':{t['id']:3}});g.advance(r);self.assertEqual(r['round']['result'][t['id']],70)
        g.start_course(r,'defense');g.advance(r);g.advance(r);g.admin(r,{'action':'judge','version':r['version'],'rating':4});g.advance(r);self.assertEqual(r['round']['result'],80)
        g.start_course(r,'final');g.admin(r,{'action':'award','award':g.DEAN_AWARDS[0],'pid':self.a['id']});self.assertEqual(g.view(r)['deanAwards'][g.DEAN_AWARDS[0]],self.a['id']);self.assertIn(self.a['id'],g.view(r)['awards'])
if __name__=='__main__':unittest.main()
