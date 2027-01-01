"""Opt-in page extras (cfg['extras']). With nothing configured the page is unchanged.

sub.html is a Go template, so injected output must never contain a double opening brace.
"""
import html
import json
import re

_DATE = re.compile(r'\d{4}-\d{2}-\d{2}')
_FONT = re.compile(r'data:(?:font/(?:woff2?|ttf|otf)|application/(?:octet-stream|font-woff2?|x-font-ttf));base64,[A-Za-z0-9+/=]+'
                   r'|https://[\w\-.~:/?&=%+@]+\.(?:woff2?|ttf|otf)')
BOOL = ('smart_renew', 'smart_hide_plans', 'onboarding', 'quick_summary', 'smart_connect', 'status_colors', 'group_countries')
TEXT = ('ann_text', 'qr_caption', 'onboard_1', 'onboard_2', 'onboard_3')
DATES = ('ann_start', 'ann_end', 'season_start', 'season_end')
COLORS = ('ann_color', 'qr_color', 'chart_color')
CHOICES = {'season': ('nowruz', 'yalda'), 'default_lang': ('en',), 'chart_type': ('bar',), 'chart_days': ('3', '5')}


def clean(raw, safe_img, col):
    o = {}
    for k in BOOL:
        if raw.get(k) is True: o[k] = True
    for k in TEXT:
        v = str(raw.get(k) or '').strip()[:300]
        if v: o[k] = v
    for k in DATES:
        if _DATE.fullmatch(str(raw.get(k) or '')): o[k] = raw[k]
    for k in COLORS:
        if col(raw.get(k)): o[k] = col(raw.get(k))
    for k, allowed in CHOICES.items():
        if str(raw.get(k)) in allowed: o[k] = str(raw[k])
    user = str(raw.get('renew_tg') or '').strip().lstrip('@')
    if re.fullmatch(r'\w{4,32}', user, re.A): o['renew_tg'] = user
    for k in ('favicon', 'home_icon', 'qr_logo'):
        if safe_img(raw.get(k)): o[k] = safe_img(raw.get(k))
    return o


CSS = """
.sc-hl{outline:3px solid #f59e0b!important}
.sc-hide{display:none!important}
.sc-ann{position:relative;padding:14px 16px 14px 42px;border-radius:16px;color:#fff;margin-bottom:18px}
.sc-ann button{position:absolute;left:10px;top:10px;background:none;border:0;color:inherit;font-size:18px;cursor:pointer}
.sc-qr{position:relative;display:inline-block}
.sc-qr>img.sc-logo{position:absolute;left:50%;top:50%;width:34px!important;height:34px;margin:-17px 0 0 -17px;border-radius:8px;background:#fff;padding:2px}
.sc-modal{position:fixed;inset:0;z-index:999;background:rgba(0,0,0,.7);display:grid;place-items:center;padding:20px}
.sc-modal>div{background:#0a2433;color:#fff;border-radius:20px;padding:22px;max-width:360px}
body.sc-nowruz{background:linear-gradient(160deg,#064e3b,#14532d 55%,#3f6212)!important}
body.sc-yalda{background:linear-gradient(160deg,#3b0a1a,#7f1d1d 55%,#1e1b4b)!important}
body.sc-nowruz::after,body.sc-yalda::after{position:fixed;top:8px;left:50%;font-size:26px;pointer-events:none}
body.sc-nowruz::after{content:'🌱🌷'}
body.sc-yalda::after{content:'🍉🕯️'}
.sc-st{border:2px solid;border-radius:14px;padding:10px 14px;margin-bottom:14px;text-align:center;font-weight:800}
.sc-st.ok{border-color:#22c55e;background:rgba(34,197,94,.14)}
.sc-st.low{border-color:#eab308;background:rgba(234,179,8,.14)}
.sc-st.off{border-color:#ef4444;background:rgba(239,68,68,.14)}
.sc-grp{margin-bottom:8px}
.sc-grp>summary{cursor:pointer;padding:10px 4px;font-weight:800}
.sc-sum{padding:16px;margin-bottom:18px}
.sc-sum .sc-row{display:flex;justify-content:space-around;gap:12px;text-align:center;margin-bottom:12px}
.sc-sum b{display:block;font-size:22px}
.sc-sum .btn{display:block;width:100%;box-sizing:border-box;text-align:center;border:0;border-radius:14px;padding:12px;background:var(--signal,#2ee6a8);color:#03202b!important;font-weight:800;text-decoration:none}
"""

