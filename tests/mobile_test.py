# Phone screens: layout while playing, rotation, wake lock, vibration. Any failed check raises.
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
SHOTS=ROOT/'tests'/'shots';SHOTS.mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
# S25 Ultra is 412x891 CSS px; Chrome's bars take part of the height
SIZES={'port':(412,760),'land':(891,330),'port-s':(360,640),'land-s':(740,312)}
MOCK="""
window.__in={name:'FP-10',state:'connected',onmidimessage:null};
navigator.requestMIDIAccess=async()=>({inputs:new Map([['a',__in]]),outputs:new Map()});
window.hit=(n,v=70,ms=60)=>{__in.onmidimessage({data:[0x90,n,v],timeStamp:performance.now()});setTimeout(()=>__in.onmidimessage({data:[0x80,n,0],timeStamp:performance.now()}),ms)};
window.__wl=0;window.__buzz=[];navigator.vibrate=p=>{__buzz.push(p);return true};
Object.defineProperty(navigator,'wakeLock',{value:{request:async()=>{__wl++;const l=new EventTarget();l.release=async()=>{__wl--;l.dispatchEvent(new Event('release'))};window.__lock=l;return l}}});
"""
# set once, not as an init script: on file:// that can run again on reload and overwrite the save
SEED="""localStorage['piano-course-v1']=JSON.stringify({done:Object.fromEntries('1a 1b 1c 1d 1e 1f 1g 1h 2a 2b 2c 2d 2e 2f 2g 2h 2i 2j 2k'.split(' ').map(x=>[x,1])),miss:{},offset:0});"""
# everything needed while playing is on screen: active note, the bar after it, message, keys
VIEW="""i=>{const r=e=>e.getBoundingClientRect(),n=[...document.querySelectorAll('.n')],kb=r(document.querySelector('#kb')),m=r(document.querySelector('#msg')),
 mid=r(document.querySelector('#main')),s=r(document.querySelector('#sheet')),o=[];
 const inside=(q,w)=>q.left>=s.left-1&&q.right<=s.right+1&&q.top>=Math.max(s.top,mid.top)-1&&q.bottom<=Math.min(s.bottom,mid.bottom)+1||o.push(w);
 const b=+n[i].dataset.b;n.filter(g=>+g.dataset.b>=b&&+g.dataset.b<=b+4).forEach(g=>inside(r(g),'note '+g.id));
 if(m.top<mid.top-1||m.bottom>mid.bottom+1||m.height<10)o.push('msg');if(kb.bottom>innerHeight+1||kb.height<70)o.push('kb');
 if(r(document.querySelector('header')).top!==0)o.push('page scrolled');if(r(document.querySelector('header')).height>84)o.push('header');
 if(document.querySelector('#res').hidden&&r(document.querySelector('#res')).height)o.push('empty result box');
 if(document.documentElement.scrollWidth>innerWidth)o.push('overflow x');return o}"""
def check(c,w):
    if not c:raise AssertionError(w)
