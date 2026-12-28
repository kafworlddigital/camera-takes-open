"""On-demand Camera Takes server. Its only listener is on the Mac's loopback."""
import hashlib, heapq, http.server, json, os, pathlib, re, struct
import secrets, shutil, subprocess as sp, sys, tempfile, threading, time
P = pathlib.Path
APP = P(__file__).resolve().parent
BASE = P.home() / 'Movies' / 'Camera Takes'
NOTES = P.home() / 'Library' / 'Application Support' / 'Spoken Notes Local' / 'Clips'
FF = shutil.which('ffmpeg') or next((str(p) for p in
    [P('/opt/homebrew/bin/ffmpeg'), P('/usr/local/bin/ffmpeg')] if os.access(p, os.X_OK)), None)
os.umask(0o077)
lock=threading.RLock()
recovering=set()
token=secrets.token_urlsafe(32)
SID=re.compile(r'[0-9]{8}-[0-9]{6}-[0-9a-f]{8}')


def write(p,val):
    tmp=p.with_name('.'+p.name+'.pending')
    with tmp.open('w',encoding='utf8') as f:
        json.dump(val,f,separators=(',',':'),allow_nan=False)
        f.flush();os.fsync(f.fileno())
    os.replace(tmp,p)


def read(p):
    return json.loads(p.read_bytes())


def start(base,tracks,at):
    if tracks not in [['front'],['front','second']]:raise ValueError()
    if abs(time.time()-at)>15: raise ValueError('clock')
    if shutil.disk_usage(base).free<2_500_000_000:raise ValueError('space')
    sid=time.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(4)
    d=base/sid
    d.mkdir(mode=0o700)
    write(d/'session.json',dict(sid=sid,start=at,state='open',tracks={t:{'seq':0,'bytes':0} for t in tracks},markers=[]))
    return sid


def locate(base,sid):
    if not SID.fullmatch(sid): raise ValueError()
    d=base/sid
    if d.is_symlink() or not d.is_dir():raise ValueError()
    return d


def put(d,k,n,b):
    if d in recovering:raise ValueError('busy')
    j=read(d/'session.json')
    if k not in j['tracks'] or j['state']!='open' or not b:raise ValueError()
    t=j['tracks'][k];h=hashlib.sha256(b).hexdigest()
    p=d/(k+'.webm')
    if n==t['seq']-1 and t.get('hash')==h and p.stat().st_size==t['bytes']:return t['seq']
    if n!=t['seq'] or p.is_symlink() or (p.stat().st_size if p.exists() else 0)!=t['bytes']:raise ValueError('gap')
    if shutil.disk_usage(d).free<1_500_000_000:raise ValueError('space')
    with p.open('ab') as f:
        f.write(b); f.flush(); os.fsync(f.fileno())
    t.update(seq=n+1,bytes=t['bytes']+len(b),hash=h)
    j['last']=time.time()
    write(d/'session.json',j)
    return n+1


def finish(d,r):
    if d in recovering:raise ValueError('busy')
    j=read(d/'session.json')
    if j['state']!='open' or not 0<r['duration']<7200:raise ValueError()
    for k,t in j['tracks'].items():
        if not t['seq'] or t['seq']!=r['counts'].get(k) or (d/(k+'.webm')).stat().st_size!=t['bytes']:raise ValueError('gap')
    at=float(r.get('at',j['start']))
    if not 0<=at-j['start']<=30:raise ValueError('clock')
    j.update(start=at,end=at+r['duration'],duration=r['duration'],state='saved',reason=str(r.get('reason',''))[:64])
    j['flags']=[x for x in r.get('flags',[]) if x in ['quiet','stalled','slow disk','input ended','tab ended','hidden','short take']]
    gap=r.get('clockGap')
    if gap is not None:
        if any(type(gap[k]) is not int for k in ('from_ms','wall_ms','elapsed_ms')):raise ValueError('clock')
        if not 0<=gap['from_ms']<=gap['elapsed_ms']<=round(r['duration']*1000)+1:raise ValueError('clock')
        j['clock_gap']={k:gap[k] for k in ('from_ms','wall_ms','elapsed_ms')}
        j['flags'].append('timing gap')
    write(d/'session.json',j)
    return j


