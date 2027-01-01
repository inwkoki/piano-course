# Theory and note reading: written position of every note, each step can be passed, phone layout. Any failed check raises.
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
SHOTS=ROOT/'tests'/'shots';SHOTS.mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
MOCK="""
window.__in={name:'FP-10',state:'connected',onmidimessage:null};
navigator.requestMIDIAccess=async()=>({inputs:new Map([['a',__in]]),outputs:new Map()});
window.hit=n=>{const s=b=>__in.onmidimessage({data:b,timeStamp:performance.now()});s([0x90,n,70]);s([0x80,n,0])};
"""
# distance from Middle C's line, 7 units a step: bottom line E4=86, middle line B4=58, top line F5=30
Y={60:100,62:93,64:86,65:79,67:72,69:65,71:58,72:51,74:44,76:37,77:30,79:23}
FIND={'หาครึ่งเสียง':[1,5,6,2,0,6,4,8],'สร้างบันไดเสียง':[0,2,4,5,7,9,11,0,7,9,11,0,2,4,6,7]}
POOL={'จุดจำ 3 ตัว':{60,67,72},'โน้ตทับเส้น':{64,67,71,74,77},'โน้ตในช่อง':{65,69,72,76},'อ่าน: ก้าวกับข้าม':{60,62,64,65,67},'รวม C4':set(Y)}
def check(c,w):
    if not c:raise AssertionError(w)
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    for key,(w,h) in {'pc':(1366,680),'port':(412,760),'land':(891,330)}.items():
        ph=key!='pc';pg=b.new_context(viewport={'width':w,'height':h},is_mobile=ph,has_touch=ph,device_scale_factor=2 if ph else 1).new_page()
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.add_init_script(MOCK);pg.goto(URL);pg.click('#conn')
        if ph:pg.click('#menu')
        check(pg.locator('#nav button',has_text='วางมือที่ C').is_disabled(),'lesson 2 still locked')
        pg.locator('#nav button',has_text='โน้ตมีแค่ 7 ชื่อ').click() # open for a new learner
        seen=0
        for i in range(1,13):
            t=pg.evaluate("document.querySelector('main h2').textContent")
            pg.wait_for_timeout(80);pg.screenshot(path=str(SHOTS/f'{key}-r{i}.png'))
            check(pg.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'{t}: too wide')
            N=pg.evaluate("[...document.querySelectorAll('.n')].map(g=>[+g.dataset.n,+g.querySelector('ellipse').getAttribute('cy')%150])")
            for n,y in N:check(y==Y.get(n,Y.get(n-1)),f'{t}: note {n} drawn at {y}')
            f=next((v for k,v in FIND.items() if k in t),None);pool=next((v for k,v in POOL.items() if k in t),None)
            if f:
                for c in f:pg.evaluate(f'hit({60+c})')
            elif pool:
                seen+=1;ns=[n for n,_ in N];check(len(ns)==16 and set(ns)<=pool,f'{t}: {ns}')
                if 'ก้าว' in t:check(all(0<abs(Y[a]-Y[b])<=14 for a,b in zip(ns,ns[1:])),'steps and skips only')
                pg.evaluate('hit(61)');m=pg.inner_text('#msg');check('undefined' not in m,m)
                for n in ns:pg.evaluate(f'hit({n})')
            else:
                if pg.locator('#demo').count():pg.click('#demo');pg.wait_for_timeout(350);check(pg.locator('.k.next').count()>0,t+': example')
                if 'เส้นและช่อง' in t:
                    pg.wait_for_timeout(4200);check(pg.evaluate("document.querySelector('#n3').getAttribute('color')")=='#2b6fd6','spaces stay blue')
                pg.click('#nextb');continue
            check(pg.inner_text('#res h3')=='ผ่าน',f'{t}: '+pg.inner_text('#res'))
            if i<12:pg.click('#nextb')
        check(seen==5,seen);check('จบหมวด' in pg.inner_text('#res'),'end text')
        check(pg.evaluate("Object.keys(JSON.parse(localStorage['piano-course-v1']).done).length")==12,'saved')
        print(key,'ok','errs',errs);check(not errs,errs)
