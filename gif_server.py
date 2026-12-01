"""Serves your media folders to the phone over the USB cable, for PhoneBox's Custom HTML widgets.

  photos   every photo (loose or in set folders) in one random mosaic, reshuffled every 3 min (photos/)
  genshin  three spots, each cycling through your GIFs with a crossfade, never doubled     (gifs/genshin/)
  focus    live-wallpaper videos (or GIFs), next one every 5 minutes, with an island timer (focus/)

Each view is a page at /page/<name>, shown by a Custom HTML widget with that web address. With ?prev=<page id>
or ?next=<page id>, a swipe past the edge of the panel asks PhoneBox (POST /wrap/<page id>) for the page at the
other end, so the pages go round.

Listens on this PC only (127.0.0.1) and keeps an "adb reverse tcp:8790" rule on the USB phone, so the phone
reaches it through the cable. Nothing is exposed to the network. Kept running by the "PhoneBox keep running"
scheduled task (keep_running.py).
"""
import hashlib, json, os, re, subprocess, threading, time, urllib.parse, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORT = 8790
HERE = os.path.dirname(os.path.abspath(__file__))
FOLDERS = {"photos": os.path.join(HERE, "photos"), "genshin": os.path.join(HERE, "gifs", "genshin"),
           "focus": os.path.join(HERE, "focus")}
TYPES = {".gif": "image/gif", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
         ".mp4": "video/mp4", ".webm": "video/webm"}
ADB = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk", "platform-tools", "adb.exe")
NOWIN = 0x08000000  # CREATE_NO_WINDOW

# ------------------------------------------------------------------------------------------------ shared
CSS = r"""
*{box-sizing:border-box}
:root{color-scheme:dark}
html,body{margin:0;height:100%;background:transparent;overflow:hidden;font-family:Roboto,'Segoe UI',system-ui,sans-serif;color:#eef2f6}
.empty{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;text-align:center;color:#8b97a6;font-size:20px;padding:24px;line-height:1.5}
.tile{position:absolute;overflow:hidden;border-radius:18px;background:#0b0f14;isolation:isolate}
.tile>img,.tile>video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transition:opacity 1.2s ease}
"""

JS_COMMON = r"""
const BASE='';
async function list(folder){try{const r=await fetch(BASE+'/list/'+folder,{cache:'no-store'});return await r.json()}catch(e){return []}}
const src=(folder,name)=>BASE+'/f/'+folder+'/'+encodeURIComponent(name);
const isVideo=n=>/\.(mp4|webm)$/i.test(n);
function media(folder,name){const v=isVideo(name),e=document.createElement(v?'video':'img');
  if(v){e.muted=true;e.defaultMuted=true;e.volume=0;e.loop=true;e.autoplay=true;e.playsInline=true;e.setAttribute('playsinline','');e.setAttribute('muted','')}
  e.src=src(folder,name);return e}
// a picture or video taller than wide is turned a quarter to fill the landscape box
function fitLandscape(e,box){const w=e.videoWidth||e.naturalWidth,h=e.videoHeight||e.naturalHeight;if(!w||!h||h<=w)return;
  const W=box.clientWidth,H=box.clientHeight;e.style.inset='auto';Object.assign(e.style,{width:H+'px',height:W+'px',left:(W-H)/2+'px',top:(H-W)/2+'px',transform:'rotate(-90deg)'})}
// swipe past the first or last page: ask PhoneBox (through this helper) for the page at the other end
(function(){const q=new URLSearchParams(location.search),w={prev:q.get('prev'),next:q.get('next')};if(!w.prev&&!w.next)return;let x0=0,y0=0,t0=0;
  addEventListener('touchstart',e=>{const t=e.touches[0];x0=t.clientX;y0=t.clientY;t0=Date.now()},{passive:true});
  addEventListener('touchend',e=>{const t=e.changedTouches[0],dx=t.clientX-x0,dy=t.clientY-y0;
    if(Date.now()-t0>800||Math.abs(dx)<60||Math.abs(dx)<Math.abs(dy)*1.5)return;
    const to=dx<0?w.next:w.prev;if(to)fetch(BASE+'/wrap/'+encodeURIComponent(to),{method:'POST'}).catch(()=>{})},{passive:true})})();
"""

