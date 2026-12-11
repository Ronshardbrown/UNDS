"""UNDS party server. Single process, in-memory rooms. Python 3.10+."""
import os, json, time, secrets, random, re, io, base64, threading, urllib.parse, hashlib
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from content import TRIVIA, PROBATION, PROJECTS, ROLES, DEFENSE, MAJORS, SONG
ROOT=Path(__file__).parent/'public'
ROOMS={}; LOCK=threading.RLock(); RNG=random.SystemRandom()
STATE_FILE=os.environ.get('UNDS_STATE_FILE','')
def persist():
    if not STATE_FILE:return
    path=Path(STATE_FILE);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(ROOMS,ensure_ascii=False,default=lambda o:list(o) if isinstance(o,set) else str(o)));os.chmod(tmp,0o600);os.replace(tmp,path)
def restore():
    if not STATE_FILE or not Path(STATE_FILE).exists():return
    data=json.loads(Path(STATE_FILE).read_text())
    for r in data.values():
        r['major_suggestion_sets']={tuple(x) for x in r.get('major_suggestion_sets',[])}
        # Pause timed phases after restart instead of skipping a presentation.
        if r.get('event'):r['event']['deadline']=time.time() # await the Dean's verdict after restart
        if r.get('deadline') is not None:r['remaining']=max(3,r['deadline']-r.get('saved_at',r['deadline']-15));r['deadline']=None;r['paused']=True
        for p in r['players'].values():p['seen']=time.time()
    ROOMS.update(data)

COURSES=['trivia','probation','project','defense']; LABELS={'lobby':'Orientation','trivia':'Academically Unqualified','probation':'Academic Probation','project':'The Group Project From Hell','defense':'The Dissertation Defense','final':'Commencement'}
CREDITS={'trivia':3,'probation':3,'project':4,'defense':5}
NUMBERS={'trivia':'GEN 101','probation':'ETH 303','project':'BUS 404','defense':'RES 505'}
DUR={'trivia':(30,12),'probation':(50,0),'project':(150,60,25,15),'defense':(15,60,22,10)}
POWERS={'hearing':3,'pardon':2,'favor':3,'misconduct':3,'pop':2,'interference':2}
DEAN_AWARDS=['Dean’s Favorite','Federal Liability of the Year','The Audacity Scholarship','Distinguished Bullshit Laureate','The Dean’s Accomplice','Honorary Doctorate']
SCRIPTS={'lobby':'Welcome to the University of No Damn Sense. Your admission was based entirely on your availability. We reviewed none of your records, and frankly, we don’t give a damn.','trivia':'Confidence is a renewable resource. Your points, however, are not.','probation':'This institution values integrity, unless compromising it improves our national ranking.','project':'You will now experience higher education’s greatest tragedy: being responsible for other people’s calendar availability.','defense':'The committee welcomes groundbreaking research, particularly if it was invented in the last fifteen seconds.','final':'Distinguished guests, questionable scholars and individuals who should have been expelled: somehow, we made it.'}
FOLLOWUPS=['Where the hell did you obtain this data?','Was your research funded by an institution or your imagination?','Is there a scholarly source for that, or are you just loud?','Would you publish this bullshit under your legal name?','What would you say to the people funding this nonsense?']
COMPLICATIONS=['Your CFO resigned via Instagram Live. Your budget has been cut by 60%.','Your largest investor wants a refund and a public apology. Revise the pitch.','Your spokesperson must include the phrase “financially irresponsible but spiritually aligned.”','Your competitor launched the same product for half the price. Explain why you deserve funding.']
POP_QUESTIONS=['In 20 seconds, explain why you deserve a scholarship using the words bankruptcy and excellence.','Pitch a course nobody should ever pay tuition for.','Give the university a new motto in ten words or fewer.','Explain why attendance should be an Olympic sport.']
class Error(Exception): pass
def need(condition,msg):
    if not condition: raise Error(msg)
def token(): return secrets.token_urlsafe(24)
def pick(items,n): return RNG.sample(items,min(n,len(items)))
def now(): return time.time()
def player_public(p): return dict(id=p['id'],name=p['name'],photo=p['photo'],major=p['major'],status=p['status'],gpa=gpa(p),courses=len(p['grades']),violations=p.get('violations',0),avatar=p.get('avatar','book'),latePenalty=p.get('late_penalty',0))
def gpa(p):
    vals=[(max(0,min(100,sum(v)/len(v))),CREDITS.get(c,3)) for c,v in p['grades'].items() if v]
    return round(max(0,min(4,(4*sum(v*w for v,w in vals)/sum(w for v,w in vals)/100 if vals else 4.0)+p.get('adjustment',0)-p.get('late_penalty',0))),2)
def active(r): return [p['id'] for p in r['players'].values() if p['status']=='active']
def available(r,pid): return pid in r['players'] and r['players'][pid]['status']=='active'
def grade(r,pid,course,value):
    if pid in r['players'] and not r['players'][pid].get('forfeited'): r['players'][pid]['grades'].setdefault(course,[]).append(max(0,min(100,value)))
def announce(r,s): r['announcement']=s;r['announcement_by_dean']=False;r['announcement_to_students']=False;r['announcement_at']=now();r['announcement_id']=r.get('announcement_id',0)+1
def setphase(r,phase,duration=0):
    r['phase']=phase;r['phase_at']=now();r['deadline']=now()+duration if duration else None;r['paused']=False;r['remaining']=None;r['version']+=1

def room_create():
    code=''.join(RNG.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))
    while code in ROOMS: code=''.join(RNG.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))
    r=dict(code=code,host=token(),players={},course='lobby',phase='lobby',deadline=None,paused=False,remaining=None,version=0,index=0,announcement='The university is accepting applications. The bar is refreshingly accessible.',trivia=[q for cat,n in [('trap',3),('general',2),('college',3),('hard',2)] for q in pick([q for q in TRIVIA if q[0]==cat],n)],probation=pick(PROBATION[:-4],3)+pick(PROBATION[-4:],3),projects=pick(PROJECTS,1),defense_queue=[],defense_done=[],defense_topics=pick(DEFENSE,len(DEFENSE)),round=None,allow_late=True,created=now())
    r.update(major_suggestion_sets=set(),announcement_at=now(),announcement_id=1,powers=POWERS.copy(),dean=dict(name='Dean Brown',photo=''),dean_awards={},event=None,history=[],dean_judges={}); RNG.shuffle(r['trivia']); RNG.shuffle(r['probation']); ROOMS[code]=r; return r

