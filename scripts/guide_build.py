"""닷컴 비교가이드 데이터 만들기 (금액 없음)
사용: python scripts/guide_build.py <추출 JSON> [기준 문구]
- 추출 JSON: 판촉이 들어간 닷컴 비교 판매 HTML(비공개)에서 scripts/guide_extract.js 로 뽑은 결과
  (매장 추천 모델·스펙 차이·스펙표만, 금액 없음)
- 케어 영상: data/care_videos.json (제품군|세부) 중 케어 서비스 영상만
- 결과: data/guide.json  ← 금액이 들어가면 실패하도록 마지막에 검사
"""
import json, re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
src = json.load(open(sys.argv[1], encoding='utf-8'))
basis = sys.argv[2] if len(sys.argv) > 2 else ''
cv = json.load(open(ROOT / 'data' / 'care_videos.json', encoding='utf-8'))
DROP = re.compile(r'품명 및 모델명|판매자|제조자|수입자|^모델명$|정격전압|인증|KC|품질보증|A/S 책임자|전화번호')

def care_vid(m):
    x = src['mi'].get(m)
    if not x: return None
    v = cv.get(x['c'] + '|' + x['s']) or next((cv[k] for k in cv if x['c'] and k.startswith(x['c'] + '|')), None)
    if not v: return None
    vs = [a for a in v.get('videos', []) if 'caresolution' in a['src'] or 'subscri' in (a.get('poster') or '')]
    return {'src': vs[0]['src'], 'poster': vs[0].get('poster', '')} if vs else None

cats = []
used = set()
SKIP = {'컨버터블 패키지'}   # 261207 사용자: 컨버터블 패키지는 빼기
for c in src['cats']:
    if c['name'] in SKIP: continue
    cc = {'key': c['key'], 'name': c['name'], 'groups': c['groups'], 'buy': {}, 'sub': {}, 'all': c.get('all') or []}
    used.update(m for m, _ in cc['all'])
    for md in ('buy', 'sub'):
        for g, L in c[md].items():
            rows = []
            for x in L:
                alts = [[a['m'], 1 if a.get('rec') else 0] for a in (x.get('alts') or [])]
                rows.append({k: x[k] for k in ('m', 'n', 'sz', 'gr', 'rel', 'img', 'url', 'r', 'only', 'st', 'same')} | {'alts': alts} |
                            {'pos': [p if isinstance(p, str) else p['t'] for p in x['pos']], 'neg': [p if isinstance(p, str) else p['t'] for p in x['neg']]})
                used.add(x['m']); used.add(x['st']); used.update(a[0] for a in alts)
            cc[md][g] = rows
    cats.append(cc)
adds = []
for a in src['adds']:
    ms = [m for m in a['ms'] if not m.startswith('M-')][:3]
    adds.append({'g': a['g'], 'ms': ms}); used.update(ms)
used.discard('')
care = {}
for m in used:
    c = src['care'].get(m) or {}
    items = []
    for t in (c.get('items') or []):
        t = t.strip()
        if t and t not in items and len(t) <= 20: items.append(t)
    care[m] = {'it': c.get('it', ''), 'items': items[:6], 'url': c.get('url', ''), 'vid': care_vid(m)}
# 모델 페이지에서 읽은 실제 케어서비스(있으면 우선): data/guide_care.json {모델: {url, tit, vid, poster, items:[[구분, 이름, 설명]]}}
CF = ROOT / 'data' / 'guide_care.json'
if CF.exists():
    real = json.load(open(CF, encoding='utf-8'))
    for m, r in real.items():
        if m in care and r.get('url'):
            care[m] = {'it': '', 'items': [], 'url': 'https://www.lge.co.kr' + r['url'], 'tit': r.get('tit', ''),
                       'svc': r.get('items') or [], 'vid': ({'src': r['vid'], 'poster': r.get('poster', '')} if r.get('vid') else None)}
sp = {m: {k: v for k, v in (src['sp'].get(m) or {}).items() if not DROP.search(k)} for m in used}
EXF = ROOT / 'data' / 'guide_spec_extra.json'   # 패키지 모델(워시콤보+미니워시 등) 스펙 보충
if EXF.exists():
    for m, e in json.load(open(EXF, encoding='utf-8')).items():
        if m.startswith('_') or m not in used: continue
        base = dict(sp.get(e['from'], {})) if e.get('from') else dict(sp.get(m, {}))
        if e.get('from') and not base:
            base = {k: v for k, v in (src['sp'].get(e['from']) or {}).items() if not DROP.search(k)}
        base.update(e.get('add') or {})
        sp[m] = base
REFURB = re.compile(r'^\s*\[[^\]]*등급제품\]\s*')   # 리퍼비시(-r1) 페이지 이름 앞말 빼기
mi = {m: {'n': REFURB.sub('', src['mi'][m]['n'] or ''), 'img': src['mi'][m]['img'], 'c': src['mi'][m]['c']} for m in used if m in src['mi']}
df = {k: v for k, v in (src.get('df') or {}).items() if k.split('|')[0] in used}
for m, c in care.items():
    if '/m/category/' in (c.get('url') or ''):
        c['url'] = ''   # 분류 목록 페이지는 모델과 안 맞아서 빼기
    if not c.get('svc'):
        c['gen'] = 1    # 제품군 공통 케어(모델별로 다를 수 있음)
out = {'updated': src['updated'], 'basis': basis, 'cats': cats, 'mi': mi, 'sp': sp, 'care': care, 'adds': adds, 'df': df}
txt = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
bad = re.findall(r'.{20}(?:\d[\d,]{2,}원|\d+만\s?원|"(?:price|orig|max|결제가|구독월)").{10}', txt)
if bad:
    sys.exit('금액이 들어가 있어요: ' + ' | '.join(bad[:5]))
(ROOT / 'data' / 'guide.json').write_text(txt, encoding='utf-8')
print('저장 data/guide.json', len(txt) // 1024, 'KB · 모델', len(used), '· 케어 영상', sum(1 for v in care.values() if v['vid']))