# ------------------------------------------------------------------------------------------------ photos
PHOTOS_CSS = ""
PHOTOS_BODY = '<div id="g"></div>'
PHOTOS_JS = r"""
// every photo of every set on one page: a random mosaic that fills the page, each tile filled (cropped, never
// letterboxed); a new shuffle every SHUFFLE with a crossfade
const G=8,SHUFFLE=3*60*1000;let all=[],cur=null;
async function getSets(){try{const r=await fetch(BASE+'/sets',{cache:'no-store'});return await r.json()}catch(e){return []}}
function shuffle(a){a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
// cut the rectangle in two along its longer side, share the photos between the halves, repeat
function cut(x,y,w,h,items,out){if(items.length===1){out.push([items[0],x,y,w,h]);return}
  const n=items.length,k=Math.max(1,Math.min(n-1,Math.round(n*(0.35+Math.random()*0.3)))),f=k/n;
  if(w>=h*1.1||(w>=h*0.9&&Math.random()<0.5)){const w1=(w-G)*f;cut(x,y,w1,h,items.slice(0,k),out);cut(x+w1+G,y,w-w1-G,h,items.slice(k),out)}
  else{const h1=(h-G)*f;cut(x,y,w,h1,items.slice(0,k),out);cut(x,y+h1+G,w,h-h1-G,items.slice(k),out)}}
function draw(){const g=document.getElementById('g');if(!all.length){cur=null;
    g.innerHTML='<div class=empty>Put photos in Desktop\PhoneBox\photos<br>(loose or in set folders)</div>';return}
  g.querySelector('.empty')?.remove();
  const layer=document.createElement('div');Object.assign(layer.style,{position:'absolute',inset:0,opacity:0,transition:'opacity 1.2s ease'});
  const tiles=[];cut(0,0,innerWidth,innerHeight,shuffle(all),tiles);let left=tiles.length;
  const done=()=>{if(--left>0)return;layer.style.opacity=1;const old=cur;cur=layer;if(old){old.style.opacity=0;setTimeout(()=>old.remove(),1300)}};
  for(const [p,x,y,w,h] of tiles){const d=document.createElement('div');d.className='tile';
    Object.assign(d.style,{left:x+'px',top:y+'px',width:w+'px',height:h+'px'});
    const im=document.createElement('img');im.onload=done;im.onerror=done;
    im.src=BASE+'/p/'+encodeURIComponent(p.set)+'/'+encodeURIComponent(p.file)+'?w='+Math.round(Math.max(w,h)*devicePixelRatio);
    d.append(im);layer.append(d)}
  g.append(layer)}
async function refresh(){const sets=await getSets();const n=sets.flatMap(s=>s.files.map(f=>({set:s.name,file:f})));
  if(JSON.stringify(n)!==JSON.stringify(all)){all=n;draw()}}
refresh();setInterval(draw,SHUFFLE);setInterval(refresh,60000);addEventListener('resize',draw);
"""

# ------------------------------------------------------------------------------------------------ genshin
GENSHIN_CSS = ""
GENSHIN_BODY = '<div id="g"></div>'
GENSHIN_JS = r"""
const G=8,EVERY=20000;let names=[],tiles=[],turn=0,last=-1;
function show(t,i){const name=names[i],e=media('genshin',name);e.style.opacity=0;t.i=i;t.d.append(e);
  const go=()=>{fitLandscape(e,t.d);e.style.opacity=1;const old=t.cur;t.cur=e;if(old){old.style.opacity=0;setTimeout(()=>old.remove(),1300)}};
  if(e.tagName==='IMG'){e.onload=go;e.onerror=go}else{e.onloadeddata=go;e.onerror=go}}
function layout(){const g=document.getElementById('g');g.innerHTML='';tiles=[];
  if(!names.length){g.innerHTML='<div class=empty>Put GIFs in Desktop\\PhoneBox\\gifs\\genshin</div>';return}
  const W=innerWidth,H=innerHeight,n=Math.min(names.length,3);let boxes;
  if(n===1)boxes=[[0,0,W,H]];
  else if(n===2)boxes=[[0,0,(W-G)/2,H],[(W+G)/2,0,(W-G)/2,H]];
  else{const lw=Math.round(W*0.64),h=(H-G)/2;boxes=[[0,0,lw,H],[lw+G,0,W-lw-G,h],[lw+G,h+G,W-lw-G,h]]}
  boxes.forEach(([x,y,w,h],k)=>{const d=document.createElement('div');d.className='tile';
    Object.assign(d.style,{left:x+'px',top:y+'px',width:w+'px',height:h+'px'});g.append(d);
    const t={d,cur:null,i:-1};tiles.push(t);show(t,k)});last=tiles.length-1}
// one spot changes at a time, to the next GIF in line that no spot is showing
function next(){if(names.length<=tiles.length)return;const t=tiles[turn%tiles.length];turn++;
  const shown=new Set(tiles.map(x=>x.i));let i=last;do{i=(i+1)%names.length}while(shown.has(i));last=i;show(t,i)}
async function refresh(){const n=await list('genshin');if(JSON.stringify(n)!==JSON.stringify(names)){names=n;turn=0;layout()}}
setInterval(next,EVERY/3);refresh();setInterval(refresh,60000);addEventListener('resize',layout);
"""

