# 닷컴 비교 판매 → 회사 PC용 HTML 파일 1개 (판촉·사진 포함 완성본에 오늘 닷컴 순위만 바꿔 넣음)
# 사용: python3 scripts/lge_html.py --base <완성본.html 또는 .zip> [--noimg] [--prev <어제 lge_dotcom.json>]
#   완성본 = 구글 드라이브 "Claude 작업 폴더"의 최신 닷컴비교판매_12월_YYMMDD_vN.zip (판촉이 들어 있어 깃허브에는 올리지 않음)
#   바꾸는 것: window.__D(닷컴 순위) = data/lge_dotcom.json, 새로 생긴 모델 사진만 window.__TH에 추가, 제목 날짜
#   출력: out/닷컴비교판매_YYMMDD_v1.html  +  마지막 줄에 메일용 요약(JSON)
import json, os, sys, io, base64, urllib.request, zipfile, re
ROOT = os.path.join(os.path.dirname(__file__), '..')
UA = 'Mozilla/5.0'


def arg(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


def thumb(url):
    try:
        from PIL import Image
        req = urllib.request.Request(url, headers={'User-Agent': UA})
        im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=15).read())).convert('RGB')
        im.thumbnail((180, 180)); b = io.BytesIO(); im.save(b, 'WEBP', quality=60)
        return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()
    except Exception:
        return ''


def read_base(p):
    if p.lower().endswith('.zip'):
        z = zipfile.ZipFile(p)
        names = [n for n in z.namelist() if n.lower().endswith('.html')]
        assert names, '압축 파일 안에 html이 없어요'
        return z.read(max(names, key=lambda n: z.getinfo(n).file_size)).decode('utf-8')
    return open(p, encoding='utf-8').read()


def js(o):
    return json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')


def swap(s, name, new):
    """첫 번째 <script> 안의 window.__NAME={...} 값을 통째로 바꿈"""
    k = s.index('window.__' + name + '=') + len('window.__' + name + '=')
    _, end = json.JSONDecoder().raw_decode(s, k)
    return s[:k] + new + s[end:], k


def get(s, name):
    k = s.index('window.__' + name + '=') + len('window.__' + name + '=')
    return json.JSONDecoder().raw_decode(s, k)[0]


def imgs_of(o, out):
    if isinstance(o, dict):
        if isinstance(o.get('img'), str) and o['img'].startswith('http'): out.add(o['img'])
        for v in o.values(): imgs_of(v, out)
    elif isinstance(o, list):
        for v in o: imgs_of(v, out)
    return out


def summary(D, P=None):
    only = 0; cards = 0; top1 = {}
    for c in D['cats']:
        for g in c['groups']:
            top = sorted(c['buy'].get(g, []), key=lambda x: x.get('r', 99))[:10]
            only += sum(1 for x in top if x.get('only'))
            cards += sum(1 for x in top if x['m'] in D.get('cards', {}))
            if top: top1[c['name'] + ' · ' + g] = top[0]['m']
    r = {'updated': D['updated'], 'only': only, 'cards': cards, 'top1': top1}
    if P:
        r['changed'] = [[k, P[k], v] for k, v in top1.items() if k in P and P[k] != v]
    return r


def main():
    base = arg('--base')
    assert base, '--base <완성본 html/zip> 가 필요해요'
    D = json.load(open(os.path.join(ROOT, 'data', 'lge_dotcom.json'), encoding='utf-8'))
    s = read_base(base)
    old = get(s, 'D')
    s, _ = swap(s, 'D', js(D))
    # 새 모델 사진 (완성본에 없는 것만)
    TH = get(s, 'TH'); new = [u for u in imgs_of(D, set()) if u not in TH]; got = 0
    if '--noimg' not in sys.argv:
        for u in new:
            t = thumb(u)
            if t: TH[u] = t; got += 1
        s, _ = swap(s, 'TH', js(TH))
    s = re.sub(r'<title>(닷컴 비교 [^<·]*?)( · [^<]*)?</title>', lambda m: '<title>' + m.group(1).strip() + ' · ' + D['updated'][:10] + '</title>', s, count=1)
    os.makedirs(os.path.join(ROOT, 'out'), exist_ok=True)
    ymd = D['updated'][2:10].replace('-', '')
    fn = os.path.abspath(os.path.join(ROOT, 'out', f'닷컴비교판매_{ymd}_v1.html'))
    open(fn, 'w', encoding='utf-8').write(s)
    prev = arg('--prev')
    P = summary(json.load(open(prev, encoding='utf-8')))['top1'] if prev and os.path.exists(prev) else summary(old)['top1']
    r = summary(D, P); r.update(file=fn, size=os.path.getsize(fn), base_updated=old['updated'], new_img=len(new), new_img_ok=got)
    print(json.dumps(r, ensure_ascii=False))


if __name__ == '__main__':
    main()
