#!/usr/bin/env python3
"""Sanaei Template mini panel: edit the whole subscription template from a web UI.
Stdlib only. Env: PANEL_TOKEN, PANEL_PORT (8899), THEME_DIR (/etc/x-ui/sub_templates/epn),
APP_DIR (folder containing src/, images/, config.json)."""
import base64, copy, gzip, html, io, json, os, py_compile, re, secrets, shutil, threading, time, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

APP = os.environ.get('APP_DIR', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
THEME_DIR = os.environ.get('THEME_DIR', '/etc/x-ui/sub_templates/epn')
TOKEN = os.environ.get('PANEL_TOKEN', '')
# Secret base path like Sanaei: exactly 12 alphanumerics, e.g. /aB3xY9kLmN2p/ ; empty = root (legacy)
BASE_PATH = os.environ.get('PANEL_PATH', '').strip('/')
if BASE_PATH and not re.fullmatch(r'[A-Za-z0-9]{12}', BASE_PATH): BASE_PATH = ''
def _route(path):
    if not BASE_PATH: return path
    pre = '/' + BASE_PATH
    if path == pre: return '/'
    if path.startswith(pre + '/'): return path[len(pre):]
    return None
def _prefix(body):
    if not BASE_PATH: return body
    for a in ('/api/', '/assets/', '/images/', '/preview'):
        body = body.replace("'"+a, "'/"+BASE_PATH+a).replace('"'+a, '"/'+BASE_PATH+a).replace('`'+a, '`/'+BASE_PATH+a)
    return body
PORT = int(os.environ.get('PANEL_PORT', '8899'))
CODES = {'de':'آلمان','nl':'هلند','us':'آمریکا','uk':'انگلیس','fr':'فرانسه','fi':'فنلاند',
'tr':'ترکیه','ae':'امارات','ch':'سوئیس','pl':'لهستان','it':'ایتالیا','bg':'بلغارستان',
'az':'آذربایجان','al':'آلبانی','ca':'کانادا','se':'سوئد','es':'اسپانیا','no':'نروژ',
'cz':'چک','am':'ارمنستان','lv':'لتونی','ua':'اوکراین','jp':'ژاپن','ie':'ایرلند','dk':'دانمارک'}
DEFAULT = {
 'brand_name':'EPN VPN','bot_url':'https://t.me/EPN0bot','channel_url':'https://t.me/EPNChanel',
 'accent1':'#2ee6a8','accent2':'#38bdf8','custom_css':'','section_order':['usage','chart','sublink','configs','plans','tutorial'],'font_scale':100,'card_radius':26,'section_gap':18,'bg_opacity':100,'section_styles':{},'hidden_sections':[],'bg_color':'#04141d','card_color':'#0a3648','border_color':'#2ee6a8','border_width':1,'text_color':'#f2f7f5','muted_color':'#9db8b4','hero_style':'text','tab_style':'gradient','logo_text':'EPN','custom_blocks':[],
 'plans':[
  {'name':'🌍 مولتی لوکیشن ۱۰ گیگ','desc':'۳۰ روزه — ۱۲ لوکیشن محبوب','price':'۸۰٬۰۰۰ تومان','btn':'خرید','pop':False},
  {'name':'🌍 مولتی لوکیشن ۳۰ گیگ','desc':'۳۰ روزه — ۱۲ لوکیشن محبوب','price':'۲۱۰٬۰۰۰ تومان','btn':'خرید','pop':True},
  {'name':'🌍 مولتی لوکیشن ۵۰ گیگ','desc':'۳۰ روزه — ۱۲ لوکیشن محبوب','price':'۳۲۵٬۰۰۰ تومان','btn':'خرید','pop':False},
  {'name':'کشوری ۱۰ گیگ','desc':'۳۰ روزه — ۲۵ کشور محبوب','price':'۷۰٬۰۰۰ تومان','btn':'خرید','pop':False},
  {'name':'🤝 نمایندگی فروش','desc':'حجم را گیگی ۳٬۵۰۰ بخرید و با ربات خودتان بفروشید','price':'','btn':'درخواست','pop':False}]}

def cfg_path(): return os.path.join(APP, 'config.json')
def _write_json(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)

def load_cfg():
    c = copy.deepcopy(DEFAULT)
    p = tpl_cfg_path(active_tpl())
    if os.path.exists(p): c.update(json.load(open(p)))
    return c
def save_cfg(c):
    _write_json(tpl_cfg_path(active_tpl()), c)

def tpl_dir(): 
    d = os.path.join(APP, 'templates'); os.makedirs(d, exist_ok=True); return d
def active_tpl():
    f = os.path.join(tpl_dir(), 'active.txt')
    name = open(f).read().strip() if os.path.exists(f) else 'default'
    return name if os.path.isdir(os.path.join(tpl_dir(), name)) else 'default'
def set_active(name): open(os.path.join(tpl_dir(), 'active.txt'), 'w').write(name)
def tpl_cfg_path(name): return os.path.join(tpl_dir(), name, 'config.json')
def list_tpls():
    names = sorted(d for d in os.listdir(tpl_dir()) if os.path.isdir(os.path.join(tpl_dir(), d)))
    return {'templates': names, 'active': active_tpl()}
def ensure_default():
    d = os.path.join(tpl_dir(), 'default'); os.makedirs(d, exist_ok=True)
    if not os.path.exists(tpl_cfg_path('default')):
        old = cfg_path()
        cfg = json.load(open(old)) if os.path.exists(old) else dict(DEFAULT)
        json.dump(cfg, open(tpl_cfg_path('default'), 'w'), ensure_ascii=False, indent=1)
ensure_default()

HENZO_CSS = '\nbody{background:radial-gradient(700px 500px at 90% -10%,rgba(99,102,241,.35),transparent 60%),radial-gradient(600px 500px at 0 110%,rgba(34,211,238,.22),transparent 60%),#070d1f}\n.card{background:linear-gradient(165deg,rgba(30,41,72,.85),rgba(10,17,36,.92));border:1px solid rgba(129,140,248,.22);box-shadow:0 20px 50px rgba(0,0,0,.45)}\n.hero .big{position:relative;overflow:hidden;width:230px;height:230px;margin:14px auto;border-radius:50%;display:grid;place-items:center;font-size:44px;\nbackground:radial-gradient(circle at 32% 28%,rgba(255,255,255,.35),transparent 42%),linear-gradient(150deg,#1e3a8a,#0ea5e9 55%,#22d3ee);\n-webkit-background-clip:initial;background-clip:initial;color:#fff;border:2px solid rgba(125,211,252,.5);\nbox-shadow:inset 0 -30px 60px rgba(8,47,73,.65),0 24px 50px rgba(14,165,233,.35)}\n.hero .big::before{content:"";position:absolute;inset-inline:0;bottom:0;height:var(--level,100%);background:linear-gradient(180deg,var(--liquid,#22d3ee),transparent 160%);opacity:.55;transition:height 1.2s,background 1s}\n.btn{border-radius:18px}\n.cfg{background:rgba(15,23,48,.75);border:1px solid rgba(129,140,248,.2);border-radius:20px}\n.stickybar{background:rgba(10,17,36,.88);border:1px solid rgba(129,140,248,.3);border-radius:24px}\n'

ADAMAK_CSS = '\nbody{background:radial-gradient(700px 500px at 50% -10%,rgba(30,58,138,.55),transparent 60%),#050b1e}\n.card{background:linear-gradient(165deg,#0a1730,#071126);border:1.5px solid rgba(245,197,66,.55);border-radius:22px;box-shadow:0 18px 44px rgba(0,0,0,.5)}\n.hero .big{color:#f5c542;background:none;-webkit-background-clip:initial;background-clip:initial}\n.btn{background:linear-gradient(120deg,#f59e0b,#f5c542);color:#2a1c02}\n.cfg{background:#0a1730;border:1px solid rgba(245,197,66,.35);border-radius:18px}\n.tabs{background:rgba(7,17,38,.9);border:1.5px solid rgba(245,197,66,.55)}\n.tabs button.active{background:linear-gradient(120deg,#f59e0b,#6366f1)}\n.stickybar .btn{border:1.5px solid rgba(245,197,66,.6)}\nh2{color:#f5c542}\n'

# ---------------------------------------------------------------------------
# SubCraft Pro: optional design extensions (components + background).
# Every key is OPTIONAL. When a key is missing from config.json nothing is
# emitted, so existing templates keep exactly the same look as before.
# ---------------------------------------------------------------------------
_HEX_RE = re.compile(r'#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})')
_VAR_RE = re.compile(r'var\(--[\w-]+\)')
_DATA_IMG_RE = re.compile(r'data:image/(?:png|jpe?g|webp|gif|avif);base64,[A-Za-z0-9+/=]+')
_URL_IMG_RE = re.compile(r'https://[\w\-.~:/?#\[\]@!$&*+,;=%]+')
_SAFE_URL_RE = re.compile(r'(?:https?|tg)://[^\s"\'<>]+')
_KEY_RE = re.compile(r'\w+')
_STYLE_CLOSE_RE = re.compile(r'</style', re.I)
MAX_BODY = 12 * 1024 * 1024  # 12 MB POST limit
MAX_PHOTO = 5 * 1024 * 1024  # 5 MB photo upload limit
MAX_HIST = 5  # keep last 5 config snapshots per template
MAX_ZIP_FILES = 500
MAX_ZIP_BYTES = 60 * 1024 * 1024  # 30 MB uncompressed limit

def _hist_dir(name):
    return os.path.join(tpl_dir(), name, 'history')

def _push_history(name, cfg_obj):
    if not name or not isinstance(cfg_obj, dict): return
    hd = _hist_dir(name)
    os.makedirs(hd, exist_ok=True)
    snap_id = time.strftime('%Y%m%d-%H%M%S') + f'-{int((time.time() % 1) * 1000):03d}'
    _write_json(os.path.join(hd, snap_id + '.json'), cfg_obj)
    files = sorted(f for f in os.listdir(hd) if f.endswith('.json'))
    for old in files[:-MAX_HIST]:
        try: os.remove(os.path.join(hd, old))
        except OSError: pass

def _list_history(name):
    hd = _hist_dir(name)
    if not os.path.isdir(hd): return []
    out = []
    for f in sorted((x for x in os.listdir(hd) if x.endswith('.json')), reverse=True)[:MAX_HIST]:
        p = os.path.join(hd, f)
        out.append({'id': f[:-5], 'bytes': os.path.getsize(p)})
    return out

MAX_RESTORE = 40 * 1024 * 1024  # compressed backup upload limit
PHOTO_DIR = 'user.photos'  # the dot keeps it apart from template names
_PHOTO_NAME = re.compile(r'[a-z]{2}-\d+\.webp')

def _is_image(data):
    return (data[:4] == b'RIFF' and data[8:12] == b'WEBP') or data[:8] == b'\x89PNG\r\n\x1a\n' or data[:3] == b'\xff\xd8\xff' or data[:4] == b'GIF8'

def _user_photos():
    d = os.path.join(APP, 'user_images')
    if not os.path.isdir(d): return []
    return [(n, os.path.join(d, n)) for n in sorted(os.listdir(d)) if _PHOTO_NAME.fullmatch(n)]

def _build_backup_zip():
    buf = io.BytesIO()
    base = tpl_dir()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=5) as zf:
        for root, _dirs, files in os.walk(base):
            for fn in files:
                if fn.endswith('.tmp'): continue
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, base).replace('\\', '/')
                zf.write(full, rel)
        for n, full in _user_photos():
            zf.write(full, PHOTO_DIR + '/' + n)
    data = buf.getvalue()
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        infos = zf.infolist()
    # never hand out a backup that this panel would refuse to restore
    if len(data) > MAX_RESTORE or len(infos) > MAX_ZIP_FILES or sum(i.file_size for i in infos) > MAX_ZIP_BYTES:
        raise ValueError('حجم بکاپ از سقف قابل بازیابی بیشتر است؛ عکس‌های حجیم را کوچک‌تر کنید')
    return data