# ------------------------------------------------------------------------------------------------ focus
FOCUS_CSS = r"""
#bg{position:absolute;inset:0;border-radius:18px;overflow:hidden;background:#05070a;isolation:isolate}
#bg>video,#bg>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transition:opacity 1.2s ease}
#island{position:absolute;top:14px;left:50%;transform:translateX(-50%);height:52px;min-width:150px;padding:0 22px 0 14px;
  border-radius:999px;background:#000;display:flex;align-items:center;gap:12px;box-shadow:0 6px 24px rgba(0,0,0,.45);
  transition:min-width .45s cubic-bezier(.2,.9,.3,1.2),height .45s cubic-bezier(.2,.9,.3,1.2),padding .45s;user-select:none;
  -webkit-tap-highlight-color:transparent;cursor:pointer;z-index:2}
#island.run{min-width:300px}
#island.big{height:96px;min-width:420px;padding:0 30px 0 18px}
#ring{width:30px;height:30px;flex:none;transition:width .45s,height .45s}#island.big #ring{width:64px;height:64px}
#ring circle{fill:none;stroke-width:4}#ring .bgc{stroke:#222}#ring .fg{stroke:#ff9f43;stroke-linecap:round;transition:stroke-dashoffset 1s linear,stroke .3s}
#island.brk #ring .fg{stroke:#34d399}
#txt{display:flex;flex-direction:column;line-height:1.05}
#label{font-size:13px;color:#9aa4b2;letter-spacing:.04em;text-transform:uppercase}#island:not(.run):not(.big) #label{display:none}
#time{font-size:24px;font-weight:600;font-variant-numeric:tabular-nums;transition:font-size .45s}#island.big #time{font-size:44px}
#hint{position:absolute;bottom:12px;left:0;right:0;text-align:center;font-size:13px;color:rgba(255,255,255,.55);text-shadow:0 1px 3px #000;transition:opacity 1s;z-index:2}
#island .btn{width:40px;height:40px;flex:none;border:0;border-radius:50%;background:#1f2328;color:#fff;font-size:18px;line-height:40px;padding:0;display:flex;align-items:center;justify-content:center;transition:background .2s}
#island .btn:active{background:#3a4049}#island .btn svg{width:18px;height:18px;fill:#fff}#bPlay{margin-left:6px}#island.run #bPlay{background:#ff9f43}#island.run.brk #bPlay{background:#34d399}
#island.done{animation:pulse 1s ease-in-out 4}@keyframes pulse{50%{box-shadow:0 0 0 10px rgba(255,159,67,.35)}}
"""
FOCUS_BODY = r"""<div id="bg"></div>
<div id="island"><svg id="ring" viewBox="0 0 36 36"><circle class="bgc" cx="18" cy="18" r="15"/>
<circle class="fg" cx="18" cy="18" r="15" stroke-dasharray="94.25" stroke-dashoffset="0" transform="rotate(-90 18 18)"/></svg>
<div id="txt"><span id="label">Focus</span><span id="time">25:00</span></div><button class="btn" id="bPlay" aria-label="Start or pause"><svg viewBox="0 0 24 24"><path id="pIcon" d="M8 5v14l11-7z"/></svg></button><button class="btn" id="bReset" aria-label="Reset"><svg viewBox="0 0 24 24"><path d="M12 5V2L7 6l5 4V7a5 5 0 1 1-5 5H5a7 7 0 1 0 7-7z"/></svg></button></div>
<div id="hint">&#9654; start / pause &nbsp;·&nbsp; &#8634; reset &nbsp;·&nbsp; double-tap the time: focus / break</div>"""
FOCUS_JS = r"""
const FOCUS=25*60,BREAK=5*60;
let st={mode:'focus',end:0,left:FOCUS};try{st=Object.assign(st,JSON.parse(localStorage.pb_island||'{}'))}catch(e){}
const save=()=>{try{localStorage.pb_island=JSON.stringify(st)}catch(e){}};
const I=document.getElementById('island'),T=document.getElementById('time'),L=document.getElementById('label'),fg=document.querySelector('#ring .fg');
const total=()=>st.mode==='focus'?FOCUS:BREAK;
const remaining=()=>st.end?Math.max(0,Math.round((st.end-Date.now())/1000)):st.left;
function render(){const r=remaining(),m=Math.floor(r/60),s=r%60;T.textContent=m+':'+String(s).padStart(2,'0');
  L.textContent=st.mode==='focus'?'Focus':'Break';I.classList.toggle('run',!!st.end);I.classList.toggle('brk',st.mode!=='focus');
  fg.style.strokeDashoffset=94.25*(1-r/total());document.getElementById('pIcon').setAttribute('d',st.end?'M7 5h4v14H7zM13 5h4v14h-4z':'M8 5v14l11-7z');
  if(st.end&&r===0){st.mode=st.mode==='focus'?'break':'focus';st.end=0;st.left=total();save();
    I.classList.add('done');setTimeout(()=>I.classList.remove('done'),4000);try{navigator.vibrate&&navigator.vibrate([300,150,300])}catch(e){}}}
function toggle(){if(st.end){st.left=remaining();st.end=0}else{st.end=Date.now()+st.left*1000}save();render()}
function reset(){st.end=0;st.left=total();save();render()}
function swap(){st.mode=st.mode==='focus'?'break':'focus';reset()}
const pulse=()=>{I.classList.add('big');setTimeout(()=>I.classList.remove('big'),1000)};
const btn=(id,fn)=>{const b=document.getElementById(id);['pointerdown','pointerup','click'].forEach(ev=>b.addEventListener(ev,e=>e.stopPropagation()));
  b.addEventListener('click',()=>{fn();pulse()})};
btn('bPlay',toggle);btn('bReset',reset);
// on the island itself: tap = start / pause, double-tap = switch focus / break, hold = reset
let held=0,lastTap=0,tapTimer=0;
I.addEventListener('pointerdown',()=>{held=setTimeout(()=>{held=0;reset();pulse()},700)});
I.addEventListener('pointerup',()=>{if(!held)return;clearTimeout(held);held=0;const now=Date.now();
  if(now-lastTap<300){clearTimeout(tapTimer);lastTap=0;swap();return}lastTap=now;
  tapTimer=setTimeout(()=>{toggle();pulse()},300)});
setInterval(render,1000);render();setTimeout(()=>document.getElementById('hint').style.opacity=0,8000);
// one wallpaper at a time, the next one every 5 minutes with a crossfade; always muted
const ROTATE=5*60*1000;let walls=[],wi=0,cur=null;
function showWall(name){const b=document.getElementById('bg'),e=media('focus',name);e.style.opacity=0;b.append(e);
  const go=()=>{fitLandscape(e,b);e.style.opacity=1;const old=cur;cur=e;if(old){old.style.opacity=0;setTimeout(()=>{old.pause&&old.pause();old.remove()},1300)}};
  if(isVideo(name)){e.onloadeddata=()=>{e.onloadeddata=null;go()};e.play().catch(()=>{})}else e.onload=go}
async function bg(){const names=await list('focus');if(JSON.stringify(names)===JSON.stringify(walls))return;walls=names;
  const b=document.getElementById('bg');if(!walls.length){cur=null;b.innerHTML='<div class=empty>Put live-wallpaper videos (mp4 / webm) or GIFs<br>in Desktop\\PhoneBox\\focus</div>';return}
  b.querySelector('.empty')?.remove();wi=Math.floor(Date.now()/ROTATE)%walls.length;showWall(walls[wi])}
setInterval(()=>{if(walls.length>1){wi=(wi+1)%walls.length;showWall(walls[wi])}},ROTATE);
bg();setInterval(bg,60000);addEventListener('resize',()=>{if(cur)fitLandscape(cur,document.getElementById('bg'))});
"""

