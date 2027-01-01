from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
SHOTS=ROOT/'tests'/'shots';SHOTS.mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
MOCK="""
window.__in={name:'Roland Digital Piano',state:'connected',onmidimessage:null};window.__sent=[];
window.__out={name:'Roland Digital Piano',state:'connected',send:m=>__sent.push(m)};
navigator.requestMIDIAccess=async()=>({inputs:new Map([['a',__in]]),outputs:new Map([['a',__out]])});
window.hit=(n,v=70,ms=80)=>{__in.onmidimessage({data:[0x90,n,v],timeStamp:performance.now()});setTimeout(()=>__in.onmidimessage({data:[0x90,n,0],timeStamp:performance.now()}),ms)};
"""
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required']);
    # real API exists on file://?
    q=b.new_page();q.goto(URL);print('secure',q.evaluate("[isSecureContext,!!navigator.requestMIDIAccess]"));q.close()
    pg=b.new_page(viewport={'width':1366,'height':680});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.add_init_script(MOCK);pg.goto(URL)
    pg.click('#conn');pg.wait_for_timeout(200);print(pg.inner_text('#stat'))
    shot=lambda n:pg.screenshot(path=str(SHOTS/(n+'.png')))
    shot('1a');pg.click('#nextb');shot('1b');pg.click('#nextb')
    def answer():
        for _ in range(40):
            a=pg.inner_text('#ask') if pg.query_selector('#ask') else ''
            if not a:break
            m={'C':60,'D':62,'E':64,'F':65,'G':67,'A':69,'B':71,'Middle C':60}
            n=m.get(a) or (61 if '2 ตัว' in a else 66 if '3 ตัว' in a else 72 if 'ขวา' in a else 48)
            pg.evaluate(f'hit({n})');pg.wait_for_timeout(20)
    answer();print('1c',pg.inner_text('#res h3'));pg.click('#nextb')
    pg.evaluate('hit(62)');pg.wait_for_timeout(50);shot('1d')
    for n in (24,36,36,48,60,72):pg.evaluate(f'hit({n})')
    print('1d',pg.inner_text('#res'));pg.click('#nextb')
    for s in '1e 1f 1g 1h'.split():
        answer();print(s,pg.inner_text('#res h3'));pg.click('#nextb')
    shot('2a');
    def waitrun():
        for _ in range(60):
            n=pg.evaluate("""()=>{const g=[...document.querySelectorAll('.n')].find(g=>g.getAttribute('color')=='#2b6fd6');if(!g)return 0;const cy=+g.querySelector('ellipse').getAttribute('cy')%150;return {100:60,93:62,86:64,79:65,72:67}[cy]}""")
            if not n:break
            pg.evaluate(f'hit({n},{60+n%7})');pg.wait_for_timeout(15)
        print(pg.inner_text('#res'))
    def tempo(bias=0,bpm='100'):
        pg.select_option('#bpm',bpm);pg.wait_for_timeout(50)
        pg.evaluate("""(bias)=>{const t0=performance.now()+300;document.querySelector('#start').click();const beat=600;
         const g=[...document.querySelectorAll('.n')].map(g=>({x:+g.dataset.x,cy:+g.querySelector('ellipse').getAttribute('cy')}));
         g.forEach(o=>{const l=Math.floor(o.cy/150),n={100:60,93:62,86:64,79:65,72:67}[o.cy%150],b=l*16+(o.x-102)/55.5;setTimeout(()=>hit(n,70+b%5,450),300+4*beat+b*beat+bias)})}""",bias)
    pg.click('#nextb');shot('2b');waitrun();pg.click('#nextb');shot('2c');pg.click('#nextb')
    pg.evaluate('hit(71)');waitrun();pg.click('#nextb');shot('2e');pg.click('#nextb')
    tempo();pg.wait_for_timeout(2700+4800);shot('2f');pg.wait_for_selector('#res:not([hidden])',timeout=20000);print(pg.inner_text('#res'));pg.click('#nextb')
    tempo(170);pg.wait_for_selector('#res:not([hidden])',timeout=20000);print('late',pg.inner_text('#res'));shot('2g')
    pg.click('#skip');waitrun();pg.click('#nextb')
    pg.select_option('#seg','1');pg.click('#start');pg.wait_for_timeout(300);pg.click('#start');print(pg.inner_text('#msg'),pg.inner_text('#start'))
    pg.click('#demo');pg.wait_for_timeout(2000);print('sent',pg.evaluate('__sent.length'));shot('2i')
    pg.reload();print('resume',pg.inner_text('main h2'))
    pg.set_viewport_size({'width':390,'height':780});shot('m')
    print('errs',errs,pg.evaluate("document.documentElement.scrollWidth"))