def _safe_zip_rel(name):
    n = name.replace('\\', '/')
    if not n or n.startswith('/') or ':' in n or '..' in n.split('/'): return None
    parts = [p for p in n.split('/') if p]
    if not parts: return None
    if len(parts) == 1 and parts[0] == 'active.txt': return 'active.txt'
    if parts[0] == PHOTO_DIR:
        return '/'.join(parts) if len(parts) == 2 and _PHOTO_NAME.fullmatch(parts[1]) else None
    if not re.fullmatch(r'[\w\-]{1,40}', parts[0]): return None
    return '/'.join(parts)

def _restore_backup_zip(raw_bytes):
    if len(raw_bytes) > MAX_RESTORE: raise ValueError('حجم فایل ZIP بیش از ۴۰ MB است')
    base = tpl_dir()
    tmp = os.path.join(APP, '.restore-tmp')
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp, exist_ok=True)
    restored = 0
    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes), 'r') as zf:
            infos = [i for i in zf.infolist() if not i.is_dir()]
            if len(infos) > MAX_ZIP_FILES: raise ValueError('تعداد فایل‌های داخل ZIP بیش از حد مجاز است')
            total = sum(i.file_size for i in infos)
            if total > MAX_ZIP_BYTES: raise ValueError('حجم بازشده ZIP بیش از ۶۰ MB است')
            for info in infos:
                # reject symlinks
                if (info.external_attr >> 16) & 0o120000 == 0o120000:
                    raise ValueError('فایل symlink در ZIP مجاز نیست')
                rel = _safe_zip_rel(info.filename)
                if not rel: raise ValueError(f'مسیر ناامن در ZIP: {info.filename}')
                dst = os.path.join(tmp, *rel.split('/'))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with zf.open(info, 'r') as src_f, open(dst, 'wb') as out_f:
                    shutil.copyfileobj(src_f, out_f)
                restored += 1
        # validate photos before anything is changed
        photos = os.path.join(tmp, PHOTO_DIR)
        names = os.listdir(photos) if os.path.isdir(photos) else []
        for n in names:
            with open(os.path.join(photos, n), 'rb') as fh:
                data = fh.read(MAX_PHOTO + 1)
            if len(data) > MAX_PHOTO or not _is_image(data): raise ValueError(f'عکس نامعتبر در ZIP: {n}')
        for n in names:
            for sub in ('user_images', 'images'):
                os.makedirs(os.path.join(APP, sub), exist_ok=True)
                shutil.copy2(os.path.join(photos, n), os.path.join(APP, sub, n))
        # merge restored templates safely into tpl_dir()
        for item in os.listdir(tmp):
            if item == PHOTO_DIR: continue
            srcp = os.path.join(tmp, item)
            dstp = os.path.join(base, item)
            if os.path.isdir(srcp):
                shutil.rmtree(dstp, ignore_errors=True)
                shutil.copytree(srcp, dstp)
            else:
                os.replace(srcp, dstp)
        return restored
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

def _safe_url(v, fb=''):
    if not isinstance(v, str): return fb
    v = v.strip()
    return v if _SAFE_URL_RE.fullmatch(v) else fb

def _safe_css(v):
    if not isinstance(v, str): return ''
    return _STYLE_CLOSE_RE.sub('</_style', v)

_CACHE = {'src_mt': 0, 'src': '', 'img_mt': 0, 'img_files': []}
def _read_src():
    p = os.path.join(APP, 'src', 'sub.src.html')
    mt = os.path.getmtime(p)
    if _CACHE['src_mt'] != mt:
        _CACHE['src'] = open(p).read()
        _CACHE['src_mt'] = mt
    return _CACHE['src']

def _list_images():
    d = os.path.join(APP, 'images')
    mt = os.path.getmtime(d)
    if _CACHE['img_mt'] != mt:
        _CACHE['img_files'] = sorted(os.listdir(d))
        _CACHE['img_mt'] = mt
    return _CACHE['img_files']

def _col(v):
    """Safe CSS color (#hex or var(--x)) or None. Blocks CSS injection."""
    if not isinstance(v, str): return None
    v = v.strip()
    return v if (_HEX_RE.fullmatch(v) or _VAR_RE.fullmatch(v)) else None

def _num(v, lo, hi, fb):
    try: return max(lo, min(hi, float(v)))
    except (TypeError, ValueError): return fb

def _alpha(c, a):
    """Color c at opacity a (0..1): hex -> rgba(), var() -> color-mix()."""
    a = max(0.0, min(1.0, a))
    if c.startswith('#'):
        h = c[1:]
        if len(h) in (3, 4): h = ''.join(ch * 2 for ch in h[:3])
        return f'rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{round(a, 3)})'
    return f'color-mix(in srgb,{c} {round(a * 100)}%,transparent)'

def _decl(prop, val, fallback):
    """Declaration with a fallback for browsers without color-mix()."""
    if 'color-mix' in val: return f'{prop}:{fallback};{prop}:{val}'
    return f'{prop}:{val}'

def _fill(c1, c2, angle=120, shine=False):
    if c1 and c2:
        return f'linear-gradient({angle}deg,{c1},{c2}' + (f',{c1})' if shine else ')')
    return c1 or c2