VIEWS = {"photos": (PHOTOS_CSS, PHOTOS_BODY, PHOTOS_JS), "genshin": (GENSHIN_CSS, GENSHIN_BODY, GENSHIN_JS),
         "focus": (FOCUS_CSS, FOCUS_BODY, FOCUS_JS)}


def page(name):
    css, body, js = VIEWS[name]
    return ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="color-scheme" content="dark"><style>' + CSS + css + '</style><body>' + body
            + '<script>' + JS_COMMON + js + '</script>')


PHOTO_TYPES = (".jpg", ".jpeg", ".png", ".webp")
CACHE = os.path.join(os.environ.get("TEMP", HERE), "phonebox-photo-cache")


def photo_sets():
    """Sub-folders of photos/ in name order, each with its photos in name order; loose photos form a set too."""
    root = FOLDERS["photos"]
    out = []
    loose = sorted(f for f in os.listdir(root) if f.lower().endswith(PHOTO_TYPES))
    if loose:
        out.append({"name": "", "files": loose})
    for d in sorted(os.listdir(root), key=str.lower):
        p = os.path.join(root, d)
        if os.path.isdir(p):
            fs = sorted((f for f in os.listdir(p) if f.lower().endswith(PHOTO_TYPES)), key=str.lower)
            if fs:
                out.append({"name": d, "files": fs})
    return out


