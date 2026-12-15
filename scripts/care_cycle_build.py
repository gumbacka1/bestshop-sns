# data/care_cycle_raw.json → data/care_cycle.json (화면용: 케어 주기 선택지·유형별 방문 주기 표·유의사항)
import json, os, re, sys
B = os.path.join(os.path.dirname(__file__), '..')
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(B, 'data/care_cycle_raw.json')
R = json.load(open(src, encoding='utf-8'))
TAG = '서비스 유형별 제공되는 서비스가 다름'
def cl(s): return re.sub(r'\s+', ' ', (s or '').replace(TAG, ' ')).strip()
def items(c):
    L = [cl(x) for x in c.get('li') or []]
    L = [x for x in L if x and x != TAG]
    if L: return L
    t = cl(c.get('t'))
    return [] if t in ('', '내용 없음', '-') else [t]
def opt(L): return [re.sub(r'인기$', '', x).strip() for x in L or []]
def nk(s): return re.sub(r'\s+', '', s or '')
CYC = re.compile(r'^(\d+개월|방문없음|자가관리|회수관리)')
out = {}
for m, v in R.items():
    if m.startswith('_') or 'error' in v: continue
    tys = opt(v.get('opts', {}).get('케어 유형'))
    pns = []
    for p in v.get('panels', []):
        rows = p['rows']
        if not rows or not rows[0] or cl(rows[0][0]['t']) != '방문 주기': continue
        hdr = [cl(c['t']) for c in rows[0]]
        once = '1회만 제공' in hdr
        ny = sum(1 for h in hdr if re.match(r'\d+년차', h))
        title = cl(p.get('title')) or cl(p.get('tab'))
        ty = re.sub(r'\s*케어 방문 주기$', '', title)
        cyc = []; cur = None; end = []
        for r in rows[1:]:
            first = cl(r[0]['t'])
            if first == '계약 종료':
                end = [cl(c['t']) for c in r[1:]]; continue
            if CYC.match(first):
                cells = r[1:]
                o = ''
                if once and cells: o = ' / '.join(items(cells[0])); cells = cells[1:]
                reg = cells[0] if cells else {'t': ''}
                rh = cl(reg.get('s')) or ''
                ri = items(reg)
                if rh and ri and ri[0].startswith(rh): ri[0] = cl(ri[0][len(rh):])
                ri = [x for x in ri if x and x != rh]
                cur = {'c': first, 'o': o if o not in ('내용 없음',) else '', 'h': rh, 'i': ri, 'y': []}
                if len(cells) > 1:   # 연차 칸이 같은 줄에 있는 경우
                    cur['y'] = [items(c) for c in cells[1:]]
                cyc.append(cur); continue
            if cur is not None and not cur['y']:
                cur['y'] = [items(c) for c in r]
        if not cyc: continue
        pns.append({'t': ty, 'n': ny, 'r': cyc, 'f': [cl(x) for x in p.get('foot', []) if cl(x)]})
    notes = []
    for x in v.get('notes', []):
        x = cl(x)
        if not x.startswith('[') or '시험일시' in x or '시험결과' in x or 'Intertek' in x: continue
        if x not in notes: notes.append(x)
    out[m] = {'cy': opt(v.get('opts', {}).get('케어 주기')), 'ty': tys, 'p': pns, 'nt': notes}
import datetime
out['_at'] = R.get('_at') or (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).strftime('%y.%m.%d')
json.dump(out, open(os.path.join(B, 'data/care_cycle.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('모델', len(out), '방문 주기 표 있음', sum(1 for k, v in out.items() if k[0] != '_' and v['p']), '크기', os.path.getsize(os.path.join(B, 'data/care_cycle.json')))