def join(r,name,photo,major=None):
    need(r['course']!='final' and (r['course']=='lobby' or r['allow_late']),'Enrollment is closed.')
    need(len([p for p in r['players'].values() if not p.get('forfeited')])<25,'The registrar has reached capacity.')
    name=' '.join(str(name).split())[:30];need(bool(name),'Enter a name.')
    if photo:
        need(isinstance(photo,str) and photo.startswith('data:image/jpeg;base64,') and len(photo)<=260000,'Use a smaller JPEG selfie.')
        try: need(base64.b64decode(photo.split(',',1)[1],validate=True).startswith(b'\xff\xd8'),'Invalid selfie.')
        except (ValueError,TypeError): raise Error('Invalid selfie.')
    pid=secrets.token_hex(5);used={p['major'] for p in r['players'].values()};major=' '.join(str(major or '').split())[:80] or RNG.choice([x for x in MAJORS if x not in used] or MAJORS)
    p=dict(id=pid,token=token(),name=name,photo=photo or '',major=major,status='active',seen=now(),grades={},immunity=True, stats={'right':0,'wrong':0,'confident_wrong':0,'snitch':0,'project':0,'defense':0})
    p['avatar']=RNG.choice(['book','cap','scroll','quill','award','library']);p['late_penalty']=round(.2*(COURSES.index(r['course'])+(r['phase'] not in ('intro','countdown'))) if r['course'] in COURSES else 0,2)
    if r['phase']=='standings':p['late_penalty']=round(.2*(COURSES.index(r['course'])+1),2)
    r['players'][pid]=p
    if r['course']=='defense' and pid not in r['defense_queue']: r['defense_queue'].append(pid)
    if r['course']!='lobby': announce(r,f'{name} has arrived. Please welcome our newest academic celebrity.')
    return p

def locate_player(r,secret): return next((p for p in r['players'].values() if not p.get('forfeited') and secrets.compare_digest(p['token'],str(secret or ''))),None)
def host_auth(r,secret): need(secrets.compare_digest(r['host'],str(secret or '')),'Dean authorization required.')
def office_auth(secret):
    key=os.environ.get('UNDS_DEAN_KEY','')
    need(len(key)>=24,'Dean’s Office is not configured. Set UNDS_DEAN_KEY on the server (24 characters or more).')
    need(isinstance(secret,str) and secrets.compare_digest(key.encode(),secret.encode()),'Invalid Dean access key.')

def office_rooms():
    return [dict(code=r['code'],course=LABELS.get(r['course'],r['course']),phase=r['phase'],students=len([p for p in r['players'].values() if not p.get('forfeited')]),created=r['created']) for r in sorted(ROOMS.values(),key=lambda r:r['created'],reverse=True)]

def tick(r):
    # A grace window avoids removing players switching apps or briefly losing network.
    for p in r['players'].values():
        if p.get('bot'):p['seen']=now()
        if p['status']=='active' and now()-p['seen']>65: p['status']='disconnected'
    if r['event'] or r['paused']: return
    simulate(r)
    if auto_advance(r): return
    if r['deadline'] and now()>=r['deadline']: advance(r)

RULES={
 'trivia':dict(steps=['Choose the best answer. Read carefully; some questions are sneakier than they look.','Choose your wager: low risk, confident or reckless. Correct answers earn 65, 85 or 100 points; incorrect answers earn 35, 15 or 0.','Lock your answer. Results appear as soon as everyone submits (or time expires). Tap Continue after reviewing your result.'],demo='A race runner passes the person in second place. What position is the runner in now?',options=['First','Second','Third','Impossible to know'],correct=1,feedback='Second place. You took their position, not first place.'),
 'probation':dict(steps=['Read the fictional case. Your assigned classmate is the person your targeted choices could penalize; they are not necessarily targeting you.','Pick a move. Some choices affect only your own grade, others deduct points from your assigned classmate, and some deduct points from every other student. Your own decision always has a base grade; some moves also add or subtract up to 0.10 cumulative GPA. A shield never cancels a cost you choose yourself.','You have ONE shield for the entire course. Arm it before locking a decision to cancel every incoming penalty from other students in that case. It cannot change your own base grade. It is spent even if nobody targets you.','Read your private statement: each anonymous penalty, amount deducted or blocked, and your final score. Nobody sees who sent the penalties. Tap Continue when ready.'],demo='A donor offers you a scholarship if you blame your assigned classmate for the missing catering budget. What is your move?',options=['Take the blame yourself','Accept the deal and blame the classmate','Demand an audit of the entire class','Decline and protect your grade'],correct=None,feedback='There is no right moral answer. In a live case, these moves can have different base grades and affect you, a classmate or everyone else.'),
 'project':dict(steps=['Find your team using the giant colored letter on your phone. Gather in person and tap Ready.','Each team gets a different crisis and each member a role. Build one bold pitch together in 150 seconds. Include a solution, a concrete number, and a memorable slogan.','Each team gets 15 seconds to get ready, then 60 seconds to present. The Dean may add a surprise complication or ask a follow-up.','Grade the other teams from 1 to 5; there is no voting timer. If there is just one team, the Dean grades it.'],demo='Practice pitch: Your luxury hotel accidentally advertises a parking garage as an ocean-view suite. Which angle would you pitch?',options=['Rebrand it as an exclusive urban retreat','Refund guests and redesign the experience','Offer a ridiculous upgrade package','Invent an entirely new business model'],correct=None,feedback='Any creative direction works if you can defend it. In the real project, combine your ideas with your teammate.'),
 'defense':dict(steps=['When your name is called, read your thesis and required terms. You have 15 seconds to prepare.','Defend the thesis aloud for up to 60 seconds. Work the required terms into your argument.','The Dean may ask a follow-up. Classmates rate delivery, creativity and persuasion from 1 to 5 without a timer. The Dean’s locked rating counts for 60%, and peer ratings for 40%; if the Dean skips, peer ratings count for 100%.'],demo='Practice thesis: Why every group chat needs a constitution. Pick an argument starter.',options=['Screenshots are legally binding','The group chat needs separation of powers','Due process before removing a member','An emergency clause for unread messages'],correct=None,feedback='Each argument could work. Try saying one sentence out loud before tapping Ready.')}
MISSIONS=[
 ('Victim of the Institution','Convince another student that you are the victim of an academic conspiracy. Get them to publicly defend you or question the university on your behalf.',1,None),
 ('Manufactured Outrage','Convince two students to publicly dispute an answer revealed by the university.',2,'trivia'),
 ('The People’s Champion','Get three students to applaud you for something that absolutely does not deserve applause.',3,None),
 ('Misdirected Anger','Convince another student to blame the Dean for their own incorrect answer.',1,'trivia'),
 ('Academic Vocabulary','Naturally incorporate the phrase “institutional negligence” into three separate conversations.',1,None),
 ('The Rumor Mill','Invent a ridiculous, harmless fictional university policy. Convince at least three classmates it is legitimate, and get at least one to independently repeat it to someone else. Do not misrepresent actual game rules or scores.',3,None),
 ('The Standing Ovation','Get at least two classmates to stand up and applaud at the same time.',2,None),
 ('Objection, Your Honor','Get another student to verbally object to a decision made by the Dean.',1,None),
 ('Union Representative','Convince two classmates to agree that the university’s grading system is unfair.',2,None),
]
def assign_mission(r,c):
    missions=r.setdefault('missions',[])
    if any(m['course']==c for m in missions):return
    ids=active(r);seen={m['pid'] for m in missions};used={m['title'] for m in missions}
    options=[m for m in MISSIONS if m[2]<=len(ids)-1 and (not m[3] or m[3]==c) and m[0] not in used]
    if not options:options=[m for m in MISSIONS if m[2]<=len(ids)-1 and (not m[3] or m[3]==c)]
    if ids and options:
        title,text,*_=RNG.choice(options);missions.append(dict(course=c,pid=RNG.choice([x for x in ids if x not in seen] or ids),title=title,text=text,status='assigned',claimed=False))
