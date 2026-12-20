#!/usr/bin/env python3
"""Sanaei Template mini panel: edit the whole subscription template from a web UI.
Stdlib only. Env: PANEL_TOKEN, PANEL_PORT (8899), THEME_DIR (/etc/x-ui/sub_templates/epn),
APP_DIR (folder containing src/, images/, config.json)."""
import base64, html, json, os, re, secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

APP = os.environ.get('APP_DIR', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
THEME_DIR = os.environ.get('THEME_DIR', '/etc/x-ui/sub_templates/epn')
TOKEN = os.environ.get('PANEL_TOKEN', '')
PORT = int(os.environ.get('PANEL_PORT', '8899'))
CODES = {'de':'آلمان','nl':'هلند','us':'آمریکا','uk':'انگلیس','fr':'فرانسه','fi':'فنلاند',
'tr':'ترکیه','ae':'امارات','ch':'سوئیس','pl':'لهستان','it':'ایتالیا','bg':'بلغارستان',
'az':'آذربایجان','al':'آلبانی','ca':'کانادا','se':'سوئد','es':'اسپانیا','no':'نروژ',
'cz':'چک','am':'ارمنستان','lv':'لتونی','ua':'اوکراین','jp':'ژاپن','ie':'ایرلند','dk':'دانمارک'}
DEFAULT = {
 'bot_url':'https://t.me/EPN0bot','channel_url':'https://t.me/EPNChanel',
 'accent1':'#2ee6a8','accent2':'#38bdf8','custom_css':'',
 'plans':[
  {'name':'🌍 مولتی لوکیشن ۱۰ گیگ','desc':'۳۰ روزه — ۱۲ لوکیشن محبوب','price':'۸۰٬۰۰۰ تومان','btn':'خرید','pop':False},
  {'name':'🌍 مولتی لوکیشن ۳۰ گیگ','desc':'۳۰ روزه — ۱۲ لوکیشن محبوب','price':'۲۱۰٬۰۰۰ تومان','btn':'خرید','pop':True},
  {'name':'🌍 مولتی لوکیشن ۵۰ گیگ','desc':'۳۰ روزه — ۱۲ لوکیشن محبوب','price':'۳۲۵٬۰۰۰ تومان','btn':'خرید','pop':False},
  {'name':'کشوری ۱۰ گیگ','desc':'۳۰ روزه — ۲۵ کشور محبوب','price':'۷۰٬۰۰۰ تومان','btn':'خرید','pop':False},
  {'name':'🤝 نمایندگی فروش','desc':'حجم را گیگی ۳٬۵۰۰ بخرید و با ربات خودتان بفروشید','price':'','btn':'درخواست','pop':False}]}

def cfg_path(): return os.path.join(APP, 'config.json')
def load_cfg():
    c = dict(DEFAULT)
    if os.path.exists(cfg_path()):
        c.update(json.load(open(cfg_path())))
    return c
def save_cfg(c): json.dump(c, open(cfg_path(), 'w'), ensure_ascii=False, indent=1)

def plans_html(cfg):
    out = []
    for p in cfg['plans']:
        pop = ' pop' if p.get('pop') else ''
        badge = '<span class="badge">پیشنهاد ما</span>' if p.get('pop') else ''
        price = f"<span><b>{html.escape(p['price'])}</b></span>" if p.get('price') else ''
        out.append(f'<div class="plan{pop}"><div><b>{html.escape(p["name"])}</b>{badge}<br>'
                   f'<span>{html.escape(p["desc"])}</span></div>{price}'
                   f'<a href="{html.escape(cfg["bot_url"])}" target="_blank">{html.escape(p["btn"])}</a></div>')
    return '\n'.join(out)

def build(cfg):
    imgs = {}
    for code, fa in CODES.items():
        arr = []
        for f in sorted(os.listdir(os.path.join(APP, 'images'))):
            if f.startswith(code + '-') and f.endswith('.webp'):
                arr.append('data:image/webp;base64,' + base64.b64encode(
                    open(os.path.join(APP, 'images', f), 'rb').read()).decode())
        if arr: imgs[fa] = arr
    imgs['بریتانیا'] = imgs.get('انگلیس', [])
    s = open(os.path.join(APP, 'src', 'sub.src.html')).read()
    s = s.replace('/*__COUNTRY_IMG__*/{}', json.dumps(imgs, ensure_ascii=False))
    s = s.replace('__BOT_URL__', cfg['bot_url']).replace('__CHANNEL_URL__', cfg['channel_url'])
    s = s.replace('__ACCENT1__', cfg['accent1']).replace('__ACCENT2__', cfg['accent2'])
    s = s.replace('__PLANS_HTML__', plans_html(cfg)).replace('__CUSTOM_CSS__', cfg.get('custom_css', ''))
    open(os.path.join(APP, 'sub.html'), 'w').write(s)
    os.makedirs(THEME_DIR, exist_ok=True)
    open(os.path.join(THEME_DIR, 'sub.html'), 'w').write(s)
    return len(s)

UI = """<!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>پنل تمپلیت سنایی</title>
<style>body{font-family:Tahoma,sans-serif;background:#04141d;color:#e8f4f1;margin:0;padding:20px}
.card{background:#07293a;border:1px solid #14532d;border-radius:16px;padding:18px;margin:14px auto;max-width:760px}
h1{text-align:center}label{display:block;margin:12px 0 4px;color:#9fd8c9}
input,textarea{width:100%;padding:10px;border-radius:10px;border:1px solid #1f4d5a;background:#04141d;color:#fff;box-sizing:border-box}
button{background:linear-gradient(120deg,#2ee6a8,#38bdf8);border:0;padding:13px 26px;border-radius:12px;font-weight:900;cursor:pointer}
.plan{display:grid;grid-template-columns:2fr 2fr 1fr 1fr auto;gap:6px;margin:6px 0}
.photos{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.photos figure{margin:0}.photos img{width:100%;height:90px;object-fit:cover;border-radius:10px}
#msg{text-align:center;color:#2ee6a8;font-weight:900}</style></head><body>
<h1>🎨 پنل تمپلیت سنایی</h1><div id="msg"></div>
<div class="card"><h3>لینک‌ها و رنگ‌ها</h3>
<label>لینک ربات فروش</label><input id="bot_url" dir="ltr">
<label>لینک کانال</label><input id="channel_url" dir="ltr">
<label>رنگ اصلی</label><input id="accent1" type="color">
<label>رنگ دوم</label><input id="accent2" type="color">
<label>CSS سفارشی</label><textarea id="custom_css" rows="4" dir="ltr"></textarea></div>
<div class="card"><h3>پلن‌های تمدید</h3><div id="plans"></div>
<button onclick="addPlan()">+ پلن جدید</button></div>
<div class="card"><h3>عکس کشورها (جایگزینی با آپلود WebP/JPG)</h3><div class="photos" id="photos"></div></div>
<div class="card" style="text-align:center"><button onclick="save()">💾 ذخیره و اعمال روی پنل</button></div>
<script>
const T=new URLSearchParams(location.search).get('token')||'';
let cfg;
async function load(){cfg=await(await fetch('/api/config?token='+T)).json();
 for(const k of['bot_url','channel_url','accent1','accent2','custom_css'])document.getElementById(k).value=cfg[k]||'';
 renderPlans();renderPhotos();}
function renderPlans(){document.getElementById('plans').innerHTML=cfg.plans.map((p,i)=>
 `<div class="plan"><input value="${p.name}" onchange="cfg.plans[${i}].name=this.value">
 <input value="${p.desc}" onchange="cfg.plans[${i}].desc=this.value">
 <input value="${p.price}" onchange="cfg.plans[${i}].price=this.value">
 <input value="${p.btn}" onchange="cfg.plans[${i}].btn=this.value">
 <button onclick="cfg.plans.splice(${i},1);renderPlans()">✕</button></div>`).join('');}
function addPlan(){cfg.plans.push({name:'پلن جدید',desc:'۳۰ روزه',price:'',btn:'خرید',pop:false});renderPlans();}
async function renderPhotos(){const list=await(await fetch('/api/photos?token='+T)).json();
 document.getElementById('photos').innerHTML=list.map(f=>
 `<figure><img src="/images/${f}?token=${T}"><figcaption>${f}
 <input type="file" accept="image/*" onchange="upload('${f}',this)"></figcaption></figure>`).join('');}
async function upload(name,input){const fd=new FormData();fd.append('name',name);fd.append('file',input.files[0]);
 await fetch('/api/photo?token='+T,{method:'POST',body:fd});msg('عکس '+name+' عوض شد؛ ذخیره را بزنید');renderPhotos();}
async function save(){for(const k of['bot_url','channel_url','accent1','accent2','custom_css'])cfg[k]=document.getElementById(k).value;
 const r=await(await fetch('/api/config?token='+T,{method:'POST',body:JSON.stringify(cfg)})).json();
 msg(r.ok?'✅ ذخیره و روی پنل اعمال شد ('+Math.round(r.bytes/1024)+' KB)':'خطا: '+r.error);}
function msg(t){document.getElementById('msg').textContent=t;}
load();
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def auth(self, q):
        return TOKEN and secrets.compare_digest(q.get('token', [''])[0], TOKEN)
    def send_b(self, body, ctype='text/html; charset=utf-8', code=200):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code); self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if not self.auth(q): return self.send_b('unauthorized', code=401)
        if u.path == '/': return self.send_b(UI)
        if u.path == '/api/config': return self.send_b(json.dumps(load_cfg(), ensure_ascii=False), 'application/json')
        if u.path == '/api/photos':
            return self.send_b(json.dumps(sorted(os.listdir(os.path.join(APP, 'images')))), 'application/json')
        if u.path.startswith('/images/'):
            f = os.path.basename(u.path)
            p = os.path.join(APP, 'images', f)
            if os.path.exists(p): return self.send_b(open(p, 'rb').read(), 'image/webp')
        return self.send_b('not found', code=404)
    def do_POST(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if not self.auth(q): return self.send_b('unauthorized', code=401)
        n = int(self.headers.get('Content-Length', 0)); body = self.rfile.read(n)
        if u.path == '/api/config':
            try:
                cfg = json.loads(body); save_cfg(cfg)
                return self.send_b(json.dumps({'ok': True, 'bytes': build(cfg)}), 'application/json')
            except Exception as e:
                return self.send_b(json.dumps({'ok': False, 'error': str(e)}), 'application/json')
        if u.path == '/api/photo':
            m = re.search(rb'name="name"\r\n\r\n([^\r\n]+)', body)
            f = re.search(rb'name="file"; filename="[^"]*"\r\nContent-Type: [^\r\n]+\r\n\r\n(.*)\r\n--', body, re.S)
            if not m or not f: return self.send_b('bad upload', code=400)
            name = os.path.basename(m.group(1).decode())
            if not re.fullmatch(r'[a-z]{2}-\d+\.webp', name): return self.send_b('bad name', code=400)
            open(os.path.join(APP, 'images', name), 'wb').write(f.group(1))
            return self.send_b(json.dumps({'ok': True}), 'application/json')
        return self.send_b('not found', code=404)

if __name__ == '__main__':
    if not TOKEN: TOKEN = secrets.token_urlsafe(18); print('PANEL_TOKEN=' + TOKEN)
    print(f'panel on :{PORT}  theme_dir={THEME_DIR}')
    ThreadingHTTPServer(('0.0.0.0', PORT), H).serve_forever()