def recover(d):
    j=read(d/'session.json')
    if not FF:raise ValueError('ffmpeg')
    if j['state']!='open' or time.time()-j.get('last',j['start'])<15:raise ValueError('busy')
    result={}
    for k,t in j['tracks'].items():
        if k not in ('front','second'):raise ValueError()
        src=d/(k+'.webm')
        if src.is_symlink() or not src.exists() or src.stat().st_size==0:continue
        dest=d/(k+'-recovered-'+secrets.token_hex(3)+'.mkv')
        rc=sp.run([FF,'-nostdin','-loglevel','error','-n','-f','webm','-protocol_whitelist','file','-i',str(src),'-map','0:v','-map','0:a','-c','copy',str(dest)],timeout=90,capture_output=True)
        if rc.returncode==0 and dest.stat().st_size>1000:
            probe=sp.run([FF,'-nostdin','-v','error','-protocol_whitelist','file','-i',str(dest),'-map','0:v:0','-frames:v','1','-vf','scale=2:2','-f','rawvideo','-'],timeout=15,capture_output=True)
            if probe.returncode==0 and probe.stdout:result[k]=dest.name
    if result:
        j.update(state='partial',recovered=result,missing_tracks=sorted(set(j['tracks'])-set(result)),end_unknown=True)
        write(d/'session.json',j)
    return result


def check_files(d,tracks):
    inputs=[]
    for k in tracks:
        p=d/(k+'.webm')
        if p.stat().st_size!=tracks[k]['bytes']:raise ValueError('size')
        inputs+=['-f','webm','-protocol_whitelist','file','-i',str(p)]
    # Decode a probe of each input. Do not assume a complete transfer from file size alone.
    for k in tracks:
        check=sp.run([FF,'-nostdin','-v','error','-xerror','-f','webm','-protocol_whitelist','file','-i',str(d/(k+'.webm')),'-map','0:v:0','-map','0:a:0','-t','1','-f','null','-'],capture_output=True,timeout=25)
        if check.returncode:raise ValueError('decode')
    return inputs


def export(d):
    j=read(d/'session.json')
    if not FF:
        write(d/'check.json',dict(review='originals only (FFmpeg absent)'))
        return
    try:
        inputs=check_files(d,j['tracks'])
        with lock:write(d/'check.json',dict(probe='passed',review='building'))
        if 'second' not in j['tracks']:
            write(d/'check.json',dict(probe='passed',review='original only'));return
        if shutil.disk_usage(d).free<1_500_000_000+j['duration']*1300000:raise ValueError('space')
        dest=d/'Both views.mp4'
        tmp=d/'Review.partial.mp4'
        scale='fps=30,scale=1280:720:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1280:720:(ow-iw)/2:(oh-ih)/2:black,setsar=1'
        filt='[0:v]'+scale+'[l];[1:v]'+scale+'[r];[l][r]hstack=inputs=2:shortest=1[v]'
        encoders=sp.run([FF,'-hide_banner','-encoders'],capture_output=True,timeout=10).stdout
        codec=['libx264','-preset','veryfast'] if b'libx264 ' in encoders else ['mpeg4']
        a=sp.run([FF,'-nostdin','-v','error','-n']+inputs+['-filter_complex',filt,'-map','[v]','-map','0:a:0','-c:v',*codec,'-pix_fmt','yuv420p','-b:v','8M','-c:a','aac','-b:a','160k','-movflags','+faststart',str(tmp)],capture_output=True,timeout=max(100,j['duration']*3))
        if a.returncode or tmp.stat().st_size<1000:raise ValueError('review')
        tmp.replace(dest)
        write(d/'check.json',dict(probe='passed',review='ready'))
    except Exception as e:
        write(d/'check.json',dict(probe='check files',review='unavailable'))

CLIP = re.compile(r'(\d{13})_[a-f0-9]{12}\.(wav|txt)', re.ASCII)


def wav_ms(path):
    """Inspect RIFF headers, skipping audio samples and metadata."""
    size = path.stat().st_size
    with path.open('rb', buffering=0) as f:
        riff, _, wave = struct.unpack('<4sI4s', f.read(12))
        if (riff, wave) != (b'RIFF', b'WAVE'):
            raise ValueError()
        pcm = False
        while f.tell() + 8 <= size:
            tag, length = struct.unpack('<4sI', f.read(8))
            start = f.tell()
            if start + length > size:
                break
            if tag == b'fmt ' and length >= 16:
                fmt, chans, rate, bps, align, bits = struct.unpack('<HHIIHH', f.read(16))
                if fmt == 65534 and length >= 40:
                    f.seek(start + 24)
                    fmt = struct.unpack('<I', f.read(4))[0]
                pcm = (fmt, chans, rate, bps, align, bits) == (1, 1, 16000, 32000, 2, 16)
            elif tag == b'data' and pcm and length and length % 2 == 0:
                return (length + 31) // 32
            f.seek(start + length + (length % 2))
    raise ValueError()


