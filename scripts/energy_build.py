# 에너지공단 효율등급 신고제품 목록(scripts/energy_collect.py 로 받은 list_*.tsv) → 전기요금 계산기용 자료
#   python scripts/energy_build.py <raw 폴더> <data 폴더>
# 만드는 파일: energy_ref.json(연도·용량대별 라벨 값, LG 현행 모델), energy_models.json(모델명 찾기용)
import sys, re, json, statistics as st, datetime

RAW, OUT = sys.argv[1], sys.argv[2]


def tsv(n):
    L = [x.split('\t') for x in open('%s/list_%d.tsv' % (RAW, n), encoding='utf-8').read().split('\n') if x]
    return [dict(zip(L[0], r)) for r in L[1:]]


def num(s):
    try:
        return float(str(s).replace(',', '').replace('kg', '').strip())
    except Exception:
        return None


def pick(d, q):
    for k in d:
        if q in k.replace(' ', ''):
            return d[k]
    return None


def key(m):
    return (m or '').upper().replace(' ', '')


CATS = {
    'fr': dict(name='냉장고', unit='kWh/월', lists=[(123, 1.6), (148, 1.6), (252, 1.0)], val='월간소비', cap='용량', capu='L',
               bands=[(0, 200, '200L 미만'), (200, 400, '200~399L'), (400, 600, '400~599L'), (600, 750, '600~749L'), (750, 850, '750~849L'), (850, 3000, '850L 이상')]),
    'kc': dict(name='김치냉장고', unit='kWh/월', lists=[(132, 1.3), (241, 1.0)], val='월간소비', cap='유효내용적', capu='L',
               bands=[(0, 150, '150L 미만'), (150, 250, '150~249L'), (250, 350, '250~349L'), (350, 450, '350~449L'), (450, 3000, '450L 이상')]),
    'dw': dict(name='드럼세탁기', unit='Wh/회', cyc=210, lists=[(118, 1.0), (240, 1.0), (299, 1.0)], val='1회세탁', cap='표준세탁용량', capu='kg',
               bands=[(0, 10, '9kg 이하'), (10, 14, '10~13kg'), (14, 18, '14~17kg'), (18, 22, '18~21kg'), (22, 99, '22kg 이상')]),
    'tw': dict(name='통돌이세탁기', unit='Wh/회', cyc=210, lists=[(103, 1.0), (239, 1.0), (298, 1.0)], val='1회세탁', cap='표준세탁용량', capu='kg',
               bands=[(0, 10, '9kg 이하'), (10, 14, '10~13kg'), (14, 17, '14~16kg'), (17, 21, '17~20kg'), (21, 99, '21kg 이상')]),
    'dr': dict(name='건조기', unit='Wh/회', cyc=160, lists=[(306, 1.0)], val='1회건조', cap='표준건조용량', capu='kg',
               bands=[(0, 9, '8kg 이하'), (9, 12, '9~11kg'), (12, 17, '12~16kg'), (17, 99, '17kg 이상')]),
    # 에어컨: 현재 기준 목록(260, 2018년 8월~)만. 값 = 라벨의 냉방기간 월간소비전력량(1:1 기준), 용량 = 정격 냉방능력(W)
    # 실외기 모델명이 비어 있는 행은 창문형 같은 일체형이라 연도표에서는 빼고 모델명 찾기에만 둠
    'ac': dict(name='에어컨', unit='kWh/월', lists=[(260, 1.0)], val='(1:1기준)', cap='정격냉방능력', capu='W',
               stat_ok=lambda d: (pick(d, '실외기모델명') or '').strip() not in ('', '-'),
               bands=[(0, 2900, '6~7평'), (2900, 4500, '8~11평'), (4500, 6600, '13~16평'), (6600, 7600, '17~19평'), (7600, 9500, '20~25평')]),
}
CONV = {'fr': True, 'kc': True}   # 옛 목록 값을 현재 기준으로 환산(같은 모델이 두 목록에 있는 경우로 배수 확인)


