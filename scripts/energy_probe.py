# 에너지공단 효율등급 신고제품 자료를 받을 수 있는지 확인하는 임시 스크립트 (261207)
import re, json, time, os
import requests

os.makedirs('probe/html', exist_ok=True)
os.makedirs('probe/js', exist_ok=True)
S = requests.Session()
S.headers.update({'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36',
                  'Accept-Language': 'ko-KR,ko;q=0.9'})
log = []


def say(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    log.append(s)


def get(url, **kw):
    last = None
    for _ in range(3):
        try:
            return S.get(url, timeout=45, **kw)
        except Exception as e:  # noqa
            last = e
            time.sleep(3)
    say('ERR', url, repr(last))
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
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', x)).strip()


BASE = 'https://eep.energy.or.kr/certification/'
WANT = re.compile('냉장고|세탁기|건조기|냉방기|냉난방기|에어컨')
cats = {}
try:
    for n in range(100, 321):
        r = get(BASE + 'certi_list_%d.aspx' % n, allow_redirects=False)
        if r is None:
            cats[n] = {'err': 1}
            continue
        info = {'status': r.status_code, 'len': len(r.content)}
        if r.status_code == 200:
            t = text(r)
            m = re.search(r'<h5[^>]*>(.*?)</h5>', t, re.S)
            info['title'] = strip(m.group(1)) if m else ''
            m = re.search(r'총\s*(?:<[^>]+>\s*)*([\d,]+)\s*(?:<[^>]+>\s*)*건', t)
            info['total'] = m.group(1) if m else ''
            info['th'] = [strip(x) for x in re.findall(r'<th[^>]*>(.*?)</th>', t, re.S)][:24]
            info['rows'] = len(re.findall(r'certi_view_%d\.aspx\?no=' % n, t))
            d = re.findall(r'>\s*(\d{4}-\d{2}-\d{2})\s*<', t)
            info['dates'] = [min(d), max(d)] if d else []
            info['notes'] = [strip(x) for x in re.findall(r'※[^<]{10,300}', t)][:3]
            if info['title'] and WANT.search(info['title']) and len(t) < 3_000_000:
                open('probe/html/list_%d.html' % n, 'w', encoding='utf-8').write(t)
            if n == 299:
                srcs = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', t)
                info['script_src'] = srcs
                inl = re.findall(r'<script(?![^>]*src=)[^>]*>(.*?)</script>', t, re.S)
                open('probe/js/inline_299.js', 'w', encoding='utf-8').write('\n/* ---- */\n'.join(inl))
                for s in srcs:
                    if s.startswith('http') and 'eep.energy.or.kr' not in s:
                        continue
                    u = requests.compat.urljoin(BASE + 'certi_list_299.aspx', s)
                    rj = get(u)
                    if rj is not None and rj.status_code == 200:
                        tj = text(rj)
                        if re.search(r'excel_export|SearchClick|CERTI_POPUP|DataTable', tj) and len(tj) < 400_000:
                            name = re.sub(r'[^A-Za-z0-9_.-]', '_', s.split('?')[0].split('/')[-1]) or 'x.js'
                            open('probe/js/' + name, 'w', encoding='utf-8').write(tj)
                            say('js saved', s, len(tj))
        cats[n] = info
        if n % 20 == 0:
            say('scan', n)
        time.sleep(0.25)
except Exception as e:  # noqa
    say('SCAN FAIL', repr(e))
json.dump(cats, open('probe/eep_cats.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# 상세 화면·효율정보공개 화면도 한 장씩
for name, url in [('view_299', BASE + 'certi_view_299.aspx?no=299260139'), ('api_info', 'https://eep.energy.or.kr/more/api_info.aspx')]:
    r = get(url)
    if r is not None:
        say(name, r.status_code, len(r.content))
        if r.status_code == 200:
            open('probe/html/%s.html' % name, 'w', encoding='utf-8').write(text(r))

# 공공데이터포털 CSV
try:
    r = get('https://www.data.go.kr/data/15083315/fileData.do')
    if r is not None:
        t = text(r)
        say('datago', r.status_code, len(t))
        open('probe/html/datago_15083315.html', 'w', encoding='utf-8').write(t)
        for pat in [r'fn_fileDataDown\([^)]*\)', r'uddi:[0-9a-fA-F_-]+', r'atchFileId[^"\'&<>\s]{0,60}', r'FILE_\d+', r'fileDownload\.do[^"\'<>\s]*']:
            say(pat, sorted(set(re.findall(pat, t)))[:10])
        files = sorted(set(re.findall(r'FILE_\d+', t)))
        uddis = sorted(set(re.findall(r'uddi:[0-9a-fA-F_-]+', t)))
        for u in uddis[:3]:
            r2 = get('https://www.data.go.kr/tcs/dss/selectFileDataDownload.do',
                     params={'publicDataPk': '15083315', 'publicDataDetailPk': u, 'fileDetailSn': '1'})
            if r2 is None:
                continue
            say('sel', u, r2.status_code, r2.text[:600])
            files += re.findall(r'FILE_\d+', r2.text)
        for f in sorted(set(files))[:3]:
            r3 = get('https://www.data.go.kr/cmm/cmm/fileDownload.do', params={'atchFileId': f, 'fileDetailSn': '1', 'insertDataPrcus': 'N'})
            if r3 is None:
                continue
            say('down', f, r3.status_code, r3.headers.get('Content-Type'), r3.headers.get('Content-Disposition'), len(r3.content))
            if r3.status_code == 200 and 1000 < len(r3.content) < 80_000_000:
                open('probe/datago_%s.bin' % f, 'wb').write(r3.content)
                head = r3.content[:1500]
                for enc in ('utf-8-sig', 'cp949'):
                    try:
                        say('head', enc, head.decode(enc, 'ignore')[:900])
                        break
                    except Exception as e:  # noqa
                        say('dec', enc, repr(e))
except Exception as e:  # noqa
    say('DATAGO FAIL', repr(e))

open('probe/log.txt', 'w', encoding='utf-8').write('\n'.join(log))