def components_css(cfg):
    """Per-component colors. Keys: components.{primary,ghost,copy,plan,tab,badge,heading,chart}.{c1,c2,text},
    components_follow_accent (bool), btn_radius (px), heading_bar (bool)."""
    comp = cfg.get('components') if isinstance(cfg.get('components'), dict) else {}
    follow = cfg.get('components_follow_accent') is True
    out = []

    def pick(name, use_follow=True):
        d = comp.get(name) if isinstance(comp.get(name), dict) else {}
        c1, c2, tx = _col(d.get('c1')), _col(d.get('c2')), _col(d.get('text'))
        if follow and use_follow and not c1 and not c2:
            c1, c2 = 'var(--signal)', 'var(--sky)'
        return c1, c2, tx

    def solid(c1, c2, tx, sel, geom, alpha, shine=False):
        if not (c1 or c2 or tx): return
        d = []
        if c1 or c2:
            d.append('background:' + _fill(c1, c2, shine=shine))
            if shine and c1 and c2: d.append('background-size:220% 100%')
            d.append(_decl('box-shadow', f'{geom} {_alpha(c1 or c2, alpha)}', f'{geom} rgba(0,0,0,.35)'))
        if tx: d.append('color:' + tx)
        out.append(sel + '{' + ';'.join(d) + '}')

    c1, c2, tx = pick('primary')
    solid(c1, c2, tx, '.btn.primary,.stickybar .btn.primary', '0 10px 26px', .35, shine=True)

    c1, c2, tx = pick('ghost')
    if c1 or c2 or tx:
        d = []
        if c1 or c2:
            a, b = c1 or c2, c2 or c1
            d.append(_decl('background', f'linear-gradient(120deg,{_alpha(a, .22)},{_alpha(b, .14)})',
                           'rgba(255,255,255,.06)'))
            d.append('border-color:' + a)
        if tx: d.append('color:' + tx)
        out.append('.btn.ghost{' + ';'.join(d) + '}')

    c1, c2, tx = pick('copy')
    solid(c1, c2, tx, '.copy', '0 8px 20px', .35)

    c1, c2, tx = pick('plan')
    solid(c1, c2, tx, '.plan .btn,.plan a', '0 8px 20px', .35)
    if c1 or c2:
        a, b = c1 or c2, c2 or c1
        out.append('.plan.pop{border-color:' + a + ';' + _decl(
            'background', f'linear-gradient(135deg,{_alpha(a, .12)},{_alpha(b, .08)})', 'rgba(255,255,255,.05)') + '}')

    c1, c2, tx = pick('tab')
    solid(c1, c2, tx, 'body .tabs button.active', '0 10px 24px', .4)
    if c1 or c2:
        out.append('body .tabs{' + _decl('border-color', _alpha(c1 or c2, .35), 'rgba(255,255,255,.2)') + '}')

    c1, _c2, tx = pick('badge')
    if c1 or tx:
        btx = tx or ('#03202b' if follow else None)
        out.append('.plan .badge,.badge,body .tabs .badge{' + ';'.join(
            ([f'background:{c1}'] if c1 else []) + ([f'color:{btx}'] if btx else [])) + '}')

    c1, c2, _tx = pick('heading', use_follow=False)
    if c1 or c2:
        out.append(f'h2::before{{background:linear-gradient(180deg,{c1 or c2},{c2 or c1})}}')
    if cfg.get('heading_bar') is False:
        out.append('h2::before{display:none}')

    c1, c2, _tx = pick('chart', use_follow=False)
    if follow and not (c1 or c2): c1, c2 = 'var(--sky)', 'var(--signal)'
    if c1 or c2:
        out.append(':root{' + (f'--chart-line:{c1};' if c1 else '') + (f'--chart-dot:{c2}' if c2 else '') + '}')

    if cfg.get('btn_radius') is not None:
        r = int(_num(cfg.get('btn_radius'), 0, 40, 16))
        out.append(f'.btn,.copy,.plan a,.plan .btn{{border-radius:{r}px}}')
    return out

_RADIAL_POS = {'top': '50% -10%', 'top-right': '90% -10%', 'top-left': '10% -10%',
               'center': '50% 40%', 'bottom': '50% 110%'}
_AURORA_DEF = [('#2ee6a8', .22), ('#38bdf8', .18), ('#f4e9d8', .07)]

def _safe_img(v):
    if not isinstance(v, str): return None
    v = v.strip()
    return v if (_DATA_IMG_RE.fullmatch(v) or _URL_IMG_RE.fullmatch(v)) else None

def background_css(cfg):
    """Background designer. Key: background = {type: solid|linear|radial|image, c1, c2, angle, pos,
    image, blur, overlay, overlay_opacity, aurora, aurora_follow_accent, aurora_1..3,
    aurora_strength, aurora_anim}."""
    bg = cfg.get('background')
    if not isinstance(bg, dict) or not bg: return []
    out = []
    t = bg.get('type') or 'solid'
    c1 = _col(bg.get('c1')) or _col(cfg.get('bg_color')) or '#04141d'
    c2 = _col(bg.get('c2')) or ('#1e3a8a' if t in ('linear', 'radial') else c1)
    layer = None
    if t == 'linear':
        layer = f"linear-gradient({int(_num(bg.get('angle'), 0, 360, 160))}deg,{c1},{c2})"
    elif t == 'radial':
        pos = _RADIAL_POS.get(bg.get('pos') or 'top', _RADIAL_POS['top'])
        layer = f'radial-gradient(900px 620px at {pos},{c2},transparent 65%),{c1}'
    elif t == 'image':
        img = _safe_img(bg.get('image'))
        if img: layer = f'url("{img}") center/cover no-repeat,{c1}'
    if t != 'solid':
        out.append(f'html{{background:{c1}}}body{{background:transparent}}')
    if layer:
        blur = int(_num(bg.get('blur'), 0, 30, 0))
        out.append(f'html::before{{content:"";position:fixed;inset:{-blur * 2}px;z-index:-1;pointer-events:none;'
                   f'background:{layer}' + (f';filter:blur({blur}px)' if blur else '') + '}')
    ov, op = _col(bg.get('overlay')), _num(bg.get('overlay_opacity'), 0, 95, 0)
    if ov and op:
        out.append(f'html::after{{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;'
                   f'background:{ov};opacity:{round(op / 100, 2)}}}')
    if bg.get('aurora') is False:
        out.append('body::before{display:none}')
    else:
        strength = _num(bg.get('aurora_strength'), 0, 250, 100)
        if bg.get('aurora_follow_accent') is True:
            picks = [_col(cfg.get('accent1')), _col(cfg.get('accent2')), None]
        else:
            picks = [_col(bg.get(f'aurora_{i}')) for i in (1, 2, 3)]
        if any(picks) or strength != 100:
            rg = [_alpha(p or dc, a * strength / 100) for p, (dc, a) in zip(picks, _AURORA_DEF)]
            out.append(f'body::before{{background:radial-gradient(600px 400px at 75% 15%,{rg[0]},transparent 60%),'
                       f'radial-gradient(700px 500px at 15% 30%,{rg[1]},transparent 60%),'
                       f'radial-gradient(500px 500px at 60% 90%,{rg[2]},transparent 60%)}}')
        if bg.get('aurora_anim') is False:
            out.append('body::before{animation:none}')
    return out

def plans_html(cfg):
    out = []
    for p in cfg['plans']:
        pop = ' pop' if p.get('pop') else ''
        badge = '<span class="badge">پیشنهاد ما</span>' if p.get('pop') else ''
        price = f"<span><b>{html.escape(p['price'])}</b></span>" if p.get('price') else ''
        out.append(f'<div class="plan{pop}"><div><b>{html.escape(p["name"])}</b>{badge}<br>'
                   f'<span>{html.escape(p["desc"])}</span></div>{price}'
                   f'<a href="{html.escape(_safe_url(cfg.get("bot_url"), "#"), quote=True)}" target="_blank">{html.escape(str(p.get("btn","")))}</a></div>')
    return '\n'.join(out)

