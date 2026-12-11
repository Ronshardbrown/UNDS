"""Browser renderer regression using real server state; no network navigation required."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import server as g
html=Path('public/index.html').read_text().replace('<script src="/app.js" defer></script>','').replace('<link rel="stylesheet" href="/style.css">','<style>'+Path('public/style.css').read_text()+'</style>')
js=Path('public/app.js').read_text()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);pages=[];errors=[]
 for mode,size in [('student',(390,844)),('student',(390,844)),('admin',(1100,800)),('tv',(1920,1080))]:
  pg=b.new_page(viewport={'width':size[0],'height':size[1]});pg.on('pageerror',lambda e:errors.append(str(e)));pg.set_content(html);pg.evaluate("Object.defineProperty(window,'localStorage',{value:{getItem:()=>null,setItem:()=>{},removeItem:()=>{}}});window.setInterval=()=>0");pg.add_script_tag(content=js);pg.evaluate('(m)=>{mode=m}',mode);pages.append(pg)
 r=g.room_create();ps=[g.join(r,'Ron','','M'),g.join(r,'Paul','','M')];g.start_course(r,'defense');g.advance(r)
 def paint():
  for i,pg in enumerate(pages):
   v=g.view(r,ps[i] if i<2 else None,i==2);pg.evaluate('(v)=>{state=v;state.receivedAt=Date.now()/1000;render(true)}',v)
   assert pg.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'),('overflow',i,r['phase'])
 paint();assert pages[0].locator('#countdown').inner_text() in ('3','2');g.advance(r)
 for j in range(2):
  paint();speaker=0 if r['round']['speaker']==ps[0]['id'] else 1;peer=1-speaker
  assert pages[speaker].locator('.stage h1').inner_text()==r['round']['q'][0];assert 'preparing' in pages[peer].locator('.stage h1').inner_text()
  g.advance(r);paint();assert 'you have the floor' in pages[speaker].locator('.stage .kicker').inner_text().lower();assert pages[2].get_by_text('Dean’s judging panel').count()==1
  g.admin(r,{'action':'judge','rating':5,'version':r['version']});g.advance(r);paint();assert pages[peer].locator('#timer').is_hidden();pages[peer].locator('[data-act="rate:defense:4"]').click();assert pages[peer].locator('[data-act="rate:defense:4"]').get_attribute('class')=='btn ';g.submit(r,ps[peer],{'version':r['version'],'rating':4});g.tick(r);paint();assert '92' in pages[speaker].locator('.bigpoints').inner_text();g.advance(r)
 # Confidential prompt only in selected student's intro; Dean sees mission; TV sees neither.
 g.start_course(r,'trivia');paint();chosen=0 if r['missions'][-1]['pid']==ps[0]['id'] else 1
 assert pages[chosen].locator('.missionmodal').count()==1
 assert pages[1-chosen].locator('.missionmodal').count()==0
 assert pages[2].get_by_text('Teacher’s Pet Program').count()==1
 assert pages[3].locator('.missionmodal').count()==0
 # Intervention takes over and stays open after time expires; standings and finale render.
 g.start_course(r,'trivia');g.advance(r);g.advance(r);g.admin(r,{'action':'pop','pid':ps[0]['id']});paint()
 assert pages[0].locator('.interruption').count()==1
 assert 'Class is on hold' in pages[1].locator('.stage h1').inner_text()
 assert pages[3].locator('.interruption').count()==1
 assert pages[2].locator('.verdicttop').count()==1
 g.admin(r,{'action':'verdict','verdict':'neutral'});paint()
 for i in range(7):g.join(r,'Student '+str(i+3),'','M')
 g.next_course(r);paint()
 assert pages[3].locator('.standingstage').count()==1
 for ph in ('grading','personal','champion','missions','recap','ranking'):
  if ph=='grading':g.start_course(r,'final')
  else:
   if r['phase']=='champion':r['deadline']=g.now()-1
   g.advance(r)
  paint()
  assert r['phase']==ph
  if ph=='grading':
   assert pages[2].locator('[data-award-index]').count()==6
   assert 'Final grades' in pages[0].locator('.stage h1').inner_text()
  if ph=='missions':assert pages[3].get_by_text('You’ve been played.').count()==1
  if ph=='ranking':assert pages[3].locator('.rank').first.inner_text()=='🥇'
  assert pages[3].locator('.stage').count()==1
  assert pages[3].evaluate('document.documentElement.scrollHeight<=window.innerHeight+8'),('tv vertical overflow',ph,pages[3].evaluate('document.documentElement.scrollHeight'))
 assert not errors,errors
 print('Chromium renderer: two complete dissertation presentations, 2 phone layouts, Dean, TV, countdown, actual rating selection and reveal passed. Network requests not tested by browser.')
 b.close()