def settle_missions(r):
    for m in r.get('missions',[]):
        p=r['players'].get(m['pid'])
        if not p or p.get('forfeited') or p['status']=='withdrawn':m['status']='cancelled'
        elif m['status']=='success' and not m.get('paid'):
            adjust(p,.20);m['paid']=True
        elif m['status']=='assigned':m['status']='incomplete'
def recommend_awards(r):
    ps=[p for p in r['players'].values() if not p.get('forfeited') and p['status']!='withdrawn']
    winners=awards(r)
    metrics=[lambda p:p.get('positive_dean',0),lambda p:p.get('trouble',0),lambda p:p['stats'].get('confident_wrong',0)+p['stats'].get('snitch',0),lambda p:p['stats'].get('defense',0)+p['stats'].get('project',0),lambda p:sum(m['pid']==p['id'] and m['status']=='success' for m in r.get('missions',[])),lambda p:gpa(p) if winners.get(p['id'])!='Valedictorian' else -1]
    out={}
    for a,metric in zip(DEAN_AWARDS,metrics):
        if ps:
            best=max(ps,key=lambda p:(metric(p),gpa(p)))
            if metric(best)>0:out[a]=best['id']
    return out
def finalize_awards(r):
    settle_missions(r)
    recommendations=recommend_awards(r)
    for a in DEAN_AWARDS:
        if a not in r['dean_awards'] and a in recommendations:r['dean_awards'][a]=recommendations[a]
    r['dean_awards']={a:pid for a,pid in r['dean_awards'].items() if pid and pid in r['players'] and not r['players'][pid].get('forfeited')}
    setphase(r,'personal',8)
def start_course(r,c):
    r['course']=c;r['index']=0;r['round']=None;r['event']=None
    if c in COURSES:
        r['ready']={};r['practice_results']={};assign_mission(r,c);setphase(r,'intro')
    else:
        setphase(r,'grading',45)
def begin_course(r):
    c=r['course']
    if c=='trivia': start_trivia(r)
    elif c=='probation': start_probation(r)
    elif c=='project': start_project(r)
    elif c=='defense':
        ids=active(r);RNG.shuffle(ids);r['defense_queue']=ids;r['defense_done']=[];start_defense(r)
def required(r):
    rd=r['round'] or {};ph=r['phase']
    if ph=='intro':return active(r)
    if ph=='gather':return [x for x in rd.get('eligible',[]) if available(r,x)]
    if ph=='vote' and r['course']=='project':
        teams=repair_teams(r);return [x for x in rd['eligible'] if available(r,x) and any(x not in t['members'] for t in teams) and any(x in t['members'] for t in teams)]
    return [x for x in rd.get('eligible',[]) if available(r,x)]
def auto_advance(r):
    ph=r['phase'];rd=r['round'] or {};ids=required(r)
    if ph in ('intro','gather'):
        if ids and all(x in r['ready'] for x in ids):advance(r);return True
    if ph=='question' and ids and all(x in rd['answers'] for x in ids):advance(r);return True
    if ph=='reveal' and r['course'] in ('trivia','probation') and ids and all(x in r['ready'] for x in ids):advance(r);return True
    if ph=='vote' and all(x in rd['votes'] for x in ids):
        if r['course']=='defense' and not r.get('rehearsal') and not rd.get('dean_locked'):return False
        if r['course']=='defense' and r.get('rehearsal') and not rd.get('dean_locked'):rd['dean_vote']=4;rd['dean_locked']=True
        if r['course']=='project' and len(repair_teams(r))==1 and not rd.get('dean_votes'):
            if r.get('rehearsal'):rd['dean_votes']={repair_teams(r)[0]['id']:4}
            else:return False
        advance(r);return True
    return False
def simulate(r):
    if not r.get('rehearsal') or now()-r.get('phase_at',now())<2:return
    for p in list(r['players'].values()):
        if not p.get('bot') or p['status']!='active':continue
        pid=p['id'];ph=r['phase'];rd=r['round'] or {};c=r['course'];data={'version':r['version']}
        if ph in ('intro','gather') or (ph=='reveal' and c in ('trivia','probation')):
            if pid not in required(r) or pid in r.get('ready',{}):continue
            if ph=='intro':
                m=next((m for m in r.get('missions',[]) if m['course']==c and m['pid']==pid),None)
                if m and not m.get('acknowledged'):submit(r,p,dict(data,missionAck=True))
                if c in ('trivia','probation') and pid not in r.get('practice_results',{}):submit(r,p,dict(data,practice=True,choice=0,wager=1,shield=False))
            data.update(ready=True)
        elif ph=='question' and pid in rd.get('eligible',[]) and pid not in rd.get('answers',{}):data.update(choice=RNG.randrange(4),wager=1,shield=False)
        elif ph=='vote' and pid in required(r) and pid not in rd.get('votes',{}):
            if c=='project':data['votes']={t['id']:4 for t in repair_teams(r) if pid not in t['members']}
            elif c=='defense':data['rating']=4
            else:continue
        else:continue
        submit(r,p,data)
def next_course(r):
    if r['course'] in COURSES and r['phase']!='standings':
        r['round']=None;return setphase(r,'standings',9)
    i=COURSES.index(r['course'])+1 if r['course'] in COURSES else 0
    start_course(r,COURSES[i] if i<len(COURSES) else 'final')
def start_trivia(r):
    if r['index']>=len(r['trivia']): return next_course(r)
    q=r['trivia'][r['index']];r['round']=dict(q=q,eligible=active(r),answers={},result={});setphase(r,'question',DUR['trivia'][0])
def start_probation(r):
    if r['index']>=len(r['probation']): return next_course(r)
    ids=active(r);targets={pid:RNG.choice([x for x in ids if x!=pid]) if len(ids)>1 else None for pid in ids}
    r['round']=dict(q=r['probation'][r['index']],eligible=ids,targets=targets,answers={},result={});setphase(r,'question',DUR['probation'][0])