def render(cfg, write=True, img_fmt=None):
    """write=False: do not touch sub.html (previews). img_fmt: e.g. '/images/{}?token=..' to
    reference country photos by URL instead of embedding base64 (fast live preview)."""
    imgs = {}
    if cfg.get('lite_mode') is True:
        allow = set(cfg.get('lite_countries') or []) if isinstance(cfg.get('lite_countries'), list) else set()
        if allow:
            img_files = _list_images()
            img_dir = os.path.join(APP, 'images')
            for code, fa in CODES.items():
                if fa not in allow: continue
                arr = [img_fmt.format(f) if img_fmt else 'data:image/webp;base64,' + base64.b64encode(
                    open(os.path.join(img_dir, f), 'rb').read()).decode()
                    for f in img_files if f.startswith(code + '-') and f.endswith('.webp')]
                if arr: imgs[fa] = arr
    else:
        img_files = _list_images()
        img_dir = os.path.join(APP, 'images')
        for code, fa in CODES.items():
            arr = []
            for f in img_files:
                if f.startswith(code + '-') and f.endswith('.webp'):
                    arr.append(img_fmt.format(f) if img_fmt else 'data:image/webp;base64,' + base64.b64encode(
                        open(os.path.join(img_dir, f), 'rb').read()).decode())
            if arr: imgs[fa] = arr
        imgs['بریتانیا'] = imgs.get('انگلیس', [])
    s = _read_src()
    blocks = re.findall(r'<!--SECTION:(\w+)-->(.*?)<!--/SECTION-->', s, re.S)
    if blocks:
        bd = dict(blocks)
        order = [k for k in cfg.get('section_order', []) if k in bd] + [k for k, _ in blocks if k not in cfg.get('section_order', [])]
        joined = '\n'.join(bd[k] for k in order)
        s = re.sub(r'<!--SECTION:\w+-->.*?<!--/SECTION-->(?:\s*<!--SECTION:\w+-->.*?<!--/SECTION-->)*',
                   lambda m: joined, s, flags=re.S, count=1)
    s = s.replace('/*__COUNTRY_IMG__*/{}', json.dumps(imgs, ensure_ascii=False))
    s = s.replace('__BRAND_NAME__', html.escape(str(cfg.get('brand_name','EPN VPN'))))
    s = s.replace('>EPN</div>', '>' + html.escape(str(cfg.get('logo_text','EPN'))) + '</div>')
    s = s.replace('__BOT_URL__', html.escape(_safe_url(cfg.get('bot_url'), '#'), quote=True)).replace('__CHANNEL_URL__', html.escape(_safe_url(cfg.get('channel_url'), '#'), quote=True))
    s = s.replace('__ACCENT1__', _col(cfg.get('accent1')) or '#2ee6a8').replace('__ACCENT2__', _col(cfg.get('accent2')) or '#38bdf8')
    gen = [f"body{{font-size:{int(_num(cfg.get('font_scale',100), 60, 180, 100))}%}}",
           f".card{{border-radius:{int(_num(cfg.get('card_radius',26), 0, 60, 26))}px}}",
           f".wrap>*{{margin-bottom:{int(_num(cfg.get('section_gap',18), 0, 60, 18))}px}}"]

    gen.append(f"body{{background:{_col(cfg.get('bg_color')) or '#04141d'}}}")
    gen.append(f".card{{background:{_col(cfg.get('card_color')) or '#0a3648'};border:{int(_num(cfg.get('border_width',1), 0, 8, 1))}px solid {_col(cfg.get('border_color')) or '#2ee6a8'}}}")
    gen.append(f":root{{--text:{_col(cfg.get('text_color')) or '#f2f7f5'};--muted:{_col(cfg.get('muted_color')) or '#9db8b4'}}}")
    if cfg.get('hero_style') == 'orb':
        gen.append(".hero .big{width:230px;height:230px;margin:14px auto;border-radius:50%;display:grid;place-items:center;font-size:42px;color:#fff;background:radial-gradient(circle at 32% 28%,rgba(255,255,255,.35),transparent 42%),linear-gradient(150deg,var(--signal),var(--sky));-webkit-background-clip:initial;background-clip:initial;box-shadow:0 24px 50px rgba(0,0,0,.4)}")
    elif cfg.get('hero_style') == 'ring':
        gen.append(".hero .big{width:220px;height:220px;margin:14px auto;border-radius:50%;display:grid;place-items:center;font-size:42px;border:14px solid var(--signal);background:transparent}")
    if cfg.get('tab_style') == 'plain':
        gen.append("body .tabs button.active{background:var(--signal);color:#03202b}")
    elif cfg.get('tab_style') == 'gold':
        gen.append("body .tabs{border:1.5px solid #f5c542}body .tabs button.active{background:linear-gradient(120deg,#f59e0b,#6366f1)}")

    # roadmap 4: card style
    cs = cfg.get('card_style')
    if cs == 'glass':
        gen.append(".card{background:linear-gradient(165deg,rgba(255,255,255,.08),rgba(255,255,255,.02));backdrop-filter:blur(14px)}")
    elif cs == 'gradient':
        gen.append(f".card{{background:linear-gradient(165deg,{_col(cfg.get('card_color')) or '#0a3648'},var(--ink))}}")
    elif cs == 'outline':
        gen.append(".card{background:transparent}")
    if cfg.get('card_shadow') is not None:
        sh = int(_num(cfg.get('card_shadow'), 0, 40, 18))
        gen.append(f".card{{box-shadow:0 {sh}px {round(sh * 2.4, 1)}px rgba(0,0,0,.45)}}")
    if cfg.get('card_blur') is not None:
        bl = int(_num(cfg.get('card_blur'), 0, 28, 14))
        gen.append(f".card{{backdrop-filter:blur({bl}px);-webkit-backdrop-filter:blur({bl}px)}}")
    if cfg.get('page_max_width') is not None:
        mw = int(_num(cfg.get('page_max_width'), 520, 1100, 660))
        gen.append(f".wrap{{max-width:{mw}px}}.stickybar{{max-width:{max(492, mw - 28)}px}}")
    if cfg.get('hero_align') == 'right':
        gen.append(".hero{text-align:right}.hero .big{font-size:48px}")
    # roadmap 7/8: header + logo + feature toggles
    logo_shape = cfg.get('logo_shape')
    logo_size = cfg.get('logo_size')
    logo_d = []
    if logo_shape == 'circle': logo_d.append('border-radius:50%')
    elif logo_shape == 'rounded': logo_d.append('border-radius:14px')
    elif logo_shape == 'square': logo_d.append('border-radius:4px')
    if logo_size is not None:
        ls = int(_num(logo_size, 36, 96, 56))
        logo_d += [f'width:{ls}px', f'height:{ls}px']
    logo_img = _safe_img(cfg.get('logo_image'))
    if logo_img:
        logo_d += ['padding:0', 'overflow:hidden', 'background:transparent']
        s = s.replace('>EPN</div>', f'><img src="{html.escape(logo_img, quote=True)}" alt="{html.escape(cfg.get("brand_name","EPN"), quote=True)}" style="width:100%;height:100%;object-fit:cover;display:block"></div>', 1)
    if logo_d:
        logo_d.append('flex:none')
        gen.append('.logo{' + ';'.join(logo_d) + '}')
    if cfg.get('show_lang_btn') is False: gen.append("#langBtn{display:none}")
    if cfg.get('show_theme_btn') is False: gen.append("#themeBtn{display:none}")
    feats = cfg.get('features') or {}
    if feats.get('stickybar') is False: gen.append(".stickybar{display:none}")
    if feats.get('tabs') is False: gen.append(".tabs{display:none}")
    if feats.get('country_bg') is False: gen.append("#countryCard{display:none!important}")
    if feats.get('route') is False: gen.append(".route{display:none}")
    if feats.get('qr') is False: gen.append(".qrbox{display:none}")
    if cfg.get('motion') == 'off': gen.append("*{animation:none!important;transition:none!important}")
    elif cfg.get('motion') == 'soft': gen.append("*{animation-duration:.01s!important}")
    # roadmap 9: typography
    if cfg.get('font_family') == 'system':
        gen.append("body{font-family:system-ui,Tahoma,sans-serif}")
    hw = str(cfg.get('heading_weight') or '')
    if hw in ('600', '700', '800', '900'):
        gen.append(f"h1,h2{{font-weight:{hw}}}")
    # roadmap 10: light palette (only emitted when user configures light colors)
    light = cfg.get('light') if isinstance(cfg.get('light'), dict) else {}
    if light:
        lbg = _col(light.get('bg')) or '#e8f2f0'
        ltx = _col(light.get('text')) or '#07293a'
        lmu = _col(light.get('muted')) or '#4c6a66'
        lcd = _col(light.get('card')) or 'rgba(255,255,255,.72)'
        gen.append(f"body.light{{background:{lbg};color:{ltx};--text:{ltx};--muted:{lmu}}}")
        gen.append(f"body.light .card{{background:{lcd}}}")
        gen.append(f"body.light .url,body.light .search{{background:rgba(255,255,255,.85);color:{ltx}}}")
    for k, st in (cfg.get('section_styles') or {}).items():
        if not _KEY_RE.fullmatch(str(k)) or not isinstance(st, dict): continue
        gen.append(f"[data-sec='{k}']{{width:{int(_num(st.get('width',100), 30, 100, 100))}%;margin-inline:auto;"
                   f"padding:{int(_num(st.get('padding',20), 0, 80, 20))}px;font-size:{int(_num(st.get('font',100), 50, 200, 100))}%}}")
    for k in cfg.get('hidden_sections') or []:
        if not _KEY_RE.fullmatch(str(k)): continue
        gen.append(f"[data-sec='{k}']{{display:none}}")
    gen += components_css(cfg) + background_css(cfg)  # optional; empty for old configs

    # optional runtime options injected into sub.src.html (empty {} preserves default)
    sc_opts = {}
    if cfg.get('default_mode') in ('dark', 'light'):
        sc_opts['default_mode'] = cfg['default_mode']
    if cfg.get('warn_volume_pct') is not None:
        sc_opts['warn_volume_pct'] = int(_num(cfg.get('warn_volume_pct'), 0, 99, 20))
    if cfg.get('warn_days') is not None:
        sc_opts['warn_days'] = int(_num(cfg.get('warn_days'), 0, 365, 3))
    if isinstance(cfg.get('apps'), list):
        safe_apps = []
        for a in cfg['apps']:
            if isinstance(a, (list, tuple)) and len(a) >= 2:
                aname, ascheme = str(a[0]).strip(), str(a[1]).strip()
                if aname and re.match(r'^[a-zA-Z][a-zA-Z0-9+.\-]*://', ascheme):
                    safe_apps.append([aname, ascheme])
        if safe_apps:
            sc_opts['apps'] = safe_apps
    if isinstance(cfg.get('country_texts'), dict) and cfg['country_texts']:
        safe_ct = {}
        for ck, cv in cfg['country_texts'].items():
            if isinstance(cv, dict) and str(ck).strip():
                ent = {}
                if cv.get('sub'): ent['sub'] = str(cv['sub']).strip()
                if cv.get('fact'): ent['fact'] = str(cv['fact']).strip()
                if ent: safe_ct[str(ck).strip()] = ent
        if safe_ct: sc_opts['country_texts'] = safe_ct
    if sc_opts:
        s = s.replace('/*__SC_OPTS__*/{}', json.dumps(sc_opts, ensure_ascii=False))

    # optional custom tutorials list: [{title, steps: [...]}]
    if isinstance(cfg.get('tutorials'), list) and cfg['tutorials']:
        tut_items = []
        for t in cfg['tutorials']:
            if not isinstance(t, dict): continue
            tt = str(t.get('title', '')).strip()
            steps = [str(x).strip() for x in (t.get('steps') or []) if str(x).strip()]
            if tt and steps:
                lis = ''.join(f'<li>{html.escape(st)}</li>' for st in steps)
                tut_items.append(f'<details><summary>{html.escape(tt)}</summary><ol>{lis}</ol></details>')
        if tut_items:
            s = re.sub(r'(<div class="card" data-sec="tutorial">\s*<h2[^>]*>.*?</h2>\s*)(?:<details>.*?</details>\s*)+',
                       lambda m: m.group(1) + '\n    '.join(tut_items) + '\n  ', s, flags=re.S, count=1)

    # optional social / support links
    soc = cfg.get('social') if isinstance(cfg.get('social'), dict) else {}
    if soc:
        soc_btns = []
        for sk, slabel in [('support', '🛟 پشتیبانی'), ('telegram', '✈️ تلگرام'), ('instagram', '📸 اینستاگرام'), ('website', '🌐 وب‌سایت')]:
            su = _safe_url(soc.get(sk))
            if su:
                soc_btns.append(f'<a class="btn ghost" href="{html.escape(su, quote=True)}" target="_blank">{slabel}</a>')
        if soc_btns:
            s = s.replace('<footer', '<div class="btns" style="margin-top:10px">' + ''.join(soc_btns) + '</div>\n  <footer', 1)

    for key, val in (cfg.get('texts') or {}).items():
        s = re.sub(r'(data-t="' + re.escape(key) + r'"[^>]*>)[^<]*', lambda m: m.group(1) + __import__('html').escape(str(val)), s)
    if cfg.get('subtitle'):
        s = re.sub(r'(data-i18n="subtitle"[^>]*>)[^<]*', lambda m: m.group(1) + __import__('html').escape(cfg['subtitle']), s)
    blocks_html = ''.join(
        '<div class="card"><h2>%s</h2><p>%s</p>%s</div>' % (
            html.escape(str(b.get('title',''))),
            html.escape(str(b.get('text',''))),
            ('<a class="btn" href="%s" target="_blank">%s</a>' % (html.escape(_safe_url(b.get('url')), quote=True), html.escape(str(b.get('btn','مشاهده'))))) if _safe_url(b.get('url')) else '')
        for b in (cfg.get('custom_blocks') or []) if isinstance(b, dict))
    if blocks_html:
        s = s.replace('<div class="stickybar">', blocks_html + '<div class="stickybar">', 1)
    s = s.replace('__CUSTOM_CSS__', '\n'.join(gen) + '\n' + _safe_css(cfg.get('custom_css', '')))
    s = s.replace('__PLANS_HTML__', plans_html(cfg))
    import extras
    s = extras.apply(s, cfg, _safe_img, _col, CODES)
    if write: open(os.path.join(APP, 'sub.html'), 'w').write(s)
    return s

