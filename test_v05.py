import unittest, tempfile, os, json
from pathlib import Path
import server as g
class Stability(unittest.TestCase):
 def test_full_semesters(self):
  for n in (2,9):
   r=g.room_create();ps=[g.join(r,f'Student {i+1}','','Test') for i in range(n)];g.advance(r);steps=0
   while r['course']!='final':
    steps+=1;self.assertLess(steps,150);c,ph=r['course'],r['phase'];rd=r['round'] or {};v=r['version']
    for p in ps:
     st=g.view(r,p);self.assertEqual(st['phase'],ph);self.assertEqual(st['version'],v)
     if ph in ('intro','gather') or ph=='reveal' and c in ('trivia','probation'):
      if p['id'] in g.required(r):
       if ph=='intro':
        if st.get('mission'):g.submit(r,p,{'version':v,'missionAck':True})
        if c in ('trivia','probation'):g.submit(r,p,{'version':v,'practice':True,'choice':0,'wager':1})
       g.submit(r,p,{'version':v,'ready':True})
     elif ph=='question':g.submit(r,p,{'version':v,'choice':0,'wager':1})
     elif ph=='vote' and p['id'] in g.required(r):
      d={'version':v,'rating':4} if c=='defense' else {'version':v,'votes':{t['id']:4 for t in rd['teams'] if p['id'] not in t['members']}}
      g.submit(r,p,d)
    if c=='project' and ph=='vote' and len(rd['teams'])==1:g.admin(r,{'action':'judge','team':'1','rating':4,'version':v})
    if c=='defense' and ph=='speak':g.admin(r,{'action':'judge','rating':5,'version':v})
    if ph=='vote':self.assertIsNone(r['deadline'])
    if ph=='prep':self.assertAlmostEqual(r['deadline']-g.now(),15,places=0)
    if ph=='speak':self.assertAlmostEqual(r['deadline']-g.now(),60,places=0)
    g.advance(r)
   self.assertTrue(all(len(p['grades'])==4 and len(p['grades']['defense'])==1 for p in ps))
 def test_persistence(self):
  old=g.STATE_FILE;oldrooms=g.ROOMS.copy()
  try:
   with tempfile.TemporaryDirectory() as tmp:
    g.STATE_FILE=str(Path(tmp)/'rooms.json');g.ROOMS.clear();r=g.room_create();p=g.join(r,'Student','','Major');g.join(r,'Other','','Major');g.start_course(r,'defense');g.advance(r);g.advance(r);r['saved_at']=g.now();g.persist();code=r['code'];tok=p['token'];g.ROOMS.clear();g.restore();rest=g.ROOMS[code];self.assertTrue(rest['paused']);self.assertEqual(rest['phase'],'prep');self.assertEqual(g.locate_player(rest,tok)['major'],'Major');self.assertGreater(rest['remaining'],13)
  finally:g.STATE_FILE=old;g.ROOMS.clear();g.ROOMS.update(oldrooms)
 def test_rehearsal(self):
  r=g.room_create();g.admin(r,{'action':'rehearse9'});self.assertEqual(len(g.active(r)),9);g.advance(r);r['phase_at']=g.now()-3;g.tick(r);self.assertEqual(r['phase'],'countdown')
 def test_departure_and_late(self):
  r=g.room_create();a=g.join(r,'A','','M');b=g.join(r,'B','','M');g.start_course(r,'defense');g.advance(r);g.advance(r);speaker=r['round']['speaker'];r['players'][speaker]['status']='withdrawn';late=g.join(r,'Late','','M');g.advance(r);self.assertNotEqual(r['round']['speaker'],speaker);self.assertIn(late['id'],r['defense_queue'])
if __name__=='__main__':unittest.main()
