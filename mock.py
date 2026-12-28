"""Synthetic browser smoke test. No access to real devices or notebook."""
import os, sys, threading, time, json, subprocess as sp, tempfile
sys.dont_write_bytecode = True
import takes as t

browser_path = os.getenv('CHROME') or '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
if not t.FF or not t.P(browser_path).is_file():
    sys.exit('Install FFmpeg and Chrome to run the full synthetic smoke test.')
if not __debug__:
    sys.exit('Run tests without -O.')
t.self_test()
orig = (t.APP / 'panel.html').read_text(encoding='utf8')
fixture="""
const stream=()=>{
 const cv=document.createElement('canvas');cv.width=320;cv.height=180;const c=cv.getContext('2d')
 setInterval(()=>{c.fillStyle='#333';c.fillRect(0,0,320,180);c.fillStyle='white';c.fillRect(Math.floor(performance.now()/10)%270,60,45,45)},33)
 const ac=new AudioContext();let dest=ac.createMediaStreamDestination()
 const src=ac.createConstantSource();src.offset.value=0;src.connect(dest);src.start();ac.resume()
 window.synthetic=window.synthetic||[];window.synthetic.push({cv,ac,dest,src})
 const s=cv.captureStream(24);s.addTrack(dest.stream.getAudioTracks()[0])

 s.getVideoTracks()[0].getSettings=()=>({displaySurface:'browser'})
 return s
}
navigator.mediaDevices.enumerateDevices=async()=>[]
navigator.mediaDevices.getUserMedia=async()=>stream()
navigator.mediaDevices.getDisplayMedia=async()=>stream()
"""
run="""
;(async()=>{
 try{
 for(let i=0;i<50&&!controlling;i++)await sleep(100)
 await prepare();await share();await sleep(850)
 if(state!=='preview'||!a||!b)throw Error('no preview')
 await record();if(state!=='recording')throw Error('no recorder')
 await sleep(3800)
 $('note').value='synthetic';$('mark').click();await sleep(200)
 const obsolete=rec[0]
 await end('manual')
 if(state!=='off'||a||b||!$('title').innerText.includes('Take saved'))throw Error('not saved')
 await prepare();await sleep(800);await record()
 obsolete.m.onerror()
 if(state!=='recording')throw Error('stale callback')
 await sleep(3000);document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));await sleep(1300)
 if(state!=='off'||a||b)throw Error('escape')
 document.title='PASS'
 }catch(e){document.title='FAIL '+e.name+' '+e.message}
 await fetch('synthetic',{method:'POST',body:JSON.stringify([document.title,state,done,pending,rec.map(x=>[x.n,x.error]),$('guide').innerText])})
})()
"""
outcome = []
class Tester(t.Handler):
    def do_POST(self):
        if self.valid() and self.path.endswith('/synthetic'):
            payload=self.rfile.read(int(self.headers['Content-Length']))
            outcome.append(json.loads(payload)[0])
            return self.send({})
        return super().do_POST()

with tempfile.TemporaryDirectory(prefix='camera-check-') as tmp:
    root=t.P(tmp)
    t.BASE=root/'takes'
    t.BASE.mkdir()
    t.NOTES=root/'clips'
    t.NOTES.mkdir()
    t.APP=root
    (root/'panel.html').write_text(orig.replace('<script>','<script>'+fixture).replace('</script>',run+'</script>'),encoding='utf8')
    srv=t.http.server.ThreadingHTTPServer(('127.0.0.1',0),Tester)
    t.host='127.0.0.1:'+str(srv.server_port)
    url='http://'+t.host+'/'+t.token+'/'
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    browser=sp.Popen([browser_path,'--headless','--disable-background-networking','--no-first-run','--disable-sync','--disable-extensions','--disable-component-update','--autoplay-policy=no-user-gesture-required','--user-data-dir='+str(root/'test-profile'),url],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    try:
        rows=[]
        for i in range(40):
            time.sleep(1)
            rows=t.summary()['rows']
            if outcome and outcome[0]!='PASS':raise RuntimeError(outcome[0])
            if outcome and len(rows)==2 and all(x['state']=='saved' and x['review'] in ('original only','ready') for x in rows):break
        assert outcome == ['PASS'], str(outcome)
        assert len(rows)==2 and all(x['state']=='saved' for x in rows),str(rows)
        assert any(x['review']=='ready' for x in rows)
        both=next(x for x in rows if x['review']=='ready')
        d=t.BASE/both['sid']
        assert t.read(d/'session.json')['markers'][0]['label']=='synthetic'
        # An empty match list is different from an interrupted take with no links.
        assert t.read(d/'Time links.json') == []
        begin=round(t.read(d/'session.json')['start']*1000)
        clip=f'{begin+100}_aaaaaaaaaaaa'
        (t.NOTES/(clip+'.txt')).write_text('synthetic late note')
        assert t.link(d)['count']==1
        assert t.read(d/'Time links.json')==[dict(id=clip,start_ms=100,end_ms=100)]
        tmp=t.locate(t.BASE,t.start(t.BASE,['front'],time.time()))
        b=(d/'front.webm').read_bytes()
        t.put(tmp,'front',0,b[:int(len(b)*.84)])
        j=t.read(tmp/'session.json');j['last']-=60;t.write(tmp/'session.json',j)
        for n in range(t.PAGE_SIZE):
            newer=t.BASE/f'99991231-235959-{n:08x}'
            newer.mkdir()
            t.write(newer/'session.json',dict(state='saved'))
        first=t.summary()
        assert len(first['rows'])==t.PAGE_SIZE and first['before']
        assert any(r['sid']==tmp.name and r['state']=='open' for r in t.summary(first['before'])['rows'])
        assert 'front' in t.recover(tmp) and t.read(tmp/'session.json')['state']=='partial'
        assert (tmp/'front.webm').read_bytes()==b[:int(len(b)*.84)]
        assert not (tmp/'Time links.json').exists()
        print('PASS normal, two streams, marker, manual stop, single, Escape, interrupted original retained, remux, review, late links, older take recovery')
    finally:
        browser.terminate()
        browser.wait(timeout=12)
        srv.shutdown()
        srv.server_close()
        time.sleep(.6)