JS = r"""
(function(){
var X=__DATA__;
function $(s){return document.querySelector(s)}
function el(t,c,txt){var e=document.createElement(t);if(c)e.className=c;if(txt)e.textContent=txt;return e}
function get(k){try{return localStorage.getItem(k)}catch(e){return null}}
function put(k,v){try{localStorage.setItem(k,v)}catch(e){}}
var now=new Date(),today=now.getFullYear()+'-'+('0'+(now.getMonth()+1)).slice(-2)+'-'+('0'+now.getDate()).slice(-2);
function within(a,b){return (!a||today>=a)&&(!b||today<=b)}
var wrap=$('.wrap');

var used=(Number(dlByte)||0)+(Number(ulByte)||0),tot=Number(totalByte)||0;
var wv=typeof SC_OPTS.warn_volume_pct==='number'?SC_OPTS.warn_volume_pct:20;
var wd=typeof SC_OPTS.warn_days==='number'?SC_OPTS.warn_days:3;
var ending=(tot>0&&(used>=tot||(wv>0&&(tot-used)/tot<wv/100)))||(expireSec>0&&(expireSec*1000<=Date.now()||(wd>0&&expireSec*1000-Date.now()<wd*86400000)));
var plans=$('[data-sec="plans"]');
if(plans&&X.smart_renew&&ending){plans.classList.add('sc-hl');var u=$('[data-sec="usage"]');if(u)u.parentNode.insertBefore(plans,u)}
if(plans&&X.smart_hide_plans&&!ending)plans.classList.add('sc-hide');

if(X.renew_tg){
 document.addEventListener('click',function(e){
  var a=e.target.closest('.plan a,[data-i18n="renew_btn"],#warnBox a');if(!a||a.isContentEditable)return;
  e.preventDefault();
  var id=$('#subUrl')?$('#subUrl').textContent.trim().split('/').filter(Boolean).pop():'';
  var user=document.querySelector('[data-sec="usage"] .k+b');
  var left=$('#remainedTxt'),p=a.closest('.plan');
  var msg='سلام، درخواست تمدید دارم.\nنام اشتراک: '+(user&&user.textContent.trim()!=='—'?user.textContent.trim():id)+
   '\nحجم باقی‌مانده: '+(left?left.textContent.trim():'')+(p?'\nپلن: '+p.querySelector('b').textContent.trim():'');
  window.open('https://t.me/'+X.renew_tg+'?text='+encodeURIComponent(msg),'_blank');
 },true);
}

if(wrap&&X.ann_text&&within(X.ann_start,X.ann_end)&&get('sc-ann')!==X.ann_text){
 var a=el('div','sc-ann',X.ann_text),x=el('button','','×');
 a.style.background=X.ann_color||'#b45309';x.setAttribute('aria-label','بستن');
 x.onclick=function(){put('sc-ann',X.ann_text);a.remove()};
 a.appendChild(x);wrap.insertBefore(a,wrap.firstChild);
}

var q=$('#qrcode');
if(q&&(X.qr_color||X.qr_logo||X.qr_caption)){
 q.textContent='';q.classList.add('sc-qr');
 try{new QRCode(q,{text:subUrlVal,width:150,height:150,colorDark:X.qr_color||'#000000',colorLight:'#ffffff',correctLevel:X.qr_logo?QRCode.CorrectLevel.H:QRCode.CorrectLevel.M})}catch(e){}
 if(X.qr_logo){var l=el('img','sc-logo');l.src=X.qr_logo;l.alt='';q.appendChild(l)}
 if(X.qr_caption)q.parentNode.insertBefore(el('div','',X.qr_caption),q.nextSibling);
}

if(X.season&&within(X.season_start,X.season_end))document.body.classList.add('sc-'+X.season);
if(X.default_lang==='en'&&$('#langBtn'))$('#langBtn').click();

var box=$('#chartBox');
function chart(){
 var svg=box.querySelector('svg');if(!svg||svg.getAttribute('data-sc'))return;
 var dots=[].slice.call(svg.querySelectorAll('circle'));if(!dots.length)return;
 svg.setAttribute('data-sc','1');
 var n=Number(X.chart_days)||dots.length,first=dots.length-n;
 var texts=[].slice.call(svg.querySelectorAll('text[text-anchor="middle"]'));
 var color=X.chart_color||dots[0].getAttribute('fill');
 dots.forEach(function(d,i){
  var pct=texts[2*i],day=texts[2*i+1];
  if(i<first){d.remove();pct.remove();day.remove();return}
  var cx=n===dots.length?+d.getAttribute('cx'):36+(i-first)*568/(n-1),cy=+d.getAttribute('cy');
  d.setAttribute('cx',cx);d.setAttribute('fill',color);pct.setAttribute('x',cx);day.setAttribute('x',cx);
  if(X.chart_type==='bar'){
   var r=document.createElementNS('http://www.w3.org/2000/svg','rect');
   r.setAttribute('x',cx-17);r.setAttribute('y',cy);r.setAttribute('width',34);r.setAttribute('height',Math.max(2,190-cy));
   r.setAttribute('rx',6);r.setAttribute('fill',color);svg.insertBefore(r,d);d.remove();
  }
 });
 var paths=[].slice.call(svg.querySelectorAll('path'));
 if(X.chart_type==='bar')paths.forEach(function(p){p.remove()});
 else{
  var left=[].slice.call(svg.querySelectorAll('circle')).map(function(c){return c.getAttribute('cx')+' '+c.getAttribute('cy')});
  var line='M'+left.join(' L');
  paths[1].setAttribute('d',line);paths[1].setAttribute('stroke',color);
  paths[0].setAttribute('d',line+' L604 190 L36 190 Z');
  svg.querySelectorAll('stop').forEach(function(s){s.setAttribute('stop-color',color)});
 }
}
if(box&&(X.chart_type||X.chart_color||X.chart_days)){chart();new MutationObserver(chart).observe(box,{childList:true})}

var best=null;
if(X.smart_connect||X.quick_summary){
 var ua=navigator.userAgent;
 var ios=/iPhone|iPad|iPod/.test(ua)||(/Macintosh/.test(ua)&&navigator.maxTouchPoints>1);
 var want=ios?['streisand:','v2box:','hiddify:','sing-box:']:/Android/.test(ua)?['v2rayng:','hiddify:','nekobox:','sing-box:']:['hiddify:','sing-box:'];
 var links=[].slice.call(document.querySelectorAll('#appBtns a'));
 for(var i=0;i<want.length&&!best;i++)best=links.filter(function(l){return l.getAttribute('href').toLowerCase().indexOf(want[i])===0})[0]||null;
 if(best&&X.smart_connect)best.parentNode.insertBefore(best,best.parentNode.firstChild);
}
if(wrap&&X.quick_summary){
 var sum=el('div','card sc-sum'),row=el('div','sc-row');
 var days=!expireSec?'نامحدود':expireSec<0?faNum(Math.round(-expireSec/86400))+' روز از اولین اتصال':
  expireSec*1000<=Date.now()?'منقضی شده':faNum(Math.ceil((expireSec*1000-Date.now())/86400000))+' روز';
 [['حجم باقی‌مانده',tot>0?$('#remainedTxt').textContent.trim():'نامحدود'],['زمان باقی‌مانده',days]].forEach(function(p){
  var d=el('div','',p[0]);var v=el('b','',p[1]);v.dir='auto';if(/[GMKT]B/.test(p[1]))v.dir='ltr';d.appendChild(v);row.appendChild(d)});
 var go;
 if(best){go=el('a','btn','اتصال با '+best.textContent);go.href=best.getAttribute('href')}
 else{go=el('button','btn','کپی لینک اشتراک');go.onclick=function(){copyText(subUrlVal,go)}}
 sum.appendChild(row);sum.appendChild(go);
 var at=$('#mainTabs')||$('[data-sec="usage"]');
 if(at)at.parentNode.insertBefore(sum,at);
}

if(wrap&&X.status_colors){
 var dead=!!$('.pill.off')||(tot>0&&used>=tot)||(expireSec>0&&expireSec*1000<=Date.now());
 var kind=dead?'off':ending?'low':'ok';
 var st=el('div','sc-st '+kind,{ok:'🟢 وضعیت: فعال',low:'🟡 وضعیت: رو به اتمام',off:'🔴 وضعیت: غیرفعال یا تمام‌شده'}[kind]);
 var ref=$('.sc-sum')||$('#mainTabs')||$('[data-sec="usage"]');
 if(ref)ref.parentNode.insertBefore(st,ref);
}

var list=$('#cfgList');
if(list&&X.group_countries){
 var codes=X.codes||{},other='سایر';
 var country=function(name){
  var m=name.match(/\uD83C[\uDDE6-\uDDFF]\uD83C[\uDDE6-\uDDFF]/);
  if(m){var c=String.fromCharCode(m[0].charCodeAt(1)-0xDDE6+97,m[0].charCodeAt(3)-0xDDE6+97);if(c==='gb')c='uk';return codes[c]?m[0]+' '+codes[c]:m[0]}
  for(var k in codes)if(name.indexOf(codes[k])!==-1){var cc=(k==='uk'?'gb':k).toUpperCase();
   return String.fromCharCode(0xD83C,0xDDE6+cc.charCodeAt(0)-65,0xD83C,0xDDE6+cc.charCodeAt(1)-65)+' '+codes[k]}
  return other;
 };
 var groups={},open={};
 var regroup=function(){
  [].slice.call(list.querySelectorAll('.cfg')).forEach(function(c){
   var key=country(c.querySelector('.name').textContent),g=groups[key];
   if(!g){g=groups[key]=el('details','sc-grp');g.appendChild(el('summary'));g.onclick=function(e){if(e.target.tagName==='SUMMARY')open[key]=!g.open}}
   list.appendChild(g);g.appendChild(c);
  });
  filter();
 };
 var filter=function(){
  var q=$('#search').value.trim();
  Object.keys(groups).forEach(function(key){
   var g=groups[key],n=[].filter.call(g.querySelectorAll('.cfg'),function(c){return c.style.display!=='none'}).length;
   g.firstChild.textContent=key+' ('+faNum(n)+')';g.style.display=n?'':'none';
   g.open=q?n>0:!!(open[key]||g.querySelector('.fav.on'));
  });
 };
 var sortFavs=applyFavs;
 applyFavs=function(){sortFavs();regroup()};
 $('#search').addEventListener('input',filter);
 regroup();
}

if(X.onboarding&&!get('sc-seen')){
 var m=el('div','sc-modal'),c=el('div'),ol=el('ol');
 c.appendChild(el('b','','شروع سریع'));
 [X.onboard_1||'یک اپلیکیشن مثل v2rayNG یا Streisand نصب کنید.',X.onboard_2||'لینک اشتراک را کپی یا مستقیم وارد اپ کنید.',X.onboard_3||'لیست را به‌روز کنید و متصل شوید.']
  .forEach(function(t){ol.appendChild(el('li','',t))});
 var b=el('button','btn','متوجه شدم');b.onclick=function(){put('sc-seen','1');m.remove()};
 c.appendChild(ol);c.appendChild(b);m.appendChild(c);document.body.appendChild(m);
}
})();
"""


