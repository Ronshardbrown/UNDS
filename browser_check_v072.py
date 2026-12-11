from pathlib import Path
from playwright.sync_api import sync_playwright
import server as g
html=Path('public/index.html').read_text().replace('<script src="/app.js" defer></script>','').replace('<link rel="stylesheet" href="/style.css">','<style>'+Path('public/style.css').read_text()+'</style>')
js=Path('public/app.js').read_text()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);errors=[]
 def page(mode,size):
  p=b.new_page(viewport=dict(width=size[0],height=size[1]));p.set_default_timeout(3000);p.on('pageerror',lambda e:errors.append(str(e)));p.set_content(html);p.evaluate("Object.defineProperty(window,'localStorage',{value:{getItem:()=>null,setItem:()=>{},removeItem:()=>{}}});window.setInterval=()=>0");p.add_script_tag(content=js);p.evaluate('(m)=>{mode=m}',mode);return p
 student=page('student',(390,844));other=page('student',(390,844));dean=page('admin',(1000,800));tv=page('tv',(1920,1080))
 r=g.room_create();ps=[g.join(r,'Student '+str(i),'','M') for i in range(4)]
 def paint(pg,p=None,host=False):
  v=g.view(r,p,host);pg.evaluate('(v)=>{state=v;state.receivedAt=Date.now()/1000;render(true)}',v)
  assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 def submit(p,**kw):g.submit(r,p,dict(version=r['version'],**kw))
 for c in ('trivia','probation'):
  g.start_course(r,c);m=r['missions'][-1];p=r['players'][m['pid']];q=next(x for x in ps if x!=p)
  paint(student,p);paint(other,q);paint(dean,None,True);paint(tv)
  assert student.locator('.missionmodal').count()==1 and other.locator('.missionmodal').count()==0 and tv.locator('.missionmodal').count()==0
  assert student.get_by_text('Start ungraded practice').count()==0
  submit(p,missionAck=True);paint(student,p)
  assert student.locator('.missionfloat').count()==1
  student.locator('[data-act="practiceStart"]').click();assert student.locator('.practicebanner').count()==1
  student.locator('[data-act="choice:1"]').click();assert student.locator('[data-act="practiceLock"]').count()==1
  submit(p,practice=True,choice=1,wager=2,shield=True);paint(student,p)
  assert student.get_by_text('I’m ready',exact=True).count()==1 and student.locator('.practicebanner').count()==1
  student.locator('[data-act="missionOpen"]').click();assert student.locator('.missionmodal').count()==1;student.locator('[data-act="missionClose"]').click()
  g.admin(r,dict(action='missionVerdict',course=c,verdict='success'));paint(dean,None,True);assert dean.get_by_text('No current mission awaiting a decision.').count()==1;assert dean.get_by_text('Mission history',exact=False).count()==1
 g.start_course(r,'project');p=ps[0];m=g.view(r,p).get('mission')
 if m:submit(p,missionAck=True)
 paint(student,p);assert student.locator('[data-act="ready"]').count()==1;assert student.locator('[data-act="practiceStart"]').count()==0
 g.advance(r);g.advance(r);g.advance(r);g.advance(r)
 for t in ('1','2'):
  paint(tv);paint(student,p);assert tv.locator('#pitchCountdown').count()==1 and student.locator('#pitchCountdown').count()==1;g.advance(r);g.advance(r)
 g.start_course(r,'defense');m=g.view(r,p).get('mission')
 if m:submit(p,missionAck=True)
 paint(student,p);assert student.locator('[data-act="ready"]').count()==1 and student.locator('[data-act="practiceStart"]').count()==0
 g.start_course(r,'final');g.setphase(r,'recap',18)
 for i,a in enumerate(g.DEAN_AWARDS):r['dean_awards'][a]=ps[i%4]['id']
 # Use max-size realistic recap with long award labels for layout stress test.
 v=g.view(r);v['recap']=[dict(title=t,id=ps[i%4]['id'],reason='Based on gameplay performance') for i,t in enumerate(['Most Wanted by Student Conduct','Most Likely to Have Ordered Another Round','Most Likely to Betray the Group Chat','Best Corporate Spin','Most Convincing Academic Menace'])]
 for pg in (tv,student):
  pg.evaluate('(v)=>{state=v;state.receivedAt=Date.now()/1000;render(true)}',dict(v,me=g.player_public(ps[0])) if pg==student else v)
  assert pg.locator('.awardbubble').count()==11
  assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert tv.evaluate('document.documentElement.scrollHeight<=innerHeight+8'),tv.evaluate('document.documentElement.scrollHeight')
 assert not errors,errors
 print('V7.2 Chromium renderer: private mission popup, practice controls/results, Dean history, no-practice courses, two team countdowns and 11 award bubbles passed.')
 b.close()