def build(cfg):
    if cfg.get('raw'):
        raw = os.path.join(tpl_dir(), active_tpl(), 'raw.html')
        if os.path.exists(raw):
            body = open(raw).read()
            os.makedirs(THEME_DIR, exist_ok=True)
            open(os.path.join(THEME_DIR, 'sub.html'), 'w').write(body)
            return len(body.encode())
    s = render(cfg)
    os.makedirs(THEME_DIR, exist_ok=True)
    open(os.path.join(THEME_DIR, 'sub.html'), 'w').write(s)
    open(os.path.join(APP, 'sub.html'), 'w').write(s)
    td = os.path.join(tpl_dir(), active_tpl()); os.makedirs(td, exist_ok=True)
    open(os.path.join(td, 'sub.html'), 'w').write(s)
    return len(s.encode())

EDITOR = '<style>\n[data-sec]{position:relative;transition:outline .2s,transform .2s}\n[data-sec]:hover{outline:2px dashed rgba(46,230,168,.75);outline-offset:3px}\n[data-sec].dragging{opacity:.45;transform:scale(.985)}\n.sec-resize{position:absolute;bottom:6px;inset-inline-end:6px;z-index:6;width:26px;height:26px;cursor:nwse-resize;background:linear-gradient(120deg,#f59e0b,#f97316);border-radius:8px;display:grid;place-items:center;color:#2a1503;font-weight:900;user-select:none}[data-sec].selected{outline:3px solid #f59e0b!important;outline-offset:3px}.sec-handle{position:absolute;top:10px;inset-inline-start:10px;z-index:6;cursor:grab;\nbackground:linear-gradient(120deg,#2ee6a8,#38bdf8);color:#03202b;font-weight:900;font-size:12px;\npadding:6px 12px;border-radius:999px;box-shadow:0 8px 20px rgba(0,0,0,.4);user-select:none}\n[contenteditable]{outline:1px dashed rgba(245,158,11,.0);border-radius:6px;transition:outline .2s}\n[contenteditable]:hover{outline-color:rgba(245,158,11,.8)}\n[contenteditable]:focus{outline:2px solid #f59e0b;background:rgba(245,158,11,.08)}\n</style>\n<script>\n(function(){\n var NAMES={usage:\'📊 حجم\',chart:\'📈 نمودار\',sublink:\'🔗 لینک اشتراک\',configs:\'🌍 کانفیگ\u200cها\',plans:\'🛒 پلن\u200cها\',tutorial:\'📚 آموزش\'};\n var secs=[].slice.call(document.querySelectorAll(\'[data-sec]\'));\n secs.forEach(function(sec){\n   var h=document.createElement(\'div\');h.className=\'sec-handle\';h.textContent=\'⠿ \'+(NAMES[sec.dataset.sec]||sec.dataset.sec);\n   h.draggable=true;sec.appendChild(h);\n   var rz=document.createElement(\'div\');rz.className=\'sec-resize\';rz.textContent=\'⤡\';sec.appendChild(rz);\n   sec.addEventListener(\'click\',function(){document.querySelectorAll(\'[data-sec]\').forEach(function(x){x.classList.remove(\'selected\')});\n     sec.classList.add(\'selected\');parent.postMessage({type:\'section-select\',key:sec.dataset.sec},\'*\');});\n   rz.addEventListener(\'pointerdown\',function(e){e.preventDefault();e.stopPropagation();\n     var startX=e.clientX,startW=sec.getBoundingClientRect().width,parentW=sec.parentNode.getBoundingClientRect().width;\n     function mv(ev){var w=Math.min(100,Math.max(45,(startW+(startX-ev.clientX))/parentW*100));\n       sec.style.width=w+\'%\';sec.style.marginInline=\'auto\';rz.dataset.w=Math.round(w);}\n     function up(){document.removeEventListener(\'pointermove\',mv);document.removeEventListener(\'pointerup\',up);\n       parent.postMessage({type:\'section-resize\',key:sec.dataset.sec,width:+rz.dataset.w||100},\'*\');}\n     document.addEventListener(\'pointermove\',mv);document.addEventListener(\'pointerup\',up);});\n   h.addEventListener(\'dragstart\',function(e){sec.classList.add(\'dragging\');\n     e.dataTransfer.setData(\'text/plain\',sec.dataset.sec);});\n   h.addEventListener(\'dragend\',function(){sec.classList.remove(\'dragging\');});\n   sec.addEventListener(\'dragover\',function(e){e.preventDefault();});\n   sec.addEventListener(\'drop\',function(e){e.preventDefault();\n     var from=e.dataTransfer.getData(\'text/plain\'),to=sec.dataset.sec;\n     if(!from||from===to)return;\n     var el=document.querySelector(\'[data-sec="\'+from+\'"]\');\n     sec.parentNode.insertBefore(el,sec);\n     var order=[].slice.call(document.querySelectorAll(\'[data-sec]\')).map(function(x){return x.dataset.sec});\n     parent.postMessage({type:\'section-order\',order:order},\'*\');});\n });\n // inline edit plans\n document.querySelectorAll(\'.plan\').forEach(function(plan,i){\n   var name=plan.querySelector(\'b\'),desc=plan.querySelector(\'div span\'),price=plan.querySelector(\':scope > span b\'),btn=plan.querySelector(\'a\');\n   [[name,\'name\'],[desc,\'desc\'],[price,\'price\'],[btn,\'btn\']].forEach(function(pair){\n     var el=pair[0];if(!el)return;el.contentEditable=true;el.spellcheck=false;\n     el.addEventListener(\'click\',function(e){e.preventDefault();});\n     el.addEventListener(\'blur\',function(){\n       parent.postMessage({type:\'plan-edit\',index:i,field:pair[1],value:el.textContent.trim()},\'*\');});\n   });\n });\n})();\n</script>\n'
def _load_panel_file(name):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), encoding='utf-8') as f:
        return f.read()