def apply(page, cfg, safe_img, col, codes=None):
    raw = cfg.get('extras') if isinstance(cfg.get('extras'), dict) else {}
    o = clean(raw, safe_img, col)
    if o.get('group_countries'):
        o['codes'] = codes or {}
    head = ''
    title = str(raw.get('tab_title') or '').strip()[:80]
    if title:
        t = html.escape(title).replace('{', '&#123;')
        page = re.sub(r'<title>.*?</title>', lambda m: '<title>' + t + '</title>', page, count=1, flags=re.S)
    if o.get('favicon'):
        head += '<link rel="icon" href="%s">' % html.escape(o['favicon'])
    if o.get('home_icon'):
        head += '<link rel="apple-touch-icon" href="%s">' % html.escape(o['home_icon'])
    font = str(raw.get('font_url') or '')
    if _FONT.fullmatch(font):
        head += ("<style>@font-face{font-family:'ScFont';src:url('%s');font-display:swap}\n"
                 "body,button,input{font-family:'ScFont',Tahoma,sans-serif!important}</style>" % font)
    if head:
        page = page.replace('</head>', head + '</head>', 1)
    if o:
        data = json.dumps(o, ensure_ascii=False).replace('</', '<\\/').replace('{{', '\\u007b\\u007b')
        block = '<style>' + CSS + '</style>\n<script>' + JS.replace('__DATA__', data) + '</script>\n'
        i = page.rfind('</body>')
        page = page[:i] + block + page[i:]
    return page
