# 매장 모델 구독 상세의 '케어 방문 주기' 표·유의사항·옵션(케어 주기·케어 유형) 수집 → data/care_cycle_raw.json
# 사용: python scripts/care_cycle.py [모델,모델...]  (없으면 data/guide_care.json 의 모든 모델)
import json, os, sys, time
from playwright.sync_api import sync_playwright
B = os.path.join(os.path.dirname(__file__), '..')
G = json.load(open(os.path.join(B, 'data/guide_care.json'), encoding='utf-8'))
want = sys.argv[1].split(',') if len(sys.argv) > 1 and sys.argv[1] else [m for m, v in G.items() if v.get('items')]
JS = r'''() => {
 const T = e => (e ? (e.textContent || '').replace(/\s+/g, ' ').trim() : '');
 const out = {opts: {}, notes: [], panels: [], heads: []};
 for (const lab of ['계약 기간', '케어 주기', '케어 유형']) {
   const el = [...document.querySelectorAll('div,span,strong,dt,p')].find(e => e.children.length === 0 && T(e) === lab);
   if (!el) continue;
   let box = el.parentElement; for (let i = 0; i < 3 && box && !box.querySelector('li'); i++) box = box.parentElement;
   out.opts[lab] = box ? [...box.querySelectorAll('li')].map(T) : [];
 }
 document.querySelectorAll('h2').forEach(h => { if (/케어서비스를 확인해보세요/.test(T(h))) out.heads.push(T(h)); });
 document.querySelectorAll('h3').forEach(h => { if (/꼭 확인하세요/.test(T(h))) { const p = h.parentElement; p.querySelectorAll('li').forEach(li => out.notes.push(T(li))); } });
 document.querySelectorAll('table').forEach(t => {
   if (!/방문|개월|주기|년/.test(T(t))) return;
   const tp = t.closest('[role=tabpanel]') || t.parentElement;
   let tab = ''; if (tp && tp.id) { const b = document.querySelector('[aria-controls="' + tp.id + '"]'); tab = T(b); }
   const h3 = tp ? tp.querySelector('h3,h4') : null;
   const rows = [...t.querySelectorAll('tr')].map(r => [...r.children].map(c => {
     const s = c.querySelector('strong'); const lis = [...c.querySelectorAll('li')].map(T);
     return {t: T(c), s: T(s), li: lis};
   }));
   let foot = []; let box = tp; for (let i = 0; i < 3 && box; i++) { const l = [...box.querySelectorAll('li')].filter(li => !li.closest('table')).map(T); if (l.length) { foot = l; break; } box = box.parentElement; }
   out.panels.push({tab, title: T(h3), rows, foot});
 });
 return out; }'''
res = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(viewport={'width': 1280, 'height': 1600}, locale='ko-KR')
    for i, m in enumerate(want):
        url = 'https://www.lge.co.kr' + G[m]['url']
        for att in range(2):
            try:
                pg.goto(url, wait_until='domcontentloaded', timeout=60000); pg.wait_for_timeout(3000)
                for _ in range(10): pg.mouse.wheel(0, 2500); pg.wait_for_timeout(250)
                for txt in ['전체 보기']:
                    for bt in pg.query_selector_all(f'button:has-text("{txt}")')[:4]:
                        try: bt.click(timeout=1500); pg.wait_for_timeout(300)
                        except Exception: pass
                d = pg.evaluate(JS); d['url'] = url
                res[m] = d; print(i, m, len(d['panels']), d['opts'].get('케어 주기'), flush=True); break
            except Exception as e:
                res[m] = {'url': url, 'error': str(e)[:150]}; print(i, m, 'ERR', str(e)[:80], flush=True); time.sleep(3)
    b.close()
import datetime
res['_at'] = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).strftime('%y.%m.%d')
json.dump(res, open(os.path.join(B, 'data/care_cycle_raw.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('완료', len(res) - 1, '오류', sum(1 for k, v in res.items() if k != '_at' and 'error' in v))
