"""닷컴 비교가이드 매일 갱신 (261207)
- data/lge_dotcom.json(매일 새벽 랭킹 수집: 순위·판매가·최대혜택가·월 구독료)로 data/guide.json의 순위·금액만 바꿈
- 매장 추천 모델·후보·차이·케어·같이 쓰면 좋은 제품은 그대로 둠(판촉이 바뀌면 Claude 대화에서 guide_build.py로 다시 만듦)
- 처음 보는 닷컴 모델: 매장에 같은 모델이 있으면 '같은 모델', 없으면 같은 분류·가까운 용량의 기존 모델 추천을 빌려 씀
  + 그 모델 스펙만 상품 페이지에서 한 번 읽음(최대 40개)
"""
import json, re, os, sys, time, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
G = json.load(open(ROOT / 'data' / 'guide.json', encoding='utf-8'))
D = json.load(open(ROOT / 'data' / 'lge_dotcom.json', encoding='utf-8'))
DROP = re.compile(r'품명 및 모델명|판매자|제조자|수입자|^모델명$|정격전압|인증|KC|품질보증|A/S 책임자|전화번호')
num = lambda s: float((re.findall(r'[\d.]+', str(s or '').replace(',', '')) or ['0'])[0] or 0)

old = {}
for c in G['cats']:
    for md in ('buy', 'sub'):
        for L in c[md].values():
            for x in L:
                old.setdefault(x['m'], x)
gcat = {c['key']: c for c in G['cats']}
new_models = []
for dc in D['cats']:
    c = gcat.get(dc['key'])
    if not c: continue        # 컨버터블 패키지 등 뺀 품목
    store = {m for m, _ in c.get('all') or []}
    pool = [old[x['m']] for md in ('buy', 'sub') for L in c[md].values() for x in L if x['m'] in old]
    c['groups'] = dc['groups']
    for md in ('buy', 'sub'):
        c[md] = {}
        for g, L in dc[md].items():
            rows = []
            for y in L:
                base = {k: y.get(k, '') for k in ('m', 'n', 'sz', 'gr', 'rel', 'img', 'url', 'r')} | {'only': bool(y.get('only'))}
                o = old.get(y['m'])
                if o:
                    base |= {k: o[k] for k in ('st', 'same', 'alts', 'pos', 'neg')}
                elif y['m'] in store:
                    base |= {'st': y['m'], 'same': True, 'alts': [[y['m'], 0]], 'pos': [], 'neg': []}
                else:
                    near = sorted((p for p in pool if p.get('st') and not p.get('same')), key=lambda p: (p.get('gr') != y.get('gr'), abs(num(p['sz']) - num(y.get('sz')))))
                    base |= {'st': near[0]['st'], 'alts': near[0]['alts'], 'same': False, 'pos': [], 'neg': []} if near else {'st': '', 'same': False, 'alts': [], 'pos': [], 'neg': []}
                    new_models.append((y['m'], y.get('url', '')))
                rows.append(base)
            c[md][g] = rows
# 처음 보는 모델 스펙만 읽기
need = [(m, u) for m, u in dict(new_models).items() if m not in G['sp'] and u][:40]
if need:
    try:
        from lge_collect import page_specs
        for m, u in need:
            try:
                s, _, _ = page_specs(u)
                G['sp'][m] = {k: v for k, v in s.items() if v and len(v) <= 80 and not DROP.search(k)}
            except Exception as e:
                print('스펙 못 읽음', m, e)
            time.sleep(0.6)
    except Exception as e:
        print('스펙 읽기 건너뜀', e)
# 닷컴 금액(판매가·최대혜택가·월 구독료 6년)
DP = {}
for c in D['cats']:
    for md in ('buy', 'sub'):
        for L in c[md].values():
            for y in L:
                e = DP.setdefault(y['m'], [0, 0, 0])
                if md == 'buy':
                    e[0] = e[0] or int(y.get('price') or 0); e[1] = e[1] or int(y.get('max') or 0)
                else:
                    e[2] = e[2] or int(y.get('price') or 0)
G['dp'] = {m: v for m, v in DP.items() if any(v)}
G['dpu'] = D.get('updated', '')
G['updated'] = D.get('updated', G.get('updated'))
json.dump(G, open(ROOT / 'data' / 'guide.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('비교가이드 갱신', G['updated'], '· 새 모델', len(set(m for m, _ in new_models)), '· 스펙 읽음', len(need))
