# 리뷰 수집 점검용 (261130): 네이버 방문자 목록을 넘길 때 무슨 일이 생기는지 기록
#   python scripts/review_debug.py 11765069 11765126 ...
import sys, json, re, os
sys.path.insert(0, "scripts")
import review_collect as rc
from playwright.sync_api import sync_playwright

CANDS = """() => [...document.querySelectorAll('a,button,span,div')].filter(e => e.children.length <= 2 && /더보기/.test(e.innerText || '') && (e.innerText||'').length < 30 && e.offsetParent !== null)
  .map(e => ({tag: e.tagName, txt: (e.innerText||'').trim(), cls: (e.className||'').toString().slice(0,60), top: Math.round(e.getBoundingClientRect().top + window.scrollY), role: e.getAttribute('role')}))"""

os.makedirs("debug", exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(user_agent=rc.MOBILE_UA, locale="ko-KR")
    for nv in sys.argv[1:]:
        bag, gq = {}, []
        def walk(o):
            if isinstance(o, dict):
                if "visited" in o and "created" in o and o.get("id"):
                    bag[o["id"]] = (rc._md_to_date(o["created"]), o.get("visited"), o.get("created"))
                for x in o.values(): walk(x)
            elif isinstance(o, list):
                for x in o: walk(x)
        def on_resp(r):
            if "graphql" in r.url:
                try:
                    j = r.json(); walk(j); gq.append(len(json.dumps(j)))
                except Exception as e:
                    gq.append("err " + str(e)[:60])
        pg.on("response", on_resp)
        pg.goto(f"https://m.place.naver.com/place/{nv}/review/visitor?reviewSort=recent", wait_until="domcontentloaded", timeout=30000)
        pg.wait_for_timeout(3000)
        try:
            walk(json.loads(pg.evaluate("() => JSON.stringify(window.__APOLLO_STATE__ || {})")))
        except Exception:
            pass
        log = []
        for i in range(12):
            ds = sorted(v[0] for v in bag.values() if v[0])
            c = pg.evaluate(CANDS)
            log.append({"step": i, "n": len(bag), "min": ds[0] if ds else None, "max": ds[-1] if ds else None,
                        "cands": c[-6:], "graphql": gq[-3:]})
            ok = pg.evaluate(rc.CLICK_MORE)
            log[-1]["clicked"] = ok
            pg.wait_for_timeout(2500)
        pg.screenshot(path=f"debug/{nv}.png", full_page=False)
        body = pg.inner_text("body")
        out = {"nv": nv, "url": pg.url, "log": log, "sample": list(bag.values())[:15],
               "body_head": body[:1500], "body_tail": body[-1500:]}
        json.dump(out, open(f"debug/{nv}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(json.dumps({"nv": nv, "steps": [(l["n"], l["min"], l["clicked"]) for l in log]}, ensure_ascii=False))
        pg.remove_listener("response", on_resp)
    b.close()