def matches(folder, begin, end):
    """Half-open time intervals. A typed thought has a single timestamp."""
    rows = {}
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError('missing')
    if begin>=end:
        return []
    for p in folder.iterdir():
        m = CLIP.fullmatch(p.name)
        if not m or p.is_symlink() or not p.is_file():
            continue
        stamp = int(m[1])
        if stamp >= end:
            continue
        if m[2] == 'txt':
            if stamp >= begin:
                rows.setdefault(p.stem, (stamp, stamp))
            continue
        try:
            stop = stamp + wav_ms(p)
        except (OSError, ValueError, struct.error):
            continue
        if stop > begin:
            rows[p.stem] = max(begin, stamp), min(end, stop)
    return [dict(id=k, start_ms=a-begin, end_ms=b-begin)
            for k, (a,b) in sorted(rows.items())]


def link(d):
    j = read(d/'session.json')
    if j['state'] != 'saved':
        raise ValueError()
    begin = round(j['start']*1000)
    end = round(j['end']*1000)
    if 'clock_gap' in j:
        end = min(end, begin+j['clock_gap']['from_ms'])
    items = matches(NOTES, begin, end)
    with lock:
        write(d/'Time links.json', items)
    return dict(count=len(items))


PAGE_SIZE = 10


def take_page(base, before=None):
    """Use an exclusive session ID cursor so new saves do not shift older pages."""
    if before is not None and (not isinstance(before, str) or not SID.fullmatch(before)):
        raise ValueError('cursor')
    sessions = (d for d in base.iterdir() if SID.fullmatch(d.name)
                and (before is None or d.name < before) and not d.is_symlink() and d.is_dir())
    page = heapq.nlargest(PAGE_SIZE + 1, sessions, key=lambda d: d.name)
    rows=[]
    for d in page[:PAGE_SIZE]:
        try:
            j=read(d/'session.json')
            c=read(d/'check.json') if (d/'check.json').is_file() else {}
            info=dict(sid=d.name,state=j['state'],seconds=round(j.get('duration',0)),review=c.get('review',''),flags=j.get('flags',[]))
            if j['state']=='partial':
                recovered=sorted(j.get('recovered',{}))
                info.update(recovered=recovered,missing=sorted(set(j['tracks'])-set(recovered)))
            if 'clock_gap' in j:info.update(linkUntil=j['clock_gap']['from_ms'])
            if (d/'Time links.json').exists():
                links=read(d/'Time links.json')
                info.update(notes=len(links))
            rows.append(info)
        except Exception:rows.append(dict(sid=d.name,state='check folder'))
    return dict(rows=rows, before=rows[-1]['sid'] if len(page)>PAGE_SIZE else None)


def summary(before=None):
    return dict(**take_page(BASE, before),free=round(shutil.disk_usage(BASE).free/1e9,1),ffmpeg=bool(FF),notes=NOTES.is_dir() and not NOTES.is_symlink())


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        base=P(tmp);d=locate(base,start(base,['front','second'],time.time()))
        req=dict(counts=dict(front=1,second=1),duration=1)
        def rejected(fn):
            try:fn()
            except ValueError:return
            raise RuntimeError()
        assert put(d,'front',0,b'abc')==1
        assert put(d,'front',0,b'abc')==1 and (d/'front.webm').stat().st_size==3
        rejected(lambda:put(d,'front',2,b'skip'))
        rejected(lambda:put(d,'front',0,b'other'))
        rejected(lambda:finish(d,req))
        rejected(lambda:locate(base,'../not-a-session'))
        rejected(lambda:recover(d))
        put(d,'second',0,b'second')
        assert finish(d,req)['state']=='saved'
        rejected(lambda:put(d,'front',1,b'more'))
        import wave
        clips = base/'Clips'
        clips.mkdir()
        now = int(time.time()*1000)
        voice = str(now-500)+'_'+secrets.token_hex(6)
        typed = str(now+500)+'_'+secrets.token_hex(6)
        with wave.open(str(clips/(voice+'.wav')), 'wb') as out:
            out.setparams((1, 2, 16000, 0, 'NONE', ''))
            out.writeframes(bytes(32000))
        (clips/(typed+'.txt')).write_text('test')
        (clips/(str(now+1000)+'_'+secrets.token_hex(6)+'.txt')).touch()
        (clips/(str(now)+'_'+secrets.token_hex(6)+'.wav')).touch()
        assert matches(clips,now,now+1000) == [
            dict(id=voice,start_ms=0,end_ms=500), dict(id=typed,start_ms=500,end_ms=500)]
        assert matches(clips,now+501,now+999) == []
        history = base/'history'
        history.mkdir()
        for n in range(PAGE_SIZE+1):
            folder = history/f'20000101-000000-{n:08x}'
            folder.mkdir()
            write(folder/'session.json', dict(state='saved' if n else 'open'))
        latest = take_page(history)
        assert len(latest['rows']) == PAGE_SIZE and latest['before']
        older = take_page(history,latest['before'])
        assert len(older['rows']) == 1 and older['rows'][0]['state'] == 'open'
        assert older['before'] is None
        rejected(lambda:take_page(history,'invalid'))
    return dict(passed=True)


