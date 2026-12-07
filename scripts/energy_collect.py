# 에너지공단 효율등급 신고제품 목록 수집 (냉장고·김치냉장고·세탁기·건조기·에어컨, 옛 기준 목록 포함) 261207
#   python scripts/energy_collect.py [저장 폴더]   (깃허브 Actions 같은 바깥 인터넷이 되는 곳에서 실행, 약 7분)
import re, json, time, os, math, sys
import requests

OUT = sys.argv[1] if len(sys.argv) > 1 else 'probe/raw'
os.makedirs(OUT, exist_ok=True)
S = requests.Session()
S.headers.update({'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36',
                  'Accept-Language': 'ko-KR,ko;q=0.9'})
BASE = 'https://eep.energy.or.kr/certification/'
CATS = [252, 148, 123, 241, 132, 298, 299, 239, 240, 103, 118, 306, 260, 261, 146, 153, 157, 310, 311, 312]
log = []
meta = {}


def say(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    log.append(s)


def req(method, url, **kw):
    last = None
    for _ in range(4):
        try:
            r = S.request(method, url, timeout=90, **kw)
            if r.status_code == 200:
                return r
            last = 'status %s' % r.status_code
        except Exception as e:  # noqa
            last = repr(e)
        time.sleep(4)
    say('ERR', method, url, last)
    return None


def text(r):
    b = r.content
    for enc in ('utf-8', 'cp949'):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            pass
    return b.decode('utf-8', 'replace')


def strip(x):
    x = re.sub(r'<[^>]+>', ' ', x)
    x = x.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&#40;', '(').replace('&#41;', ')')
    return re.sub(r'\s+', ' ', x).strip()


def rows_of(t):
    m = re.search(r'<tbody[^>]*>(.*?)</tbody>', t, re.S)
    out = []
    if not m:
        return out
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', m.group(1), re.S):
        tds = re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)
        if len(tds) < 4:
            continue
        no = re.search(r'no=(\d{6,12})', tr) or re.search(r'value="(\d{6,12})"', tr)
        out.append([no.group(1) if no else ''] + [strip(x) for x in tds])
    return out


def head_of(t):
    m = re.search(r'<thead[^>]*>(.*?)</thead>', t, re.S)
    src = m.group(1) if m else t
    return [strip(x) for x in re.findall(r'<th[^>]*>(.*?)</th>', src, re.S)]


def form_of(t):
    a = t.find('<form name="searchform"')
    b = t.find('</form>', a)
    f = t[a:b] if a >= 0 else ''
    d = {}
    for m in re.finditer(r'<input\b[^>]*>', f):
        s = m.group(0)
        if re.search(r'type="(checkbox|image|submit|button)"', s):
            continue
        n = re.search(r'name="([^"]+)"', s)
        v = re.search(r'value="([^"]*)"', s)
        if n:
            d[n.group(1)] = v.group(1) if v else ''
    m = re.search(r'<select[^>]*name="searchfield"[^>]*>(.*?)</select>', f, re.S)
    if m:
        o = re.search(r'<option[^>]*value="([^"]*)"', m.group(1))
        d['searchfield'] = o.group(1) if o else ''
    return d


for n in CATS:
    url = BASE + 'certi_list_%d.aspx' % n
    info = {}
    try:
        r = req('GET', url)
        if r is None:
            meta[n] = {'err': 'list'}
            continue
        t = text(r)
        m = re.search(r'<h5[^>]*>(.*?)</h5>', t, re.S)
        info['title'] = strip(m.group(1)) if m else ''
        m = re.search(r'총\s*(?:<[^>]+>\s*)*([\d,]+)\s*(?:<[^>]+>\s*)*건', t)
        total = int(m.group(1).replace(',', '')) if m else 0
        info['total'] = total
        info['head'] = head_of(t)
        info['notes'] = [strip(x) for x in re.findall(r'※[^<]{10,400}', t)][:4]
        rows = rows_of(t)
        if len(rows) < total:
            per = 50
            pages = math.ceil(total / per)
            rows = []
            f = form_of(t)
            for p in range(1, pages + 1):
                f.update({'page': str(p), 'Nowpage': str(p), 'record_cnt': str(per), 'searchword': '', 'grade': ''})
                rp = req('POST', url, data=f, headers={'Referer': url})
                if rp is None:
                    say('page fail', n, p)
                    break
                tp = text(rp)
                got = rows_of(tp)
                rows += got
                f2 = form_of(tp)
                if f2.get('__VIEWSTATE'):
                    f = f2
                if p == 1:
                    say('paged', n, 'page1 rows', len(got), 'pages', pages)
                if not got:
                    say('empty page', n, p)
                    break
                time.sleep(0.3)
        info['rows'] = len(rows)
        seen = set()
        with open('%s/list_%d.tsv' % (OUT, n), 'w', encoding='utf-8') as fo:
            fo.write('\t'.join(['no'] + info['head']) + '\n')
            for x in rows:
                k = '\t'.join(x)
                if k in seen:
                    continue
                seen.add(k)
                fo.write(k + '\n')
        info['uniq'] = len(seen)
        # 엑셀 내보내기(칸이 더 많을 수 있음)
        re_x = req('GET', BASE + 'certi_excel_%d.aspx' % n, params={'searchfield': '', 'searchword': ''}, headers={'Referer': url})
        if re_x is not None:
            b = re_x.content
            info['excel'] = {'len': len(b), 'type': re_x.headers.get('Content-Type'), 'disp': re_x.headers.get('Content-Disposition'), 'head': repr(b[:80])}
            if 500 < len(b) < 30_000_000:
                open('%s/excel_%d.bin' % (OUT, n), 'wb').write(b)
        say('done', n, info['title'], 'total', total, 'rows', info['rows'], 'uniq', info['uniq'], 'excel', (info.get('excel') or {}).get('len'))
    except Exception as e:  # noqa
        info['err'] = repr(e)
        say('FAIL', n, repr(e))
    meta[n] = info
    time.sleep(0.5)

json.dump(meta, open(OUT + '/meta.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(OUT + '/log.txt', 'w', encoding='utf-8').write('\n'.join(log))