def go(pg,name):
    pg.click('#menu');pg.locator('#nav button',has_text=name).first.click();pg.wait_for_timeout(60)
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    for key,(w,h) in SIZES.items():
        if sys.argv[1:] and key not in sys.argv[1:]:continue
        cx=b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True)
        pg=cx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.add_init_script(MOCK);pg.goto(URL);pg.evaluate(SEED);pg.reload()
        shot=lambda n:pg.screenshot(path=str(SHOTS/f'{key}-{n}.png'))
        keys=lambda:pg.evaluate("[...document.querySelectorAll('.k')].map(k=>+k.dataset.n).sort((a,b)=>a-b)")
        shot('home');pg.click('#menu');shot('menu');pg.click('#menu')
        pg.click('#conn');pg.wait_for_timeout(50);check(pg.evaluate('__wl')==1,'wake lock on')
        # lesson 1: the question, the message and the keys
        go(pg,'หา C');check((keys()[0],keys()[-1])==(36,84),'1d range')
        go(pg,'D และ E');check((keys()[0],keys()[-1])==(48,72),'1e range')
        pg.evaluate('hit(65)');pg.wait_for_timeout(60);shot('find')
        check(pg.evaluate('__buzz.length')==1,'wrong note vibrates')
        # every practice step fits before playing
        for s in ('ไล่ 5 นิ้ว','ฝึกอ่าน','จังหวะกับโน้ตเดียว','5 นิ้วตามจังหวะ','Lamb: หาโน้ต','Lamb: เต็มเพลง','Joy: หาโน้ต','Joy: เต็มเพลง'):
            go(pg,s);check(keys()==list(range(60,68)),'lesson 2 range')
            bad=pg.evaluate(VIEW,0);check(not bad,f'{key} {s}: {bad}')
        pg.wait_for_timeout(150);shot('tempo')
        # play a whole song note by note: the staff must follow
        go(pg,'Lamb: หาโน้ต');N=pg.evaluate("[...document.querySelectorAll('.n')].map(g=>+g.dataset.n)")
        for i,n in enumerate(N):
            pg.wait_for_timeout(420 if pg.evaluate(f"+document.querySelector('#n{i}').dataset.b%8")==0 else 20)
            bad=pg.evaluate(VIEW,i);check(not bad,f'{key} note {i}: {bad}')
            if i==3:pg.evaluate('hit(67)');pg.wait_for_timeout(120);shot('wrong')
            if i==14:shot('song')
            if i==14 and key in('port','land'): # turn the phone in the middle of the song
                col="[...document.querySelectorAll('.n')].map(g=>g.getAttribute('color')).join()";was=pg.evaluate(col)
                pg.set_viewport_size({'width':h,'height':w} if key=='port' else {'width':412,'height':760});pg.wait_for_timeout(600)
                check(pg.evaluate(col)==was,'colours kept after rotation');bad=pg.evaluate(VIEW,i);check(not bad,f'rotated: {bad}')
                pg.set_viewport_size({'width':w,'height':h});pg.wait_for_timeout(600)
            pg.evaluate(f'hit({n})')
        pg.wait_for_timeout(500);shot('result')
        r=pg.evaluate("(()=>{const a=document.querySelector('#res').getBoundingClientRect(),m=document.querySelector('#main').getBoundingClientRect();return document.querySelector('header').getBoundingClientRect().top===0&&a.height>0&&a.top>=m.top-1&&a.bottom<=m.bottom+1})()")
        check(r,'result visible')
        # in time: playhead stays visible in the second half
        go(pg,'Joy: เต็มเพลง');pg.select_option('#bpm','100');pg.select_option('#seg','1');pg.click('#start');pg.wait_for_timeout(2700+600*5)
        bad=pg.evaluate(VIEW,21);check(not bad,f'{key} tempo: {bad}');check('นับ' not in pg.inner_text('#msg'),'count-in text stuck');shot('tempo2');pg.click('#start')
        go(pg,'5 นิ้วตามจังหวะ');pg.click('#demo');pg.wait_for_timeout(700);shot('demo')
        # two fingers on the screen keys: nothing stays stuck
        pg.evaluate("""()=>{const f=(t,n,id)=>document.querySelector(`.k[data-n="${n}"]`).dispatchEvent(new PointerEvent(t,{bubbles:true,pointerId:id}));f('pointerdown',60,1);f('pointerdown',64,2);f('pointerup',60,1);f('pointercancel',64,2)}""")
        check(pg.locator('.k.down').count()==0,'stuck key')
        # the lock is taken again after the system drops it
        pg.evaluate('__lock.release()');check(pg.evaluate('__wl')==0,'released');pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        pg.wait_for_timeout(30);check(pg.evaluate('__wl')==1,'wake lock back')
        # settings are kept next to the progress
        pg.click('#menu');pg.uncheck('[data-set=hand]');pg.uncheck('[data-set=buzz]');check(pg.locator('.fin').count()==0,'hand off')
        pg.reload();sv=pg.evaluate("JSON.parse(localStorage['piano-course-v1'])");check(sv['set']=={'hand':False,'buzz':False,'cue':True} and sv['done']['1a']==1,'settings saved')
        print(key,w,h,'ok','errs',errs);check(not errs,errs);cx.close()