def resized(path, width):
    """A JPEG copy no wider/taller than width, turned the way the camera meant (EXIF), cached by file and size."""
    from PIL import Image, ImageOps
    width = max(200, min(int(width), 2400))
    st = os.stat(path)
    os.makedirs(CACHE, exist_ok=True)
    key = "%s-%x-%d" % (hashlib.md5(path.encode("utf-8")).hexdigest()[:16], int(st.st_mtime), width)
    out = os.path.join(CACHE, key + ".jpg")
    if not os.path.exists(out):
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((width, width), Image.LANCZOS)
            im.save(out + ".tmp", "JPEG", quality=85)
        os.replace(out + ".tmp", out)
    return out


def files(folder):
    d = FOLDERS[folder]
    if not os.path.isdir(d):
        return []
    return sorted(f for f in os.listdir(d) if os.path.splitext(f)[1].lower() in TYPES)


class Handler(BaseHTTPRequestHandler):
    def send_body(self, code, ctype, body):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")  # the inline widgets run in a sandbox of their own
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parts = [urllib.parse.unquote(p) for p in self.path.split("?")[0].strip("/").split("/")]
        if len(parts) == 2 and parts[0] == "page" and parts[1] in VIEWS:
            return self.send_body(200, "text/html; charset=utf-8", page(parts[1]).encode("utf-8"))
        if parts == ["sets"]:
            return self.send_body(200, "application/json", json.dumps(photo_sets()).encode())
        if len(parts) == 3 and parts[0] == "p":
            sets = {x["name"]: x["files"] for x in photo_sets()}
            if parts[1] in sets and parts[2] in sets[parts[1]]:
                q = urllib.parse.parse_qs(self.path.partition("?")[2])
                return self.send_file(resized(os.path.join(FOLDERS["photos"], parts[1], parts[2]), q.get("w", ["1600"])[0]))
            return self.send_error(404)
        if len(parts) == 2 and parts[0] == "list" and parts[1] in FOLDERS:
            return self.send_body(200, "application/json", json.dumps(files(parts[1])).encode())
        if len(parts) == 3 and parts[0] == "f" and parts[1] in FOLDERS and parts[2] in files(parts[1]):
            return self.send_file(os.path.join(FOLDERS[parts[1]], parts[2]))
        self.send_error(404)

    def do_POST(self):
        parts = self.path.split("?")[0].strip("/").split("/")
        if len(parts) == 2 and parts[0] == "wrap" and re.fullmatch(r"[A-Za-z0-9_-]{1,40}", parts[1]):
            try:  # countdown=0: switch at once, no "switching in 3 s" card
                urllib.request.urlopen(urllib.request.Request(
                    "http://127.0.0.1:8765/api/goto/%s?countdown=0" % parts[1], data=b"", method="POST"), timeout=5).read()
                return self.send_body(200, "application/json", b'{"ok":true}')
            except Exception:
                return self.send_body(502, "application/json", b'{"ok":false}')
        self.send_error(404)

    def send_file(self, path):
        size = os.path.getsize(path)
        ctype = TYPES[os.path.splitext(path)[1].lower()]
        start, end = 0, size - 1
        rng = self.headers.get("Range", "")
        if rng.startswith("bytes="):  # videos are read in ranges
            a, _, b = rng[6:].split(",")[0].partition("-")
            if a:
                start, end = int(a), (int(b) if b else size - 1)
            elif b:
                start = max(0, size - int(b))
            end = min(end, size - 1)
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % size)
                return self.end_headers()
            self.send_response(206)
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        else:
            self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "max-age=300")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        with open(path, "rb") as f:
            f.seek(start)
            left = end - start + 1
            try:
                while left > 0:
                    chunk = f.read(min(256 * 1024, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

    def log_message(self, *args):
        pass


def keep_reverse():
    while True:
        try:
            have = subprocess.run([ADB, "reverse", "--list"], capture_output=True, text=True, timeout=10,
                                  creationflags=NOWIN).stdout
            if "tcp:%d" % PORT not in have:
                subprocess.run([ADB, "reverse", "tcp:%d" % PORT, "tcp:%d" % PORT], capture_output=True, timeout=10,
                               creationflags=NOWIN)
        except Exception:
            pass
        time.sleep(20)


if __name__ == "__main__":
    for d in FOLDERS.values():
        os.makedirs(d, exist_ok=True)
    threading.Thread(target=keep_reverse, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