def finish_question(r):
    rd=r['round'];course=r['course'];result={}
    if course=='trivia':
        q=rd['q'];
        for pid,a in rd['answers'].items():
            p=r['players'][pid];correct=a['choice']==q[3];w=a['wager'];points=([65,85,100][w] if correct else [35,15,0][w]);grade(r,pid,course,points);p['stats']['right' if correct else 'wrong']+=1
            if not correct and w==2:p['stats']['confident_wrong']+=1
            result[pid]=dict(choice=a['choice'],points=points,wager=w)
        
        if result:
            right=sum(a['choice']==q[3] for a in rd['answers'].values())
            if right==0:announce(r,RNG.choice(['The entire class has agreed on being incorrect. Finally, some teamwork.','Not one correct answer. The Board is scheduling a very private meeting.','The answer key has requested a transfer to another university.']))
            elif right<len(result)/2:announce(r,RNG.choice(['The majority has voted against the facts. Democracy is thriving.','The department is issuing complimentary reading glasses.','Several scholarships are now sponsored by sheer audacity.']))
            elif RNG.random()<.18:announce(r,RNG.choice(['The alumni office is accepting donations in the form of compliments.','The Board has approved a budget for vibes only.','Campus parking remains a fictional expense.']))
    else:
        q=rd['q'];base={};ledger={pid:[] for pid in rd['answers']}
        for pid,a in rd['answers'].items():
            opt=q[1][a['choice']];base[pid]=opt[1];adjust(r['players'][pid],opt[4] if len(opt)>4 else 0);target=rd['targets'].get(pid);scope=opt[3] if len(opt)>3 else 'target'
            recipients=list(ledger) if scope=='all' else [target]
            for other in recipients:
                if other!=pid and other in ledger and opt[2]<0:
                    ledger[other].append(dict(label='Class-wide deduction' if scope=='all' else 'Targeted classmate deduction',amount=abs(opt[2])))
            if opt[2]<0:r['players'][pid]['stats']['snitch']+=1
        for pid,a in rd['answers'].items():
            incoming=sum(x['amount'] for x in ledger[pid]);deduction=0 if a['shield'] else incoming
            pts=max(0,min(100,base[pid]-deduction));grade(r,pid,course,pts)
            result[pid]=dict(choice=a['choice'],points=pts,shield=a['shield'],impact=-deduction,blocked=incoming if a['shield'] else 0,base=base[pid],penalties=ledger[pid],personal=q[1][a['choice']][4] if len(q[1][a['choice']])>4 else 0)
        if any(ledger.values()) and RNG.random()<.25: announce(r,RNG.choice(['The registrar has received several anonymous acts of generosity. None were generous.','The Board appreciates your commitment to creative accounting.','Someone has been funding their education with somebody else’s GPA.']))
    rd['result']=result;r['ready']={};setphase(r,'reveal')
def start_project(r):
    if r['index']>=len(r['projects']):return next_course(r)
    ids=active(r);RNG.shuffle(ids)
    if len(ids)<2:return next_course(r)
    groups=[ids[i:i+2] for i in range(0,len(ids),2)]
    if len(groups)>1 and len(groups[-1])==1:groups[-2].extend(groups.pop())
    roles={};teams=[];assignments=pick(PROJECTS,len(groups))
    for i,members in enumerate(groups):
        t=dict(id=str(i+1),name=f'Team {chr(65+i)}',members=members,submission='',speaker=members[0],q=assignments[i]);teams.append(t)
        roles.update({pid:ROLES[j%len(ROLES)] for j,pid in enumerate(members)})
    r['round']=dict(q=r['projects'][r['index']],eligible=ids,teams=teams,roles=roles,pitch=0,votes={},result={});r['ready']={};setphase(r,'gather')
def repair_teams(r):
    rd=r['round'];live=[p['id'] for p in r['players'].values() if p['status']!='withdrawn' and not p.get('forfeited')]
    for t in rd['teams']:
        m=[x for x in t['members'] if x in live]
        if t['speaker'] not in m:t['speaker']=m[0] if m else None
    return [t for t in rd['teams'] if t['speaker']]
def start_pitch(r):
    rd=r['round'];teams=repair_teams(r);rd['pitch_order']=[t['id'] for t in teams];rd['pitch']=0
    if not teams:return finish_project(r)
    setphase(r,'pitchprep',15)
def finish_project(r):
    rd=r['round'];teams=repair_teams(r);tot={t['id']:[] for t in teams}
    for pid,vote in rd['votes'].items():
        for tid,val in vote.items():
            if tid in tot:tot[tid].append(val)
    result={tid:combine_rating(v,rd.get('dean_votes',{}).get(tid)) for tid,v in tot.items()};rd['result']=result
    for t in teams:
        pts=result[t['id']]
        if pts is not None:
            for pid in t['members']:
                if r['players'][pid]['status']!='withdrawn':grade(r,pid,'project',pts);r['players'][pid]['stats']['project']+=pts
    setphase(r,'reveal',DUR['project'][3])
def start_defense(r):
    if len(r['defense_done'])>=12:return next_course(r)
    ids=[pid for pid in r['defense_queue'] if pid not in r['defense_done'] and available(r,pid)]
    if not ids:return next_course(r)
    pid=ids[0];r['defense_done'].append(pid);topic=r['defense_topics'][(len(r['defense_done'])-1)%len(r['defense_topics'])]
    r['round']=dict(speaker=pid,q=topic,eligible=[x for x in active(r) if x!=pid],votes={},result=None);setphase(r,'prep',DUR['defense'][0])
def finish_defense(r):
    rd=r['round'];votes=list(rd['votes'].values());avg=combine_rating(votes,rd.get('dean_vote'),weight=.60);rd['result']=avg
    if avg is not None:grade(r,rd['speaker'],'defense',avg);r['players'][rd['speaker']]['stats']['defense']=avg
    setphase(r,'reveal',DUR['defense'][3])
def advance(r):
    if r['event']: raise Error('Issue a verdict before continuing.')
    c=r['course'];ph=r['phase'];rd=r['round']
    if c=='final' and ph=='champion' and (r['paused'] or (r.get('deadline') and now()<r['deadline'])):return
    r['paused']=False;r['remaining']=None
    if c=='lobby': need(len(active(r))>=2,'Enroll at least two students before starting.');return next_course(r)
    if c=='final':
        if ph=='grading':return finalize_awards(r)
        if ph in ('expelled','personal'):return setphase(r,'champion',20)
        if ph=='champion':
            return setphase(r,'missions',18) if r.get('missions') else setphase(r,'recap',12)
        if ph=='missions':return setphase(r,'recap',18)
        if ph=='recap':return setphase(r,'ranking')
        return
    if ph=='standings':return next_course(r)
    if ph=='intro':return setphase(r,'countdown',3)
    if ph=='countdown':return begin_course(r)
    if c in ['trivia','probation']:
        if ph=='question':return finish_question(r)
        r['index']+=1;return start_trivia(r) if c=='trivia' else start_probation(r)
    if c=='project':
        if ph=='gather':return setphase(r,'plan',DUR[c][0])
        if ph=='plan':return start_pitch(r)
        if ph=='pitchprep':
            if any(t['id']==rd['pitch_order'][rd['pitch']] for t in repair_teams(r)):return setphase(r,'pitch',DUR[c][1])
            # A team may withdraw during its preparation. Skip it safely.
        if ph in ('pitch','pitchprep'):
            rd['pitch']+=1
            while rd['pitch']<len(rd['pitch_order']):
                team=next(t for t in repair_teams(r) if t['id']==rd['pitch_order'][rd['pitch']]) if any(t['id']==rd['pitch_order'][rd['pitch']] for t in repair_teams(r)) else None
                if team: return setphase(r,'pitchprep',15)
                rd['pitch']+=1
            return setphase(r,'vote')
        if ph=='vote':return finish_project(r)
        r['index']+=1;return start_project(r)
    if c=='defense':
        if ph in ['prep','speak'] and not available(r,rd['speaker']):return start_defense(r)
        if ph=='prep':return setphase(r,'speak',DUR[c][1])
        if ph=='speak':return setphase(r,'vote')
        if ph=='vote':return finish_defense(r)
        return start_defense(r)
