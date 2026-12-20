#!/usr/bin/env python3
"""Build sub.html from src/sub.src.html + images/*.webp (embedded as base64).
To change a country photo: replace images/<code>-<n>.webp (e.g. de-1.webp
for Germany) or add de-4.webp, then run: python3 build.py
"""
import base64, json, os, re
CODES = {'de':'آلمان','nl':'هلند','us':'آمریکا','uk':'انگلیس','fr':'فرانسه','fi':'فنلاند',
'tr':'ترکیه','ae':'امارات','ch':'سوئیس','pl':'لهستان','it':'ایتالیا','bg':'بلغارستان',
'az':'آذربایجان','al':'آلبانی','ca':'کانادا','se':'سوئد','es':'اسپانیا','no':'نروژ',
'cz':'چک','am':'ارمنستان','lv':'لتونی','ua':'اوکراین','jp':'ژاپن','ie':'ایرلند','dk':'دانمارک'}
imgs = {}
for code, fa in CODES.items():
    arr = []
    for f in sorted(os.listdir('images')):
        if f.startswith(code + '-') and f.endswith('.webp'):
            arr.append('data:image/webp;base64,' + base64.b64encode(open('images/' + f, 'rb').read()).decode())
    if arr:
        imgs[fa] = arr
imgs['بریتانیا'] = imgs.get('انگلیس', [])
src = open('src/sub.src.html').read()
out = src.replace('/*__COUNTRY_IMG__*/{}', json.dumps(imgs, ensure_ascii=False))
open('sub.html', 'w').write(out)
print('sub.html built:', len(out) // 1024, 'KB,', sum(len(v) for v in imgs.values()), 'photos')
