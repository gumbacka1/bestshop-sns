(()=>{
const dm=m=>String(m||'').replace(/\*+$/,'');
const SP={};const addSp=m=>{if(!m||SP[m])return;try{const q=specOf(m)||{};const o={};for(const k in q){const v=q[k];if(v==null||v==='')continue;const s=String(v).trim();if(!s||s.length>80)continue;if(/가격|원$|할인|혜택|구독료|요금/.test(k))continue;o[k]=s}SP[m]=o}catch(e){SP[m]={}}};
const MI={};const addMi=(m)=>{if(!m||MI[m])return;const x=mdOf(m)||{};MI[m]={m:x.m||dm(m),n:x.n||'',img:x.img||'',c:x.c||'',s:x.s||''}};
const CARE={};const addCare=m=>{if(!m||m in CARE)return;let it='',cv=null;try{const l=careLine(m);it=l&&l.it||''}catch(e){}try{cv=careOf(m)}catch(e){}
 CARE[m]={it,title:cv&&cv.title||'',items:cv&&cv.items?cv.items.slice(0,8):[],vid:cv&&cv.videos?cv.videos.slice(0,3).map(v=>({src:v.src,poster:v.poster||''})):[],url:cv&&cv.url||''}};
const out=[];const DF={};const BADROW=r=>/재고정리|단종|구모델/.test(r['구분']||'')||/진열 소진/.test(r['비고']||'');
for(const c of D.cats){const cc={key:c.key,name:c.name,groups:c.groups,buy:{},sub:{}};
 for(const mode of ['buy','sub']){S.mode=mode;const G=c[mode]||{};
  for(const g of c.groups){const L=G[g]||[];cc[mode][g]=L.map(x=>{
   let s=null;try{s=scen(c,x)}catch(e){}
   let f=null;try{f=storeFor(c,x.m)}catch(e){}
   let stm=s&&s.st?s.st['모델']:(f&&f.list&&f.list[0]?f.list[0]['모델']:'');
   const st=stm?(mdOf(stm)||{}).m||dm(stm):'';
   let D2={pos:[],neg:[]};try{D2=(s&&s.D&&(s.D.pos||s.D.neg))?s.D:diffs(c,x.m,stm)||D2}catch(e){}
   addSp(x.m);if(st){addSp(st);addMi(st);addCare(st)}addCare(x.m);
   const alts=[];const pushA=(r,rec)=>{if(!r||BADROW(r))return;const mm=(mdOf(r['모델'])||{}).m||dm(r['모델']);if(!mm||/\*/.test(mm)||alts.some(a=>a.m===mm))return;alts.push({m:mm,rec:!!(rec||r._rec)})};
   if(st)alts.push({m:st,rec:false});
   if(f){(f.rec||[]).forEach(r=>pushA(r,r._rec));(f.all||[]).forEach(r=>pushA(r,r._rec))}
   if(f&&st){const r0=(f.all||[]).concat(f.rec||[]).find(r=>((mdOf(r['모델'])||{}).m||dm(r['모델']))===st);if(r0&&alts[0])alts[0].rec=!!r0._rec}
   const AL=alts.slice(0,10);AL.forEach(a=>{if(st&&a.m===st)a.rec=a.rec||false;addSp(a.m);addMi(a.m);addCare(a.m);const k=x.m+'|'+a.m;if(a.m!==st&&!(k in DF)){try{const q=diffs(c,x.m,a.m)||{};DF[k]=[(q.pos||[]).slice(0,6).map(p=>typeof p==='string'?p:p.t),(q.neg||[]).slice(0,4).map(p=>typeof p==='string'?p:p.t)]}catch(e){DF[k]=[[],[]]}}});
   return {m:x.m,n:x.n,sz:x.sz||'',gr:x.gr||'',rel:x.rel||'',img:x.img||'',url:x.url||'',r:x.r,only:!!x.only,
     st, same:!!(f&&f.same), alts:AL, pos:(D2.pos||[]).slice(0,6), neg:(D2.neg||[]).slice(0,4), twin:!!D2.twin}
  })}
 }
 try{const seen=new Set();cc.all=(recCands(c)||[]).filter(r=>!BADROW(r)).map(r=>{const mm=(mdOf(r['모델'])||{}).m||dm(r['모델']);return [mm,r['구분']||'']}).filter(([mm])=>mm&&!/\*/.test(mm)&&!seen.has(mm)&&seen.add(mm));cc.all.forEach(([mm])=>{addSp(mm);addMi(mm);addCare(mm)})}catch(e){cc.all=[]}
 out.push(cc)}
// 같이 쓰면 좋은 제품
const ADDG=['얼음정수기','스탠바이미','로봇청소기','스타일러','식기세척기'];
const rows=prow().filter(r=>!/재고정리|단종|구모델/.test(r['구분'])&&!/진열 소진/.test(r['비고']||''));
const recAll=new Set([].concat(...Object.values((P&&P.rec)||{})).map(dm));
const adds=ADDG.map(g=>{const rs=rows.filter(r=>g==='얼음정수기'?(r.g==='정수기'&&/얼음/.test(((mdOf(r['모델'])||{}).n||'')+(r['구분']||'')+(r['비고']||''))):r.g===g);rs.sort((a,b)=>(recAll.has(dm(b['모델']))-recAll.has(dm(a['모델']))));
 const ms=[];for(const r of rs){const x=mdOf(r['모델']);const m=x&&x.m||dm(r['모델']);if(ms.includes(m)||/\*/.test(m))continue;ms.push(m);if(ms.length>=3)break}
 ms.forEach(m=>{addMi(m);addSp(m);addCare(m)});return {g,ms}});
return {updated:D.updated,cats:out,mi:MI,sp:SP,care:CARE,adds,df:DF};
})()