def standings(r):
    return sorted([player_public(p) for p in r['players'].values() if not p.get('forfeited')],key=lambda x:(x['gpa'],x['courses']),reverse=True)
def awards(r):
    ps=[p for p in r['players'].values() if not p.get('forfeited')];eligible=[p for p in ps if len(p['grades'])>=3 and gpa(p)>=2.5 and p['status']!='withdrawn'];out={}
    if eligible:out[max(eligible,key=gpa)['id']]='Valedictorian'
    for key,title in [('confident_wrong','Summa Cum Delusion'),('snitch','Certified Academic Liability'),('project','The HR Nightmare Award'),('defense','Doctor of Bullshit')]:
        pool=[p for p in ps if p['id'] not in out and p['stats'][key]>0]
        if pool:out[max(pool,key=lambda p:p['stats'][key])['id']]=title
    for p in ps:
        if gpa(p)<2.5:out[p['id']]='Expelled'
        else:out.setdefault(p['id'],'Honorary Degree in Showing Up' if len(p['grades'])<2 else 'Master of Applied Nonsense')
    return out

def superlatives(r):
    ps=[p for p in r['players'].values() if not p.get('forfeited')];out=[]
    for title,key in [('Most Wanted by Student Conduct','trouble'),('Most Likely to Have Ordered Another Round','confident_wrong'),('Most Likely to Betray the Group Chat','snitch'),('Best Corporate Spin','project'),('Most Convincing Academic Menace','defense')]:
        def val(p):return p.get('trouble',p.get('violations',0)) if key=='trouble' else p['stats'].get(key,0)
        if ps and max(map(val,ps))>0:
            p=max(ps,key=val);out.append(dict(title=title,id=p['id'],reason={'trouble':'Most Dean-issued violations or summons','confident_wrong':'Most missed reckless wagers (not actual drinking)','snitch':'Most decisions sending deductions','project':'Highest project grade','defense':'Highest defense grade'}[key]))
    return out
def photo_url(r,who,photo):
    return '/photo/'+r['code']+'/'+who+'/'+hashlib.sha256(photo.encode()).hexdigest()[:16] if photo else ''
# Practice uses the real question/grade layout, but never touches live scores or shields.
PRACTICE_PROBATION=[(85,0,'self',-.10),(95,-25,'target',.10),(90,-10,'all',0),(75,0,'self',0)]
def practice_view(r,p):
    c=r['course'];q=RULES[c];saved=r.get('practice_results',{}).get(p['id']);out=dict(question=q['demo'],options=q['options'],eligible=True,submitted=False,total=0)
    if c=='probation':
        out['target']='Practice classmate (simulated)'
        out['effects']=[('Your own grade only' if not x[1] else 'Every other student' if x[2]=='all' else 'Assigned classmate')+(f' · Your GPA {x[3]:+.2f}' if x[3] else '') for x in PRACTICE_PROBATION]
    if saved is not None:
        out.update(result={p['id']:saved},correct=q['correct'],explanation=q['feedback'])
    return out

def lock_practice(r,p,data):
    c=r['course'];pid=p['id'];ch=data.get('choice');need(type(ch)==int and 0<=ch<4,'Select an answer.')
    results=r.setdefault('practice_results',{});need(pid not in results,'Practice is already locked.')
    if c=='trivia':
        w=data.get('wager');need(type(w)==int and 0<=w<=2,'Choose a confidence level.')
        results[pid]=dict(choice=ch,wager=w,points=([65,85,100] if ch==RULES[c]['correct'] else [35,15,0])[w])
    else:
        base,_,_,personal=PRACTICE_PROBATION[ch];shield=data.get('shield') is True
        penalties=[dict(label='Targeted classmate deduction (simulated)',amount=15),dict(label='Class-wide deduction (simulated)',amount=10)]
        results[pid]=dict(choice=ch,base=base,points=max(0,base-(0 if shield else 25)),shield=shield,impact=0 if shield else -25,blocked=25 if shield else 0,penalties=penalties,personal=personal)