def auto_post(d):
    try:link(d)
    except Exception:pass
    export(d)
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,value,status=200):
        web=isinstance(value,bytes)
        b=value if web else json.dumps(value,allow_nan=False).encode()
        self.send_response(status)
        for k,v in {'Content-Type':('text/html' if web else 'application/json')+'; charset=utf-8','Content-Length':str(len(b)),'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; media-src blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none' "}.items():self.send_header(k,v)
        self.end_headers();self.wfile.write(b)
    def valid(self):return self.headers.get('Host')==host and self.path.startswith('/'+token+'/')
    def do_GET(self):
        if not self.valid() or self.path!='/'+token+'/':return self.send({},404)
        self.send((APP/'panel.html').read_bytes())
    def do_POST(self):
        global last
        if not self.valid() or self.headers.get('Origin')!='http://'+host:return self.send({},403)
        last=time.monotonic()
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<32000000:raise ValueError()
            parts=self.path.split('/')[2:];action=parts[0]
            self.connection.settimeout(15)
            buf=self.rfile.read(n)
            if len(buf)!=n:raise ValueError()
            if action=='chunk':
                with lock:v=put(locate(BASE,parts[1]),parts[2],int(parts[3]),buf)
                return self.send(dict(next=v))
            r=json.loads(buf)
            if action=='health':return self.send(summary(r.get('before')))
            if action=='test':return self.send(self_test())
            if action=='start':
                with lock:sid=start(BASE,r['tracks'],r['at'])
                return self.send(dict(sid=sid))
            if action=='folder' and not r.get('sid'):
                sp.run(['/usr/bin/open',str(BASE)],check=True);return self.send({})
            d=locate(BASE,r['sid'])
            if action=='finish':
                with lock:finish(d,r)
                threading.Thread(target=auto_post,args=(d,),daemon=False).start()
                return self.send(dict(saved=True))
            if action=='marker':
                with lock:
                    if d in recovering:raise ValueError("busy")
                    j=read(d/'session.json')
                    if j['state']!='open':raise ValueError()
                    j['markers'].append(dict(at_s=round(float(r['at']),3),label=str(r['label']).strip()[:160],source='manual'))
                    write(d/'session.json',j)
                return self.send({})
            if action=='link':return self.send(link(d))
            if action=='folder':
                sp.run(['/usr/bin/open',str(d)],check=True)
                return self.send({})
            if action=='recover':
                with lock:
                    if d in recovering:raise ValueError('busy')
                    recovering.add(d)
                try:result=recover(d)
                finally:
                    with lock:recovering.discard(d)
                return self.send(dict(count=len(result)))
            raise ValueError()
        except Exception as e:
            reason=str(e) if str(e) in ['gap','space','busy','clock','missing','ffmpeg'] else 'unavailable'
            self.send(dict(error=reason),409)


def main():
    import fcntl
    global host, last
    BASE.mkdir(exist_ok=True, mode=0o700, parents=True)
    if BASE.is_symlink():
        raise SystemExit('Choose a local Movies/Camera Takes folder.')
    with (BASE/'.controller').open('a+') as guard:
        try:
            fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('Camera Takes is already open. Return to its Chrome tab.')
        with http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler) as srv:
            host = '127.0.0.1:' + str(srv.server_port)
            url = 'http://' + host + '/' + token + '/'
            sp.run(['/usr/bin/open','-a','Google Chrome',url],check=True)
            last = time.monotonic()
            srv.timeout = 2
            print('Keep Terminal open. Close the Camera Takes tab when finished.')
            while time.monotonic()-last < 180:
                srv.handle_request()

if __name__=='__main__':
    if sys.argv[1:] == ['--test']:
        print(json.dumps(self_test()))
    elif sys.platform == 'darwin' and len(sys.argv) == 1:
        main()
    else:
        sys.exit('Run python3 takes.py on macOS or add --test for synthetic checks.')
