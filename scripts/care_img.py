# 케어·설치 탭 출력용 사진을 저장소에 작게 복사 (이미지 저장·인쇄 때 다른 사이트 사진이 빠지지 않게)
# 케어 항목 사진(guide.json care.svc) + 매장 모델 사진(guide.json mi.img) → data/care_img/<해시>.webp, map.json
import json, io, os, hashlib, urllib.request, concurrent.futures as cf
from PIL import Image
B = os.path.join(os.path.dirname(__file__), '..'); O = os.path.join(B, 'data/care_img'); os.makedirs(O, exist_ok=True)
G = json.load(open(os.path.join(B, 'data/guide.json'), encoding='utf-8'))
LG = lambda u: u if u.startswith('http') else 'https://www.lge.co.kr' + ('' if u.startswith('/') else '/') + u
urls = {}
for m, v in G['mi'].items():
    for x in (G['care'].get(m) or {}).get('svc') or []:
        if x[3]: urls[x[3]] = (LG(x[3]), 360)
    if v.get('img'): urls[v['img']] = (LG(v['img']), 300)
def one(k):
    u, w = urls[k]; f = hashlib.sha1(k.encode()).hexdigest()[:12] + '.webp'; p = os.path.join(O, f)
    if os.path.exists(p): return k, f
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 Chrome/124', 'Referer': 'https://www.lge.co.kr/'}), timeout=25).read()
        im = Image.open(io.BytesIO(b)).convert('RGB'); im.thumbnail((w, w)); im.save(p, 'WEBP', quality=72)
        return k, f
    except Exception as e:
        print('실패', u, str(e)[:60]); return k, None
mp = {}
with cf.ThreadPoolExecutor(10) as ex:
    for k, f in ex.map(one, list(urls)):
        if f: mp[k] = f
json.dump(mp, open(os.path.join(O, 'map.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('사진', len(urls), '저장', len(mp))
