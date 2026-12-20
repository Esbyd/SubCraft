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

UI = '<!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1"><title>پنل تمپلیت سنایی</title>\n<style>\n*{box-sizing:border-box}body{margin:0;font-family:Tahoma,system-ui,sans-serif;color:#e8f4f1;\nbackground:radial-gradient(900px 500px at 85% -10%,rgba(46,230,168,.22),transparent 60%),\nradial-gradient(800px 600px at 0 110%,rgba(56,189,248,.18),transparent 60%),#04141d;min-height:100vh}\nheader{position:sticky;top:0;z-index:5;backdrop-filter:blur(16px);background:rgba(4,20,29,.72);\nborder-bottom:1px solid rgba(46,230,168,.18);padding:14px 22px;display:flex;align-items:center;gap:14px}\n.logo{font-size:30px;animation:float 3s ease-in-out infinite}@keyframes float{50%{transform:translateY(-4px)}}\nh1{font-size:19px;margin:0}.sub{color:#9fd8c9;font-size:12px}\nmain{display:grid;grid-template-columns:1fr 400px;gap:18px;max-width:1280px;margin:0 auto;padding:20px}\n@media(max-width:900px){main{grid-template-columns:1fr}}\n.card{background:linear-gradient(165deg,rgba(255,255,255,.07),rgba(7,41,58,.85));border:1px solid rgba(46,230,168,.16);\nborder-radius:22px;padding:20px;margin-bottom:18px;box-shadow:0 18px 44px rgba(0,0,0,.35);animation:rise .6s both}\n@keyframes rise{from{opacity:0;transform:translateY(16px)}}\nh3{margin:0 0 14px;display:flex;gap:9px;align-items:center}\nh3::before{content:"";width:8px;height:22px;border-radius:4px;background:linear-gradient(180deg,#2ee6a8,#38bdf8)}\nlabel{display:block;margin:14px 0 5px;color:#9fd8c9;font-size:13px}\ninput,textarea{width:100%;padding:12px;border-radius:12px;border:1px solid #1f4d5a;background:rgba(4,20,29,.8);\ncolor:#fff;font-family:inherit;transition:border-color .2s,box-shadow .2s}\ninput:focus,textarea:focus{outline:0;border-color:#2ee6a8;box-shadow:0 0 0 3px rgba(46,230,168,.22)}\n.row{display:grid;grid-template-columns:1fr 1fr;gap:14px}\ninput[type=color]{height:48px;padding:4px;cursor:pointer}\n.presets{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}\n.preset{width:42px;height:42px;border-radius:12px;border:2px solid transparent;cursor:pointer;transition:transform .18s}\n.preset:hover{transform:scale(1.12)}\n.plan{display:grid;grid-template-columns:2fr 2fr 1fr 1fr auto;gap:7px;margin:8px 0;align-items:center}\n.plan button{background:rgba(244,63,94,.15);color:#fda4af;border:1px solid rgba(244,63,94,.4);\nborder-radius:10px;padding:11px 13px;cursor:pointer}\n.btn{background:linear-gradient(120deg,#2ee6a8,#38bdf8,#2ee6a8);background-size:220% 100%;border:0;color:#03202b;\npadding:14px 30px;border-radius:14px;font-weight:900;font-size:15px;cursor:pointer;animation:shine 3.2s infinite;\nbox-shadow:0 12px 28px rgba(46,230,168,.35);transition:transform .18s}\n.btn:hover{transform:translateY(-2px)}@keyframes shine{50%{background-position:100% 50%}}\n.btn.ghost{background:rgba(56,189,248,.14);color:#bfe9ff;border:1px solid rgba(56,189,248,.5);animation:none;box-shadow:none}\n.photos{display:grid;grid-template-columns:repeat(auto-fill,minmax(158px,1fr));gap:12px}\n.photos figure{margin:0;position:relative;border-radius:14px;overflow:hidden;border:1px solid rgba(255,255,255,.12)}\n.photos img{width:100%;height:96px;object-fit:cover;display:block;transition:transform .35s}\n.photos figure:hover img{transform:scale(1.08)}\n.photos figcaption{position:absolute;inset-inline:0;bottom:0;padding:16px 9px 7px;font-size:12px;\nbackground:linear-gradient(180deg,transparent,rgba(0,0,0,.85));display:flex;justify-content:space-between;align-items:center}\n.photos label{margin:0;background:linear-gradient(120deg,#f59e0b,#f97316);color:#2a1503;font-weight:900;\npadding:4px 10px;border-radius:999px;cursor:pointer;font-size:11px}\n.photos input[type=file]{display:none}\n.preview{position:sticky;top:86px;height:calc(100vh - 110px);border-radius:26px;overflow:hidden;\nborder:1px solid rgba(46,230,168,.25);box-shadow:0 24px 60px rgba(0,0,0,.5)}\n.preview iframe{width:100%;height:100%;border:0;background:#04141d}\n#toast{position:fixed;bottom:24px;left:50%;transform:translateX(-50%) translateY(90px);opacity:0;\nbackground:#06392a;color:#a7f3d0;border:1px solid rgba(46,230,168,.45);padding:13px 24px;border-radius:999px;\nfont-weight:900;transition:.35s cubic-bezier(.2,1.2,.4,1);z-index:9}\n#toast.show{transform:translateX(-50%);opacity:1}\n.savebar{position:sticky;bottom:16px;text-align:center}\n.search{margin-bottom:12px}\n</style></head><body>\n<header><div class="logo">🎨</div><div><h1>پنل تمپلیت سنایی</h1>\n<div class="sub">EPN VPN — ویرایش زنده صفحه اشتراک</div></div></header>\n<main><section>\n<div class="card"><h3>لینک\u200cها و رنگ\u200cها</h3>\n<label>لینک ربات فروش</label><input id="bot_url" dir="ltr">\n<label>لینک کانال</label><input id="channel_url" dir="ltr">\n<div class="row"><div><label>رنگ اصلی</label><input id="accent1" type="color"></div>\n<div><label>رنگ دوم</label><input id="accent2" type="color"></div></div>\n<div class="presets" id="presets"></div>\n<label>CSS سفارشی</label><textarea id="custom_css" rows="4" dir="ltr" placeholder=".card{border-radius:8px}"></textarea></div>\n<div class="card"><h3>پلن\u200cهای تمدید</h3><div id="plans"></div>\n<button class="btn ghost" onclick="addPlan()">+ پلن جدید</button></div>\n<div class="card"><h3>عکس کشورها</h3>\n<input class="search" id="photoSearch" placeholder="🔎 جستجوی کشور… مثلا de یا آلمان" oninput="renderPhotos()">\n<div class="photos" id="photos"></div></div>\n<div class="savebar"><button class="btn" onclick="save()">💾 ذخیره و اعمال روی پنل</button></div>\n</section>\n<aside><div class="preview"><iframe id="pv" title="پیش\u200cنمایش"></iframe></div></aside>\n</main><div id="toast"></div>\n<script>\nconst T=new URLSearchParams(location.search).get(\'token\')||\'\';\nconst NAMES={de:\'آلمان\',nl:\'هلند\',us:\'آمریکا\',uk:\'انگلیس\',fr:\'فرانسه\',fi:\'فنلاند\',tr:\'ترکیه\',ae:\'امارات\',ch:\'سوئیس\',pl:\'لهستان\',it:\'ایتالیا\',bg:\'بلغارستان\',az:\'آذربایجان\',al:\'آلبانی\',ca:\'کانادا\',se:\'سوئد\',es:\'اسپانیا\',no:\'نروژ\',cz:\'چک\',am:\'ارمنستان\',lv:\'لتونی\',ua:\'اوکراین\',jp:\'ژاپن\',ie:\'ایرلند\',dk:\'دانمارک\'};\nconst PRESETS=[[\'#2ee6a8\',\'#38bdf8\'],[\'#f59e0b\',\'#ef4444\'],[\'#a78bfa\',\'#ec4899\'],[\'#22d3ee\',\'#818cf8\'],[\'#a3e635\',\'#14b8a6\'],[\'#fb7185\',\'#fbbf24\']];\nlet cfg,photoList=[];\nasync function load(){cfg=await(await fetch(\'/api/config?token=\'+T)).json();\n for(const k of[\'bot_url\',\'channel_url\',\'accent1\',\'accent2\',\'custom_css\'])document.getElementById(k).value=cfg[k]||\'\';\n document.getElementById(\'presets\').innerHTML=PRESETS.map(p=>\n  `<div class="preset" title="پالت آماده" style="background:linear-gradient(120deg,${p[0]},${p[1]})"\n   onclick="document.getElementById(\'accent1\').value=\'${p[0]}\';document.getElementById(\'accent2\').value=\'${p[1]}\'"></div>`).join(\'\');\n renderPlans();photoList=await(await fetch(\'/api/photos?token=\'+T)).json();renderPhotos();refreshPreview();}\nfunction renderPlans(){document.getElementById(\'plans\').innerHTML=cfg.plans.map((p,i)=>\n `<div class="plan"><input value="${p.name}" onchange="cfg.plans[${i}].name=this.value">\n <input value="${p.desc}" onchange="cfg.plans[${i}].desc=this.value">\n <input value="${p.price}" placeholder="قیمت" onchange="cfg.plans[${i}].price=this.value">\n <input value="${p.btn}" onchange="cfg.plans[${i}].btn=this.value">\n <button onclick="cfg.plans.splice(${i},1);renderPlans()">✕</button></div>`).join(\'\');}\nfunction addPlan(){cfg.plans.push({name:\'پلن جدید\',desc:\'۳۰ روزه\',price:\'\',btn:\'خرید\',pop:false});renderPlans();}\nfunction renderPhotos(){const q=document.getElementById(\'photoSearch\').value.trim();\n document.getElementById(\'photos\').innerHTML=photoList\n .filter(f=>!q||f.includes(q)||(NAMES[f.slice(0,2)]||\'\').includes(q))\n .map(f=>`<figure><img loading="lazy" src="/images/${f}?token=${T}&v=${Date.now()}">\n <figcaption><span>${NAMES[f.slice(0,2)]||\'\'} ${f}</span>\n <label>تعویض<input type="file" accept="image/*" onchange="upload(\'${f}\',this)"></label></figcaption></figure>`).join(\'\');}\nasync function upload(name,input){if(!input.files[0])return;const fd=new FormData();\n fd.append(\'name\',name);fd.append(\'file\',input.files[0]);\n await fetch(\'/api/photo?token=\'+T,{method:\'POST\',body:fd});\n toast(\'عکس \'+name+\' عوض شد؛ ذخیره را بزنید\');renderPhotos();}\nasync function save(){for(const k of[\'bot_url\',\'channel_url\',\'accent1\',\'accent2\',\'custom_css\'])\n cfg[k]=document.getElementById(k).value;\n const r=await(await fetch(\'/api/config?token=\'+T,{method:\'POST\',body:JSON.stringify(cfg)})).json();\n toast(r.ok?\'✅ ذخیره و روی پنل اعمال شد\':\'خطا: \'+r.error);if(r.ok)refreshPreview();}\nfunction refreshPreview(){document.getElementById(\'pv\').src=\'/preview?token=\'+T+\'&v=\'+Date.now();}\nfunction toast(t){const e=document.getElementById(\'toast\');e.textContent=t;e.classList.add(\'show\');\n setTimeout(()=>e.classList.remove(\'show\'),2600);}\nload();\n</script></body></html>\n'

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
        if u.path == '/preview':
            body = open(os.path.join(APP, 'sub.html')).read()
            import time as _t
            repl = {'.remained':'۱۷٫۶ GB','.used':'۱۲٫۴ GB','.total':'۳۰ GB','.download':'۱۱٫۱ GB','.upload':'۱٫۳ GB',
            '.subTitle':'EPN VPN','.announce':'پیش‌نمایش زنده تمپلیت','.subUrl':'https://example.com/sub',
            '.subJsonUrl':'https://example.com/sub?format=json','.subClashUrl':'https://example.com/sub?format=clash',
            '.totalByte':'32212254720','.downloadByte':'11918534246','.uploadByte':'1395864371',
            '.expire':str(int(_t.time())+18*86400),'.lastOnline':str(int(_t.time()*1000)-3600000)}
            for k,v in repl.items(): body = body.replace('{{ '+k+' }}', v)
            body = body.replace('{{ if .emails }}{{ index .emails 0 }}{{ else }}—{{ end }}','user-1234')
            body = body.replace('{{ if .subTitle }}EPN VPN{{ else }}EPN VPN{{ end }}','EPN VPN')
            body = body.replace('{{ if .enabled }}on{{ else }}off{{ end }}','on')
            body = body.replace('{{ if .enabled }}اشتراک فعال{{ else }}اشتراک غیرفعال{{ end }}','اشتراک فعال')
            body = body.replace('{{ if .isOnline }}آنلاین{{ else }}آفلاین{{ end }}','آنلاین')
            body = re.sub(r'\{\{ range \.links \}\}.*?\{\{ end \}\}',
                ''.join(f'<div class="cfg" data-link="vless://x@h:443#{n}"><div style="flex:1"><div class="name">کانفیگ</div><div class="proto"></div></div><button class="fav">☆</button><button class="copy">کپی</button></div>'
                        for n in ['🇩🇪 de-ber','🇳🇱 nl-ams','🇺🇸 us-nyc','🇯🇵 jp-tok','🇹🇷 tr-ist']), body, flags=re.S)
            body = re.sub(r'\{\{ if \.[a-zA-Z]+ \}\}','',body).replace('{{ else }}','').replace('{{ end }}','')
            body = body.replace('{{ len .links }}','۵')
            return self.send_b(body)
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
        if u.path == '/preview':
            body = open(os.path.join(APP, 'sub.html')).read()
            import time as _t
            repl = {'.remained':'۱۷٫۶ GB','.used':'۱۲٫۴ GB','.total':'۳۰ GB','.download':'۱۱٫۱ GB','.upload':'۱٫۳ GB',
            '.subTitle':'EPN VPN','.announce':'پیش‌نمایش زنده تمپلیت','.subUrl':'https://example.com/sub',
            '.subJsonUrl':'https://example.com/sub?format=json','.subClashUrl':'https://example.com/sub?format=clash',
            '.totalByte':'32212254720','.downloadByte':'11918534246','.uploadByte':'1395864371',
            '.expire':str(int(_t.time())+18*86400),'.lastOnline':str(int(_t.time()*1000)-3600000)}
            for k,v in repl.items(): body = body.replace('{{ '+k+' }}', v)
            body = body.replace('{{ if .emails }}{{ index .emails 0 }}{{ else }}—{{ end }}','user-1234')
            body = body.replace('{{ if .subTitle }}EPN VPN{{ else }}EPN VPN{{ end }}','EPN VPN')
            body = body.replace('{{ if .enabled }}on{{ else }}off{{ end }}','on')
            body = body.replace('{{ if .enabled }}اشتراک فعال{{ else }}اشتراک غیرفعال{{ end }}','اشتراک فعال')
            body = body.replace('{{ if .isOnline }}آنلاین{{ else }}آفلاین{{ end }}','آنلاین')
            body = re.sub(r'\{\{ range \.links \}\}.*?\{\{ end \}\}',
                ''.join(f'<div class="cfg" data-link="vless://x@h:443#{n}"><div style="flex:1"><div class="name">کانفیگ</div><div class="proto"></div></div><button class="fav">☆</button><button class="copy">کپی</button></div>'
                        for n in ['🇩🇪 de-ber','🇳🇱 nl-ams','🇺🇸 us-nyc','🇯🇵 jp-tok','🇹🇷 tr-ist']), body, flags=re.S)
            body = re.sub(r'\{\{ if \.[a-zA-Z]+ \}\}','',body).replace('{{ else }}','').replace('{{ end }}','')
            body = body.replace('{{ len .links }}','۵')
            return self.send_b(body)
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