def view(r,p=None,is_host=False):
    c=r['course'];ph=r['phase'];rd=r['round'];pid=p['id'] if p else None
    s=dict(code=r['code'],course=c,label=LABELS[c],phase=ph,index=r['index']+1,version=r['version'],deadline=r['deadline'],serverTime=now(),paused=r['paused'],remaining=r['remaining'],announcement=r['announcement'],allowLate=r['allow_late'],players=standings(r),active=len(active(r)),me=player_public(p) if p else None,immunity=p['immunity'] if p else None,host=is_host,round=None)
    s['announcementId']=r.get('announcement_id',0);s['announcementAt']=r.get('announcement_at',0);s['readyCount']=sum(x in r.get('ready',{}) for x in required(r));s['readyExpected']=len(required(r));s['ready']=pid in r.get('ready',{});s['readyEligible']=pid in required(r);s['dean']=r['dean'];s['event']=dict(r['event']) if r['event'] else None;
    if s['event'] and not (is_host or pid==s['event']['pid'] or not p):s['event'].pop('text',None)
    s['deanAwards']=r['dean_awards'] if is_host or (c=='final' and ph in ('recap','ranking')) else {};
    if p and c in COURSES and ph!='standings':
        m=next((m for m in r.get('missions',[]) if m['pid']==pid and m['course']==c),None)
        if m:s['mission']=dict(m)
    if c=='final' and ph in ('missions','recap','ranking'):s['missionReveal']=[dict(m) for m in r.get('missions',[]) if m['status']!='cancelled']
    s['announcementByDean']=r.get('announcement_by_dean',False);s['announcementToStudents']=r.get('announcement_to_students',False)
    for public in s['players']+([s['me']] if s['me'] else []):public['photo']=photo_url(r,public['id'],public['photo'])
    s['dean']=dict(r['dean'],photo=photo_url(r,'dean',r['dean']['photo']))
    if is_host: s['deanPrivate']=dict(powers=r['powers'],script=SCRIPTS[c],followup=FOLLOWUPS[(r['version']//3)%len(FOLLOWUPS)],history=r['history'][-8:])
    if is_host:
        s['deanPrivate']['missions']=r.get('missions',[])
        if c=='final' and ph=='grading':s['deanPrivate']['recommendations']=recommend_awards(r)
    if c=='final': s['awards']=awards(r);s['song']=SONG;s['recap']=superlatives(r)
    if c in COURSES:s.update(credits=CREDITS[c],number=NUMBERS[c])
    if ph=='intro':
        s['rules']={k:v for k,v in RULES[c].items() if k not in ('correct','feedback')}
        if p and c in ('trivia','probation'):s['practice']=practice_view(r,p)
        return s
    if ph in ('countdown','standings'):return s
    if not rd or c in ['lobby','final']:return s
    if c in ['trivia','probation']:
        q=rd['q'];opts=q[2] if c=='trivia' else [a[0] for a in q[1]]
        target=rd.get('targets',{}).get(pid);s['round']=dict(question=q[1] if c=='trivia' else q[0],options=opts,total=len(r[c]),eligible=pid in rd['eligible'],submitted=pid in rd['answers'],answered=sum(x in rd['answers'] for x in rd['eligible'] if available(r,x)),expected=sum(available(r,x) for x in rd['eligible']),target=r['players'][target]['name'] if target else None)
        if c=='probation' and p and ph=='question':s['round']['effects']=[('Your own grade only' if not o[2] else 'Every other student' if len(o)>3 and o[3]=='all' else 'Assigned classmate') + (f' · Your GPA {o[4]:+.2f}' if len(o)>4 and o[4] else '') for o in q[1]]
        if is_host:
            s['deanPrivate']['answers']={k:v['choice'] for k,v in rd['answers'].items()}
            if c=='trivia':s['deanPrivate'].update(correct=q[3],explanation=q[4],commentary='Before we proceed, the wording of that question will be discussed with our legal department.' if ph=='reveal' and rd['result'] and sum(x['choice']==q[3] for x in rd['result'].values())<len(rd['result'])/2 else 'The administration remains cautiously optimistic about your academic ambitions.')
        if ph=='reveal':
            s['round']['result']=({pid:rd['result'][pid]} if pid in rd['result'] else {}) if c=='probation' and not is_host else rd['result'];s['round']['correct']=q[3] if c=='trivia' else None;s['round']['explanation']=q[4] if c=='trivia' else 'Grades reflect the fictional university’s arbitrary scoring policy. Shields block classmate penalties.'
    elif c=='project':
        teams=repair_teams(r);myteam=next((t for t in teams if pid in t['members']),None);current=rd.get('pitch_order',[]);pitch_id=current[rd['pitch']] if ph in ('pitch','pitchprep') and rd['pitch']<len(current) else None
        publicteams=[dict(id=t['id'],name=t['name'],members=t['members'],speaker=t['speaker'],submission=t['submission'] if ph not in ('gather','plan') or myteam==t or is_host else '',title=t['q'][0] if (myteam==t or is_host or ph in ('pitch','vote','reveal')) and ph!='gather' else '',question=t['q'][1] if (myteam==t or is_host or ph in ('pitch','vote','reveal')) and ph!='gather' else '') for t in teams]
        s['round']=dict(title=myteam['q'][0] if myteam and ph!='gather' else 'Team assignments',question=myteam['q'][1] if myteam and ph!='gather' else '',teams=publicteams,myTeam=myteam['id'] if myteam else None,role=rd['roles'].get(pid) if ph!='gather' else None,pitch=pitch_id,eligible=bool(myteam),submitted=pid in rd['votes'],total=len(r['projects']))
        s['round']['complications']=rd.get('complications',[])
        if is_host:s['deanPrivate']['ratings']=rd.get('dean_votes',{});s['deanPrivate']['roles']=rd['roles']
        if ph=='reveal':s['round']['result']=rd['result']
    elif c=='defense':
        speaker=rd['speaker'];visible=is_host or pid==speaker or ph!='prep';s['round']=dict(speaker=speaker,speakerName=r['players'][speaker]['name'],topic=rd['q'][0] if visible else '',terms=rd['q'][1] if visible else '',eligible=pid in rd['eligible'],submitted=pid in rd['votes'],result=rd['result'] if ph=='reveal' else None)
        if is_host:s['deanPrivate']['rating']=rd.get('dean_vote');s['deanPrivate']['locked']=rd.get('dean_locked',False)
    return s

def submit(r,p,data):
    need(p and p['status']=='active','You are not currently enrolled as active.')
    if data.get('missionClaim') is True:
        m=next((m for m in r.get('missions',[]) if m['pid']==p['id'] and m['course']==r['course'] and m['status']=='assigned'),None);need(m and r['phase']!='standings','Your mission deadline has passed.');m['claimed']=True;return
    need(not r['paused'] and not r['event'],'Class is paused.');need(data.get('version')==r['version'],'That assignment has already ended.')
    pid=p['id'];c=r['course'];ph=r['phase'];rd=r['round']
    if ph=='intro':
        m=next((m for m in r.get('missions',[]) if m['pid']==pid and m['course']==c),None)
        if data.get('missionAck') is True:
            need(m,'No private assignment.');m['acknowledged']=True;return
        if data.get('practice') is True or data.get('ready') is True:
            need(not m or m.get('acknowledged'),'Read your private assignment first.')
        if data.get('practice') is True:
            need(c in ('trivia','probation'),'No practice required.');return lock_practice(r,p,data)
    if data.get('ready') is True and (ph in ('intro','gather') or (ph=='reveal' and c in ('trivia','probation'))):
        need(pid in required(r),'Wait for the next assignment.');need(ph!='intro' or c not in ('trivia','probation') or pid in r.get('practice_results',{}),'Lock the practice answer first.');r['ready'][pid]=True;return
    need(rd,'No assignment is open.')
    if c in ['trivia','probation'] and ph=='question':
        need(pid in rd['eligible'] and pid not in rd['answers'],'You are not eligible or already submitted.');ch=data.get('choice');need(type(ch)==int and 0<=ch<4,'Select an answer.')
        if c=='trivia':
            w=data.get('wager');need(type(w)==int and 0<=w<=2,'Choose a confidence level.');rd['answers'][pid]=dict(choice=ch,wager=w)
        else:
            shield=data.get('shield') is True;need(not shield or p['immunity'],'Your immunity is exhausted.');p['immunity']=p['immunity'] and not shield;rd['answers'][pid]=dict(choice=ch,shield=shield)
    elif c=='project' and ph=='plan':
        team=next((t for t in rd['teams'] if pid in t['members']),None);need(team,'Wait for the next assignment.');team['submission']=str(data.get('text','')).strip()[:1000]
    elif c=='project' and ph=='vote':
        need(pid in rd['eligible'] and pid not in rd['votes'],'Not eligible or already voted.');teams=repair_teams(r);others={t['id'] for t in teams if pid not in t['members']};votes=data.get('votes');need(isinstance(votes,dict) and set(votes)==others and all(type(v)==int and 1<=v<=5 for v in votes.values()),'Rate each opposing team from 1 to 5.');rd['votes'][pid]=votes
    elif c=='defense' and ph=='vote':
        need(pid in rd['eligible'] and pid not in rd['votes'],'Not eligible or already voted.');v=data.get('rating');need(type(v)==int and 1<=v<=5,'Choose a rating.');rd['votes'][pid]=v
    else:raise Error('No submission is open.')

def combine_rating(votes,dean,weight=.25):
    if not votes:return dean*20 if dean is not None else None
    peer=sum(votes)/len(votes)
    return round(20*(peer if dean is None else (1-weight)*peer+weight*dean),1)
def close_event(r):
    e=r['event'];r['event']=None
    if e and not e['was_paused'] and r['paused']:
        r['deadline']=now()+r['remaining'] if r['remaining'] is not None else None;r['remaining']=None;r['paused']=False
    if e:announce(r,'The Dean has concluded this administrative interruption.')
def use_power(r,a):
    need(a in POWERS,'Unknown power.')
def record(r,msg,public_students=True):
    r['history'].append(msg);announce(r,msg);r['announcement_by_dean']=True;r['announcement_to_students']=public_students
def adjust(p,delta):
    p['adjustment']=round(p.get('adjustment',0)+delta,2)
def admin(r,data):
    a=data.get('action');
    if r['event']:need(a in ('verdict','announce','profile','clear','status'),'Issue a verdict before continuing.')
    if a in ('rehearse2','rehearse9'):
        need(r['course']=='lobby' and not r['players'],'Start rehearsal in a fresh empty room.');r['rehearsal']=True
        for i in range(int(a[-1])):
            p=join(r,'Practice Student '+str(i+1),'','Rehearsal Studies');p['bot']=True
        announce(r,'Rehearsal room: simulated students are enrolled.')
    elif a=='profile':
        name=' '.join(str(data.get('name','')).split())[:30];need(name,'Enter the Dean’s name.');photo=data.get('photo',r['dean']['photo'])
        if photo:
            need(isinstance(photo,str) and photo.startswith('data:image/jpeg;base64,') and len(photo)<=260000,'Use a smaller JPEG selfie.');need(base64.b64decode(photo.split(',',1)[1],validate=True).startswith(b'\xff\xd8'),'Invalid selfie.')
        r['dean']=dict(name=name,photo=photo)
    elif a=='missionVerdict':
        need(r['course']!='final' or r['phase']=='grading','Mission reviews are closed.');m=next((m for m in r.get('missions',[]) if m['course']==data.get('course')),None);v=data.get('verdict');need(m and v in ('success','compromised','incomplete'),'Choose a mission and verdict.');p=r['players'].get(m['pid']);need(p and not p.get('forfeited') and p['status']!='withdrawn','Student withdrew.');m['status']=v
    elif a=='award':
        need(r['course']=='final' and r['phase']=='grading','Awards are open during final grading.');pid=data.get('pid');award=data.get('award');need((pid=='' or pid in r['players'] and not r['players'][pid].get('forfeited')) and award in DEAN_AWARDS,'Choose a student and award.');r['dean_awards'][award]=pid
    elif a=='skipjudge':
        need(r['course']=='defense' and r['phase'] in ('speak','vote'),'No defense to grade.');r['round']['dean_locked']=True;r['round'].pop('dean_vote',None)
    elif a=='judge':
        need(r['course'] in ['project','defense'] and (r['phase']=='vote' or (r['course']=='defense' and r['phase']=='speak')),'Judging opens during presentation or voting.');need(data.get('version')==r['version'],'Voting has ended.');v=data.get('rating');need(type(v)==int and 1<=v<=5,'Select a rating from 1 to 5.');rd=r['round']
        if r['course']=='project':
            tid=data.get('team');need(tid in [t['id'] for t in repair_teams(r)],'Team not found.');rd.setdefault('dean_votes',{})[tid]=v
        else:rd['dean_vote']=v;rd['dean_locked']=True
    elif a in ['favor','misconduct','pardon']:
        need(r['course'] not in ['lobby','final'],'Discretionary grades are available during class.');p=r['players'].get(data.get('pid'));need(p and p['status']=='active','Choose an active student.')
        if a=='pardon':need(p.get('violations',0)>0,'This student has no Dean-issued violations to pardon.')
        use_power(r,a)
        if a=='misconduct':p['violations']=p.get('violations',0)+1;adjust(p,-.25);p['trouble']=p.get('trouble',0)+1;msg=RNG.choice([f"{p['name']}, the Board has charged you an audacity tax. −0.25 GPA.",f"{p['name']}, your scholarship has been converted into a processing fee. −0.25 GPA.",f"{p['name']}, please report to the Office of Doing Too Damn Much. −0.25 GPA."])
        elif a=='pardon':p['violations']-=1;adjust(p,.25);p['positive_dean']=p.get('positive_dean',0)+1;msg=RNG.choice([f"{p['name']}, your file has mysteriously disappeared from Student Conduct. +0.25 GPA.",f"{p['name']}, the evidence has been misplaced in a very expensive handbag. +0.25 GPA."])
        else:adjust(p,.25);p['positive_dean']=p.get('positive_dean',0)+1;msg=RNG.choice([f"{p['name']}, the Dean finds your presence fiscally advantageous. Collect +0.25 GPA.",f"{p['name']}, the Board has discovered you are its favorite tax write-off. +0.25 GPA.",f"{p['name']}, your immaculate vibes qualify for a merit scholarship. +0.25 GPA."])
        record(r,msg+' '+str(data.get('text',''))[:140])
    elif a in ['hearing','pop']:
        need(r['course'] not in ['lobby','final'] and not r['event'],'No intervention available right now.');p=r['players'].get(data.get('pid'));need(p and p['status']=='active','Choose an active student.');use_power(r,a)
        text=str(data.get('text','')).strip()[:250] or ('Premeditated academic betrayal and aggravated audacity. Defend yourself.' if a=='hearing' else RNG.choice(POP_QUESTIONS))
        p['trouble']=p.get('trouble',0)+1
        r['event']=dict(kind=a,title='Emergency Disciplinary Hearing' if a=='hearing' else 'Surprise Oral Pop Quiz',pid=p['id'],name=p['name'],text=text,deadline=now()+(20 if a=='pop' else 30),was_paused=r['paused'])
        if not r['paused']:r['remaining']=max(0,r['deadline']-now()) if r['deadline'] else None;r['deadline']=None;r['paused']=True
        record(r,f"{p['name']} has been summoned by the Dean.")
    elif a=='verdict':
        e=r['event'];need(e,'No hearing or quiz is open.');v=data.get('verdict');need(v in ['pass','fail','neutral'],'Choose a verdict.');p=r['players'][e['pid']];delta=.25 if v=='pass' else -.25 if v=='fail' else 0
        if delta:adjust(p,delta)
        if delta>0:p['positive_dean']=p.get('positive_dean',0)+1
        if delta<0:p['violations']=p.get('violations',0)+1
        close_event(r);record(r,f"{p['name']}: "+{'pass':'Distinguished performance (+0.25 GPA).','fail':'Guilty of academic foolishness (−0.25 GPA).','neutral':'Dismissed on a technicality.'}[v])
    elif a=='interference':
        need(r['course']=='project' and r['phase']=='plan','Interference is available during project preparation.');use_power(r,a);text=str(data.get('text','')).strip()[:250] or RNG.choice(COMPLICATIONS);r['round'].setdefault('complications',[]).append(text);record(r,'Administrative interference: '+text)
    elif a=='next': advance(r)
    elif a=='skip':
        if r['event']:close_event(r)
        next_course(r) if r['course']!='final' else None
    elif a=='pause':
        need(not r['event'],'Resolve the intervention first.')
        if r['paused']:r['deadline']=now()+r['remaining'] if r['remaining'] is not None else None;r['remaining']=None;r['paused']=False
        else:r['remaining']=max(0,r['deadline']-now()) if r['deadline'] else None;r['deadline']=None;r['paused']=True
    elif a=='extend':
        if r['paused'] and r['remaining'] is not None:r['remaining']+=30
        elif r['deadline']:r['deadline']+=30
    elif a=='late':r['allow_late']=not r['allow_late']
    elif a=='status':
        p=r['players'].get(data.get('pid'));need(p and not p.get('forfeited'),'Student not found.');p['status']='active' if p['status']=='withdrawn' else 'withdrawn';p['seen']=now()
    elif a=='announce':record(r,str(data.get('text',''))[:250],public_students=False)
    elif a=='clear':del ROOMS[r['code']]
    else:raise Error('Unknown administrative action.')

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def response(self,status,body,kind='application/json',cache='no-store'):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False).encode()
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control',cache);self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.end_headers();self.wfile.write(body)
    def do_GET(self):
        path=urllib.parse.urlparse(self.path).path
        if path.startswith('/photo/'):
            parts=path.split('/')
            with LOCK:
                r=ROOMS.get(parts[2]) if len(parts)==5 else None
                p=(r['dean'] if parts[3]=='dean' else r['players'].get(parts[3])) if r else None
                raw=p.get('photo','') if p else ''
                if raw and photo_url(r,parts[3],raw)==path:
                    return self.response(200,base64.b64decode(raw.split(',',1)[1]),'image/jpeg','private, max-age=3600')
            return self.response(404,{'error':'Photo not found.'})
        if path=='/health':return self.response(200,{'ok':True})
        if path=='/qr':
            try:
                import qrcode
                url=urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get('url',[''])[0];need(len(url)<=500 and url.startswith(('http://','https://')),'Invalid URL.');buf=io.BytesIO();qrcode.make(url).save(buf,format='PNG');return self.response(200,buf.getvalue(),'image/png')
            except Exception:return self.response(400,{'error':'QR code unavailable; use the join link.'})
        files={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','application/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/brand-header.webp':('brand-header.webp','image/webp'),'/brand-icon.webp':('brand-icon.webp','image/webp'),'/crest.webp':('crest.webp','image/webp'),'/crest.png':('crest.png','image/png'),'/standby-crest.png':('standby-crest.png','image/png'),'/signature.svg':('signature.svg','image/svg+xml'),'/favicon.ico':('favicon.ico','image/x-icon')}
        if path not in files:return self.response(404,{'error':'Not found'})
        fn,typ=files[path];return self.response(200,(ROOT/fn).read_bytes(),typ)
    def do_POST(self):
        try:
            length=int(self.headers.get('Content-Length','0'));need(0<length<=350000,'Invalid request size.');data=json.loads(self.rfile.read(length));need(isinstance(data,dict),'Invalid request.');path=self.path
            with LOCK:
                if path=='/api/create':
                    r=room_create();persist();return self.response(200,{'code':r['code'],'host':r['host']})
                if path.startswith('/api/office/'):
                    office_auth(data.get('key'))
                    if path=='/api/office/rooms':return self.response(200,{'rooms':office_rooms()})
                    if path=='/api/office/create':
                        r=room_create();persist();return self.response(200,{'code':r['code'],'host':r['host']})
                    r=ROOMS.get(str(data.get('code','')).upper())
                    if not r:return self.response(404,{'error':'This room no longer exists.','kind':'room_missing'})
                    if path=='/api/office/recover':return self.response(200,{'code':r['code'],'host':r['host']})
                    if path=='/api/office/delete':
                        del ROOMS[r['code']];persist();return self.response(200,{'rooms':office_rooms()})
                    raise Error('Not found.')
                r=ROOMS.get(str(data.get('code','')).upper())
                if not r:return self.response(404,{'error':'Room not found. It may have been deleted or lost after a server restart.','kind':'room_missing'})
                if path=='/api/state' and data.get('host') and not secrets.compare_digest(r['host'],str(data['host'])):
                    return self.response(403,{'error':'This saved Dean credential is no longer valid.','kind':'dean_invalid'})
                p=locate_player(r,data.get('player'));is_host=secrets.compare_digest(r['host'],str(data.get('host','')))
                if p and p['status']!='withdrawn':p['seen']=now();p['status']='active'
                old_version=r['version'];old_status=[p['status'] for p in r['players'].values()];tick(r)
                if r['version']!=old_version or old_status!=[p['status'] for p in r['players'].values()]:r['saved_at']=now();persist()
                if path=='/api/join':
                    need(not is_host,'The Dean is not a contestant.');p=join(r,data.get('name',''),data.get('photo',''),data.get('major'));r['saved_at']=now();persist();return self.response(200,{'player':p['token'],'id':p['id']})
                if path=='/api/majors':
                    suggestions=pick(MAJORS,3);used=r['major_suggestion_sets']
                    if len(used)>=min(4000,len(MAJORS)*(len(MAJORS)-1)*(len(MAJORS)-2)//6):used.clear()
                    while tuple(sorted(suggestions)) in used:suggestions=pick(MAJORS,3)
                    used.add(tuple(sorted(suggestions)));return self.response(200,{'suggestions':suggestions})
                if path=='/api/state':return self.response(200,view(r,p,is_host))
                if path=='/api/submit':need(not is_host,'The Dean is not a contestant.');submit(r,p,data);r['saved_at']=now();persist();return self.response(200,{'ok':True})
                if path=='/api/admin':host_auth(r,data.get('host'));admin(r,data);r['saved_at']=now();persist();return self.response(200,{'ok':True})
                if path=='/api/leave':
                    need(p,'Not enrolled.');p['status']='withdrawn';p['forfeited']=True;p['photo']='';p['grades']={};p['adjustment']=0
                    for m in r.get('missions',[]):
                        if m['pid']==p['id']:m['status']='cancelled'
                    r['saved_at']=now();persist();return self.response(200,{'ok':True})
                raise Error('Not found.')
        except (Error,ValueError,TypeError,KeyError) as e:return self.response(400,{'error':str(e) or 'Invalid request.'})
        except Exception as e:print('Server error:',repr(e),flush=True);return self.response(500,{'error':'The university experienced an administrative failure.'})
if __name__=='__main__':
    restore();port=int(os.environ.get('PORT','8000'));print(f'UNDS on port {port}',flush=True);ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