UI = _load_panel_file('ui.html')
VAZIR_CSS = _load_panel_file('vazirmatn.css')

# ---- previews ---------------------------------------------------------------
DRAFT = {}  # unsaved config pushed by the live editor (memory only, never written to disk)
PRESET_CFGS = {
    'ocean-glass': {
        'accent1': '#22d3ee', 'accent2': '#38bdf8', 'bg_color': '#04131c', 'card_color': '#082f49',
        'border_color': '#22d3ee', 'border_width': 1, 'text_color': '#ecfeff', 'muted_color': '#a5f3fc',
        'card_radius': 26, 'section_gap': 16, 'components_follow_accent': True, 'card_style': 'glass',
        'card_blur': 18, 'hero_style': 'orb', 'btn_radius': 20,
        'background': {'type': 'radial', 'c1': '#04131c', 'c2': '#0e7490', 'pos': 'top', 'aurora_follow_accent': True, 'aurora_strength': 110},
    },
    'obsidian-green': {
        'accent1': '#22c55e', 'accent2': '#84cc16', 'bg_color': '#050705', 'card_color': '#0c110d',
        'border_color': '#22c55e', 'border_width': 1, 'text_color': '#f0fdf4', 'muted_color': '#86efac',
        'card_radius': 18, 'section_gap': 14, 'components_follow_accent': True, 'card_style': 'solid',
        'hero_style': 'ring', 'page_max_width': 720, 'btn_radius': 10,
        'background': {'type': 'radial', 'c1': '#050705', 'c2': '#14532d', 'pos': 'top', 'aurora': False},
    },
    'sunset-coral': {
        'accent1': '#fb7185', 'accent2': '#f59e0b', 'bg_color': '#160b1c', 'card_color': '#231229',
        'border_color': '#fb7185', 'border_width': 1, 'text_color': '#fff1f2', 'muted_color': '#fecdd3',
        'card_radius': 24, 'section_gap': 16, 'components_follow_accent': True, 'card_style': 'gradient',
        'card_shadow': 26, 'tab_style': 'gold', 'btn_radius': 18,
        'background': {'type': 'linear', 'c1': '#160b1c', 'c2': '#3b0764', 'angle': 145, 'aurora_follow_accent': True, 'aurora_strength': 95},
    },
}
PREVIEW_PRESETS = {
    'henzo-style': {'accent1': '#6366f1', 'accent2': '#22d3ee', 'card_radius': 28,
                    'font_scale': 105, 'section_gap': 16, 'custom_css': HENZO_CSS},
    'adamak-style': {'accent1': '#f5c542', 'accent2': '#f59e0b', 'card_radius': 22,
                     'section_gap': 14, 'custom_css': ADAMAK_CSS},
    **PRESET_CFGS,
}

def preview_source(tpl, img_fmt=None):
    """Return (html, is_raw) for /preview. Never overwrites sub.html."""
    if not tpl:
        return open(os.path.join(APP, 'sub.html')).read(), False
    if tpl in ('sanaei-v6', 'sub-theme-v570'):
        rawp = os.path.join(APP, 'presets', 'sanaei-v6.html' if tpl == 'sanaei-v6' else 'sub-theme-v5.70.html')
        if os.path.exists(rawp): return open(rawp).read(), True
    cfgp = tpl_cfg_path(tpl)
    if os.path.exists(cfgp):
        cfg = dict(DEFAULT); cfg.update(json.load(open(cfgp)))
    elif tpl in PREVIEW_PRESETS:
        cfg = dict(DEFAULT); cfg.update(PREVIEW_PRESETS[tpl])
        cur = load_cfg()
        for k in ['brand_name', 'bot_url', 'channel_url', 'plans']:
            if k in cur: cfg[k] = cur[k]
    else:
        cfg = load_cfg()
    if cfg.get('raw'):
        rawp = os.path.join(tpl_dir(), tpl, 'raw.html')
        if os.path.exists(rawp): return open(rawp).read(), True
    return render(cfg, write=False, img_fmt=img_fmt), False

def draft_source(img_fmt=None):
    """Render the unsaved draft config (live preview). Falls back to the active template."""
    d = DRAFT.get('cfg')
    if not isinstance(d, dict): return preview_source(active_tpl(), img_fmt)
    cfg = dict(DEFAULT); cfg.update(d)
    if cfg.get('raw'): return preview_source(active_tpl(), img_fmt)
    return render(cfg, write=False, img_fmt=img_fmt), False

def fill_sample(body, state=''):
    """Replace 3X-UI Go-template tags with fake data for previews."""
    import time as _t
    repl = {'.remained':'۱۷٫۶ GB','.used':'۱۲٫۴ GB','.total':'۳۰ GB','.download':'۱۱٫۱ GB','.upload':'۱٫۳ GB',
    '.subTitle':'EPN VPN','.announce':'پیش‌نمایش زنده تمپلیت','.subUrl':'https://example.com/sub',
    '.subJsonUrl':'https://example.com/sub?format=json','.subClashUrl':'https://example.com/sub?format=clash',
    '.totalByte':'32212254720','.downloadByte':'11918534246','.uploadByte':'1395864371',
    '.expire':str(int(_t.time())+18*86400),'.lastOnline':str(int(_t.time()*1000)-3600000)}
    if state == 'ending':
        repl.update({'.remained':'۱٫۵ GB', '.used':'۲۸٫۵ GB', '.downloadByte':'29206009774', '.uploadByte':'1395864371',
                     '.expire':str(int(_t.time())+2*86400)})
    elif state == 'expired':
        repl.update({'.remained':'۰ GB', '.used':'۳۰ GB', '.downloadByte':'30816390349', '.uploadByte':'1395864371',
                     '.expire':str(int(_t.time())-86400)})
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
    return body

_AUTH_LOCK = threading.Lock()
_AUTH_FAILS = {}  # ip -> list[float] timestamps of failed auth attempts
_AUTH_WINDOW = 60.0
_AUTH_MAX_FAILS = 10

