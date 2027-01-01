from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
SHOTS=ROOT/'tests'/'shots';SHOTS.mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
M="""const ch=new EventTarget();ch.startNotifications=async()=>{};window.w=[];ch.writeValueWithoutResponse=async b=>w.push([...b]);
const dev=new EventTarget();dev.name='FP-10';dev.gatt={connect:async()=>({getPrimaryService:async()=>({getCharacteristic:async()=>ch})}),disconnect(){}};
Object.defineProperty(navigator,'bluetooth',{value:{requestDevice:async()=>dev}});window.dev=dev;
window.pk=a=>{ch.value=new DataView(new Uint8Array(a).buffer);ch.dispatchEvent(new Event('characteristicvaluechanged'))}"""
with sync_playwright() as p:
    b=p.chromium.launch();g=b.new_page(viewport={'width':1366,'height':680});e=[];g.on('pageerror',lambda x:e.append(str(x)))
    g.goto(URL);print('real bt api',g.evaluate('!!navigator.bluetooth'));g.screenshot(path=str(SHOTS/'home.png'))
    g.add_init_script(M);g.reload();g.click('#bt');g.wait_for_timeout(100);print(g.inner_text('#stat'))
    S=lambda:g.inner_text('#live').replace('\n',' ')+' down='+str(g.evaluate("[...document.querySelectorAll('.down')].map(k=>k.dataset.n)"))
    g.evaluate('pk([0x81,0x85,0x90,60,77])');print(S())
    g.evaluate('pk([0x81,0x90,0xFE])');g.evaluate('pk([0x81,0x95,0x90,64,50,67,51,0x96,60,0])');print('running',S())
    g.evaluate('pk([0x81,0x99,0xB0,64,127])');print(S())
    g.evaluate("dev.dispatchEvent(new Event('gattserverdisconnected'))");print(g.inner_text('#stat'),S(),e)