def q(a, p):
    a = sorted(a)
    if len(a) == 1:
        return a[0]
    i = (len(a) - 1) * p
    lo = int(i)
    hi = min(lo + 1, len(a) - 1)
    return a[lo] + (a[hi] - a[lo]) * (i - lo)


ref = {'updated': datetime.date.today().isoformat(), 'source': '한국에너지공단 효율등급 신고제품 목록 (eep.energy.or.kr)', 'cats': {}}
models = {}
for c, cf in CATS.items():
    recs = []            # (list, model, year, cap, val, grade, lg, conv)
    per_list = {}
    for n, k in cf['lists']:
        seen = {}
        for d in tsv(n):
            m = key(pick(d, '모델명'))
            v = num(pick(d, cf['val']))
            cp = num(pick(d, cf['cap']))
            dt = pick(d, '완료일') or ''
            y = int(dt[:4]) if re.match(r'\d{4}-', dt) else None
            if y is None and re.match(r'\d{9}', d.get('no', '')):
                y = 2000 + int(d['no'][3:5])
            if not (m and v and cp and y) or v <= 0:
                continue
            g = (pick(d, '효율등급') or '').strip()
            lg = 1 if 'LG' in (pick(d, '업체명') or '') else 0
            seen[m] = (n, m, y, cp, round(v * k, 2), g, lg, 1 if k != 1.0 else 0, v, 0 if (cf.get('stat_ok') and not cf['stat_ok'](d)) else 1)
        per_list[n] = seen
        recs += list(seen.values())
    # 환산 배수 확인: 옛 목록과 현재 목록에 같이 있는 모델의 값 비율
    check = []
    cur = per_list[cf['lists'][-1][0]]
    for n, k in cf['lists'][:-1]:
        r = [cur[m][8] / x[8] for m, x in per_list[n].items() if m in cur and x[8] > 0]
        if r:
            check.append({'list': n, 'both': len(r), 'median': round(st.median(r), 3), 'exact': sum(1 for x in r if abs(x - k) < 0.01) if k != 1.0 else None,
                          'p25': round(q(r, .25), 3), 'p75': round(q(r, .75), 3), 'used': k})
    if CONV.get(c):
        best = {}
        for r in recs:               # 같은 모델은 현재 목록 값을 씀(뒤 목록이 덮어씀)
            best[r[1]] = r
        stat = list(best.values())
    else:
        stat = [r for r in recs if r[9]]   # 세탁기는 기준이 달라 목록별 값을 그대로 둠
    ys = sorted({r[2] for r in stat})
    table = {}
    for y in range(ys[0], ys[-1] + 1):
        row = []
        for lo, hi, lab in cf['bands']:
            a = [r[4] for r in stat if r[2] in (y - 1, y) and lo <= r[3] < hi]
            row.append([len(a), round(st.median(a), 1), round(q(a, .25), 1), round(q(a, .75), 1)] if len(a) >= 3 else None)
        if any(row):
            table[str(y)] = row
    lgcur = {}
    for m, r in cur.items():
        if r[6] and r[2] >= 2022:
            lgcur[m] = [r[3], r[8], r[5], r[2]]
    ref['cats'][c] = {'name': cf['name'], 'unit': cf['unit'], 'cyc': cf.get('cyc'), 'capu': cf['capu'], 'bands': [b[2] for b in cf['bands']],
                      'years': table, 'n': {str(n): len(v) for n, v in per_list.items()}, 'check': check, 'lg': lgcur if c in ('dw', 'tw', 'dr', 'ac') else {}}
    look = {}
    for r in recs:                   # 모델명 찾기: 뒤 목록(현재 기준)이 덮어씀
        look[r[1]] = [r[1], r[2], r[3], r[4], r[5], r[7]]
    models[c] = sorted(look.values())
    print(c, cf['name'], 'records', len(recs), 'stat', len(stat), 'lookup', len(look), 'lg', len(lgcur), 'check', check)

json.dump(ref, open(OUT + '/energy_ref.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump({'updated': ref['updated'], 'cols': ['모델명', '신고연도', '용량', '값(현재 기준)', '등급', '환산여부'], 'm': models},
          open(OUT + '/energy_models.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