class H(BaseHTTPRequestHandler):
    server_version = 'SubCraft'
    sys_version = ''
    def version_string(self): return 'SubCraft'
    def log_message(self, *a): pass
    def _client_ip(self):
        return (self.client_address[0] if self.client_address else 'unknown')
    def _token_from_req(self, q):
        ah = self.headers.get('Authorization', '')
        if ah.lower().startswith('bearer '):
            return ah[7:].strip()
        return q.get('token', [''])[0]
    def _check_auth(self, q):
        """Return 200 if authorized, 429 if rate-limited, or 401 if unauthorized.
        Never locks out a caller presenting the valid token."""
        tok = self._token_from_req(q)
        ip = self._client_ip()
        now = time.monotonic()
        if TOKEN and tok and secrets.compare_digest(tok, TOKEN):
            with _AUTH_LOCK: _AUTH_FAILS.pop(ip, None)
            return 200
        with _AUTH_LOCK:
            hist = [t for t in _AUTH_FAILS.get(ip, ()) if now - t < _AUTH_WINDOW]
            if len(hist) >= _AUTH_MAX_FAILS:
                _AUTH_FAILS[ip] = hist
                return 429
            hist.append(now)
            _AUTH_FAILS[ip] = hist
        time.sleep(0.25)  # mild slowdown for invalid token guesses
        return 401
    def auth(self, q):
        return self._check_auth(q) == 200
    def _deny(self, status):
        if status == 429:
            return self.send_b('too many attempts', code=429, extra_headers={'Retry-After': '60'})
        return self.send_b('unauthorized', code=401)
    def send_b(self, body, ctype='text/html; charset=utf-8', code=200, cache=None, etag=None, extra_headers=None):
        b = body if isinstance(body, bytes) else body.encode()
        if etag and self.headers.get('If-None-Match') == etag:
            self.send_response(304); self.send_header('ETag', etag)
            if cache: self.send_header('Cache-Control', cache)
            self.end_headers(); return
        ae = self.headers.get('Accept-Encoding', '')
        use_gz = ('gzip' in ae and len(b) > 1024 and (ctype.startswith('text/') or 'json' in ctype))
        if use_gz: b = gzip.compress(b, compresslevel=5)
        self.send_response(code); self.send_header('Content-Type', ctype)
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        if ctype.startswith('text/html'):
            self.send_header('X-Frame-Options', 'SAMEORIGIN')
        if use_gz: self.send_header('Content-Encoding', 'gzip')
        if cache: self.send_header('Cache-Control', cache)
        else:
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Pragma', 'no-cache')
        if etag: self.send_header('ETag', etag)
        if extra_headers:
            for k, v in extra_headers.items(): self.send_header(k, v)
        self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        route = _route(u.path)
        if route is None: return self.send_b('not found', code=404)
        u = u._replace(path=route)
        st = self._check_auth(q)
        if st != 200: return self._deny(st)
        if u.path == '/':
            tok = q.get('token', [''])[0]
            if not tok:
                body = _prefix(_load_panel_file('ui.html'))
            else:
                body = _prefix(_load_panel_file('ui.html')).replace('/assets/vazirmatn.css', '/assets/vazirmatn.css?token=' + tok)
            return self.send_b(body)
        if u.path == '/assets/vazirmatn.css':
            css_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vazirmatn.css')
            st = os.stat(css_p)
            etag = f'"{int(st.st_mtime)}-{st.st_size}"'
            return self.send_b(VAZIR_CSS, 'text/css; charset=utf-8', cache='private, max-age=604800', etag=etag)
        if u.path == '/preview':
            tpl = re.sub(r'[^\w\-]', '', q.get('tpl', [''])[0])
            img_fmt = ('/' + BASE_PATH if BASE_PATH else '') + '/images/{}?token=' + q.get('token', [''])[0]
            if q.get('draft', [''])[0] == '1': body, raw = draft_source(img_fmt)
            else: body, raw = preview_source(tpl, img_fmt if tpl else None)
            if raw: return self.send_b(body)
            body = fill_sample(body, q.get('state', [''])[0]).replace('</body>', EDITOR + '</body>')
            return self.send_b(body)
        if u.path == '/api/config': return self.send_b(json.dumps(load_cfg(), ensure_ascii=False), 'application/json')
        if u.path == '/api/templates':
            return self.send_b(json.dumps(list_tpls(), ensure_ascii=False), 'application/json')
        if u.path == '/api/health':
            sub_p = os.path.join(THEME_DIR, 'sub.html')
            sub_ok = os.path.exists(sub_p)
            return self.send_b(json.dumps({
                'ok': True,
                'active': active_tpl(),
                'templates_count': len(list_tpls()['templates']),
                'sub_exists': sub_ok,
                'sub_kb': os.path.getsize(sub_p) // 1024 if sub_ok else 0,
            }, ensure_ascii=False), 'application/json')
        if u.path == '/api/export':
            name = re.sub(r'[^\w\-]', '', parse_qs(u.query).get('name', [''])[0])
            pth = tpl_cfg_path(name)
            if os.path.exists(pth):
                return self.send_b(open(pth).read(), 'application/json')
            return self.send_b('{}', 'application/json')
        if u.path == '/api/export-html':
            name = re.sub(r'[^\w\-]', '', q.get('name', [''])[0]) or active_tpl()
            body, _raw = preview_source(name)
            b = body.encode()
            if 'gzip' in self.headers.get('Accept-Encoding', ''):
                b = gzip.compress(b, compresslevel=5); gz = True
            else: gz = False
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Disposition', f'attachment; filename="{name}-sub.html"')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Cache-Control', 'no-store')
            if gz: self.send_header('Content-Encoding', 'gzip')
            self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b); return
        if u.path == '/api/backup-zip':
            try: data = _build_backup_zip()
            except ValueError as e:
                return self.send_b(json.dumps({'ok': False, 'error': str(e)}, ensure_ascii=False), 'application/json', 413)
            self.send_response(200)
            self.send_header('Content-Type', 'application/zip')
            self.send_header('Content-Disposition', 'attachment; filename="subcraft-templates-backup.zip"')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data); return
        if u.path == '/api/history':
            name = re.sub(r'[^\w\-]', '', q.get('name', [''])[0]) or active_tpl()
            return self.send_b(json.dumps({'ok': True, 'name': name, 'items': _list_history(name)}, ensure_ascii=False), 'application/json')
        if u.path == '/api/photos':
            return self.send_b(json.dumps(_list_images()), 'application/json')
        if u.path.startswith('/images/'):
            f = os.path.basename(u.path)
            p = os.path.join(APP, 'images', f)
            if os.path.exists(p) and f.endswith('.webp'):
                st = os.stat(p)
                etag = f'"{int(st.st_mtime)}-{st.st_size}"'
                return self.send_b(open(p, 'rb').read(), 'image/webp', cache='private, max-age=3600', etag=etag)
        return self.send_b('not found', code=404)
    def do_POST(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        route = _route(u.path)
        if route is None: return self.send_b('not found', code=404)
        u = u._replace(path=route)
        st = self._check_auth(q)
        if st != 200: return self._deny(st)
        try: n = int(self.headers.get('Content-Length', 0))
        except ValueError: return self.send_b(json.dumps({'ok': False, 'error': 'bad Content-Length'}), 'application/json', 400)
        limit = MAX_RESTORE if u.path == '/api/restore-zip' else MAX_BODY
        if n < 0 or n > limit:
            return self.send_b(json.dumps({'ok': False, 'error': 'حجم درخواست بیش از حد مجاز است (حداکثر ' + str(limit // (1024 * 1024)) + ' MB)'}), 'application/json', 413)
        body = self.rfile.read(n)
        if u.path == '/preview':
            tpl = re.sub(r'[^\w\-]', '', q.get('tpl', [''])[0])
            body, raw = preview_source(tpl)
            return self.send_b(body if raw else fill_sample(body))
        if u.path == '/api/draft':
            try:
                d = json.loads(body or b'{}')
                if not isinstance(d, dict): raise ValueError('draft must be an object')
                DRAFT['cfg'] = d
                return self.send_b(json.dumps({'ok': True}), 'application/json')
            except Exception as e:
                return self.send_b(json.dumps({'ok': False, 'error': str(e)}), 'application/json', 400)
        if u.path == '/api/config':
            try:
                cfg = json.loads(body)
                if not isinstance(cfg, dict): raise ValueError('config باید یک شیء JSON باشد')
                _push_history(active_tpl(), load_cfg())
                save_cfg(cfg)
                return self.send_b(json.dumps({'ok': True, 'bytes': build(cfg)}), 'application/json')
            except Exception as e:
                return self.send_b(json.dumps({'ok': False, 'error': str(e)}), 'application/json')
        if u.path == '/api/history-restore':
            try:
                req = json.loads(body)
                name = re.sub(r'[^\w\-]', '', str(req.get('name', ''))) or active_tpl()
                sid = re.sub(r'[^\w\-]', '', str(req.get('id', '')))
                p = os.path.join(_hist_dir(name), sid + '.json')
                if not sid or not os.path.exists(p): raise ValueError('نسخه تاریخچه پیدا نشد')
                old = json.load(open(p))
                if not isinstance(old, dict): raise ValueError('فایل تاریخچه نامعتبر است')
                _write_json(tpl_cfg_path(name), old)
                if active_tpl() == name: build(load_cfg())
                return self.send_b(json.dumps({'ok': True}), 'application/json')
            except Exception as e:
                return self.send_b(json.dumps({'ok': False, 'error': str(e)}), 'application/json', 400)
        if u.path == '/api/restore-zip':
            try:
                cnt = _restore_backup_zip(body)
                _CACHE['src_mt'] = 0; _CACHE['img_mt'] = 0
                build(load_cfg())
                return self.send_b(json.dumps({'ok': True, 'files': cnt, **list_tpls()}, ensure_ascii=False), 'application/json')
            except Exception as e:
                return self.send_b(json.dumps({'ok': False, 'error': str(e)}), 'application/json', 400)
        if u.path == '/api/templates':
            try:
                req = json.loads(body); act = req.get('action'); name = re.sub(r'[^\w\-]', '', req.get('name', ''))[:40]
                if act == 'create':
                    if not name: raise ValueError('نام قالب باید با حروف انگلیسی، عدد، - یا _ باشد')
                    dst_dir = os.path.join(tpl_dir(), name)
                    os.makedirs(dst_dir, exist_ok=True)
                    base = load_cfg() if req.get('from_current') else copy.deepcopy(DEFAULT)
                    if req.get('from_current') and base.get('raw'):
                        import shutil
                        src_raw = os.path.join(tpl_dir(), active_tpl(), 'raw.html')
                        if os.path.exists(src_raw): shutil.copy2(src_raw, os.path.join(dst_dir, 'raw.html'))
                    _write_json(tpl_cfg_path(name), base)
                    set_active(name); build(load_cfg())
                elif act == 'duplicate':
                    new = re.sub(r'[^\w\-]', '', req.get('new_name', ''))[:40]
                    src_dir = os.path.join(tpl_dir(), name)
                    dst_dir = os.path.join(tpl_dir(), new)
                    if not name or not os.path.isdir(src_dir): raise ValueError('قالب مبدأ پیدا نشد')
                    if not new: raise ValueError('نام جدید باید با حروف انگلیسی، عدد، - یا _ باشد')
                    if os.path.exists(dst_dir): raise ValueError('قالبی با این نام از قبل وجود دارد')
                    import shutil; shutil.copytree(src_dir, dst_dir)
                    set_active(new); build(load_cfg())
                elif act == 'preset_henzo':
                    name = name or 'henzo-style'
                    os.makedirs(os.path.join(tpl_dir(), name), exist_ok=True)
                    base = dict(DEFAULT); base.update({
                        'accent1': '#6366f1', 'accent2': '#22d3ee', 'card_radius': 28,
                        'font_scale': 105, 'section_gap': 16, 'custom_css': HENZO_CSS})
                    json.dump(base, open(tpl_cfg_path(name), 'w'), ensure_ascii=False, indent=1)
                    set_active(name); build(load_cfg())
                elif act == 'import':
                    if not name: raise ValueError('نام قالب نامعتبر است')
                    cfg_in = req.get('config') or {}
                    if not isinstance(cfg_in, dict): raise ValueError('config نامعتبر')
                    os.makedirs(os.path.join(tpl_dir(), name), exist_ok=True)
                    base = dict(DEFAULT); base.update(cfg_in)
                    json.dump(base, open(tpl_cfg_path(name), 'w'), ensure_ascii=False, indent=1)
                    set_active(name); build(load_cfg())
                elif act in ('preset_ocean', 'preset_obsidian', 'preset_sunset'):
                    pname = {'preset_ocean': 'ocean-glass', 'preset_obsidian': 'obsidian-green', 'preset_sunset': 'sunset-coral'}[act]
                    name = name or pname
                    os.makedirs(os.path.join(tpl_dir(), name), exist_ok=True)
                    base = dict(DEFAULT); base.update(PRESET_CFGS[pname])
                    json.dump(base, open(tpl_cfg_path(name), 'w'), ensure_ascii=False, indent=1)
                    set_active(name); build(load_cfg())
                elif act == 'preset_adamak':
                    name = name or 'adamak-style'
                    os.makedirs(os.path.join(tpl_dir(), name), exist_ok=True)
                    base = dict(DEFAULT); base.update({
                        'accent1': '#f5c542', 'accent2': '#f59e0b', 'card_radius': 22,
                        'font_scale': 100, 'section_gap': 14, 'custom_css': ADAMAK_CSS})
                    json.dump(base, open(tpl_cfg_path(name), 'w'), ensure_ascii=False, indent=1)
                    set_active(name); build(load_cfg())
                elif act == 'preset_v6':
                    name = name or 'sanaei-v6'
                    os.makedirs(os.path.join(tpl_dir(), name), exist_ok=True)
                    import shutil
                    shutil.copy2(os.path.join(APP, 'presets', 'sanaei-v6.html'),
                                 os.path.join(tpl_dir(), name, 'raw.html'))
                    base = dict(DEFAULT); base['raw'] = True
                    json.dump(base, open(tpl_cfg_path(name), 'w'), ensure_ascii=False, indent=1)
                    set_active(name); build(load_cfg())
                elif act == 'preset_v570':
                    name = name or 'sub-theme-v570'
                    os.makedirs(os.path.join(tpl_dir(), name), exist_ok=True)
                    import shutil
                    shutil.copy2(os.path.join(APP, 'presets', 'sub-theme-v5.70.html'),
                                 os.path.join(tpl_dir(), name, 'raw.html'))
                    base = dict(DEFAULT); base['raw'] = True
                    json.dump(base, open(tpl_cfg_path(name), 'w'), ensure_ascii=False, indent=1)
                    set_active(name); build(load_cfg())
                elif act == 'activate':
                    if not name or not os.path.isdir(os.path.join(tpl_dir(), name)):
                        raise ValueError('قالب پیدا نشد')
                    set_active(name); build(load_cfg())
                elif act == 'delete':
                    if not name or name == active_tpl() or name == 'default':
                        raise ValueError('امکان حذف قالب فعال یا default وجود ندارد')
                    import shutil; shutil.rmtree(os.path.join(tpl_dir(), name), ignore_errors=True)
                elif act == 'rename':
                    new = re.sub(r'[^\w\-]', '', req.get('new_name', ''))[:40]
                    if not name or name == 'default':
                        raise ValueError('امکان تغییر نام قالب default وجود ندارد')
                    if not new:
                        raise ValueError('نام جدید باید با حروف انگلیسی، عدد، - یا _ باشد')
                    if not os.path.isdir(os.path.join(tpl_dir(), name)):
                        raise ValueError('قالب پیدا نشد')
                    if os.path.exists(os.path.join(tpl_dir(), new)):
                        raise ValueError('قالبی با این نام از قبل وجود دارد')
                    was_active = (active_tpl() == name)
                    os.rename(os.path.join(tpl_dir(), name), os.path.join(tpl_dir(), new))
                    if was_active: set_active(new)
                else:
                    raise ValueError('عملیات نامعتبر است')
                return self.send_b(json.dumps({'ok': True, **list_tpls()}, ensure_ascii=False), 'application/json')
            except Exception as e:
                return self.send_b(json.dumps({'ok': False, 'error': str(e)}), 'application/json')
        if u.path == '/api/update':
            import io, sys, tarfile, urllib.request, shutil, subprocess
            tmp = os.path.join(APP, '.update-tmp')
            try:
                url = 'https://github.com/Esbyd/SubCraft/archive/refs/heads/main.tar.gz'
                data = urllib.request.urlopen(url, timeout=60).read()
                tf = tarfile.open(fileobj=io.BytesIO(data), mode='r:gz')
                shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
                try: tf.extractall(tmp, filter='data')
                except TypeError: tf.extractall(tmp)
                root = os.path.join(tmp, os.listdir(tmp)[0])
                cand = os.path.join(root, 'panel', 'panel.py')
                if not os.path.exists(cand): raise ValueError('بسته آپدیت ناقص است')
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                import updater
                def verify():
                    _CACHE['src_mt'] = 0; _CACHE['img_mt'] = 0
                    build(load_cfg())
                updater.apply_update(root, APP, verify)
                subprocess.Popen(['systemd-run', '--on-active=2s', 'systemctl', 'restart', 'sanaei-panel'],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return self.send_b(json.dumps({'ok': True}), 'application/json')
            except Exception as e:
                return self.send_b(json.dumps({'ok': False, 'error': str(e)}), 'application/json')
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        if u.path == '/api/photo':
            m = re.search(rb'name="name"\r\n\r\n([^\r\n]+)', body)
            f = re.search(rb'name="file"; filename="[^"]*"\r\nContent-Type: [^\r\n]+\r\n\r\n(.*)\r\n--', body, re.S)
            if not m or not f:
                return self.send_b(json.dumps({'ok': False, 'error': 'درخواست آپلود نامعتبر است'}), 'application/json', 400)
            name = os.path.basename(m.group(1).decode(errors='ignore'))
            if not re.fullmatch(r'[a-z]{2}-\d+\.webp', name):
                return self.send_b(json.dumps({'ok': False, 'error': 'نام فایل مجاز نیست'}), 'application/json', 400)
            data = f.group(1)
            if len(data) > MAX_PHOTO:
                return self.send_b(json.dumps({'ok': False, 'error': 'حجم عکس بیش از ۵ MB است'}), 'application/json', 413)
            # validate image magic bytes (WebP, PNG, JPEG, GIF)
            is_img = (data[:4] == b'RIFF' and data[8:12] == b'WEBP') or data[:8] == b'\x89PNG\r\n\x1a\n' or data[:3] == b'\xff\xd8\xff' or data[:4] == b'GIF8'
            if not is_img:
                return self.send_b(json.dumps({'ok': False, 'error': 'فایل انتخاب‌شده تصویر معتبر نیست'}), 'application/json', 400)
            p = os.path.join(APP, 'images', name)
            tmp = p + '.tmp'
            open(tmp, 'wb').write(data); os.replace(tmp, p)
            keep = os.path.join(APP, 'user_images'); os.makedirs(keep, exist_ok=True)
            import shutil
            shutil.copy2(p, os.path.join(keep, name))
            _CACHE['img_mt'] = 0  # invalidate image listing cache
            return self.send_b(json.dumps({'ok': True}), 'application/json')
        return self.send_b('not found', code=404)

if __name__ == '__main__':
    if not TOKEN: TOKEN = secrets.token_urlsafe(18); print('PANEL_TOKEN=' + TOKEN)
    print(f'panel on :{PORT}/'+(BASE_PATH+'/' if BASE_PATH else '')+f'  theme_dir={THEME_DIR}')
    ThreadingHTTPServer(('0.0.0.0', PORT), H).serve_forever()
