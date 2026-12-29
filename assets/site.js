const FR=document.documentElement.lang==="fr";
const NAME=FR?{published:"Résultats publiés (gpt-5-mini)",paper:"Consigne de l'article, modèle actuel",exhaustive_1000:"Chaque relation, 1\u00a0000 mots",exhaustive_free:"Chaque relation, sans limite"}:{published:"Published run (gpt-5-mini)",paper:"Paper's prompt, current model",exhaustive_1000:"Every relation, 1,000 words",exhaustive_free:"Every relation, no limit"};
const T=FR?{x:"Nœuds du graphe source",nodes:"nœuds",cond:"Condition",themes:"Thèmes",N:"Nœuds",none:"non testé",theme:s=>s+(s>1?" thèmes":" thème"),a1:"Part des relations sources retrouvées selon la taille du graphe, quatre thèmes. Valeurs dans le tableau ci-dessous.",a2:"Part de la carte de référence retrouvée selon la taille du graphe. Valeurs dans le tableau ci-dessous."}
:{x:"Nodes in the source graph",nodes:"nodes",cond:"Condition",themes:"Themes",N:"Nodes",none:"not run",theme:s=>s+(s>1?" themes":" theme"),a1:"Share of source relations found again by graph size, four themes. Values in the table below.",a2:"Reference graph recovered by graph size. Values in the table below."};
const C=Object.keys(NAME),pct=(v,d=0)=>FR?(100*v).toFixed(d).replace(".",",")+"\u00a0%":(100*v).toFixed(d)+"%",$=id=>document.getElementById(id);
$("legend").innerHTML=C.map(c=>`<span style="--c:var(--${c})">${NAME[c]}</span>`).join("");
const rows=(c,s)=>D[c].filter(r=>r.s===s).sort((a,b)=>a.N-b.N);
function chart(el,o){
  const W=o.w,H=o.h,m={l:44,r:14,t:o.title?30:12,b:44},xs=[...new Set(o.series.flatMap(c=>rows(c,o.s).map(r=>r.N)))].sort((a,b)=>a-b);
  const lx=Math.log2(xs[0]),hx=Math.log2(xs.at(-1)),X=n=>m.l+(Math.log2(n)-lx)/(hx-lx)*(W-m.l-m.r),Y=v=>H-m.b-v/o.max*(H-m.t-m.b);
  let g="";
  for(const v of o.ticks)g+=`<line x1="${m.l}" x2="${W-m.r}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="${m.l-8}" y="${Y(v)+4}" text-anchor="end">${pct(v)}</text>`;
  for(const n of xs)g+=`<text x="${X(n)}" y="${H-m.b+20}" text-anchor="middle">${n}</text>`;
  g+=`<text x="${(m.l+W-m.r)/2}" y="${H-4}" text-anchor="middle">${T.x}</text>`;
  if(o.title)g+=`<text class="t" x="${m.l}" y="16">${o.title}</text>`;
  g+=`<line class="x" y1="${m.t}" y2="${H-m.b}" stroke="var(--ink2)" visibility="hidden"/>`;
  for(const c of o.series){const r=rows(c,o.s);
    if(o.range)for(const p of r)g+=`<line x1="${X(p.N)}" x2="${X(p.N)}" y1="${Y(p.lo)}" y2="${Y(p.hi)}" stroke="var(--${c})" stroke-width="1.5" opacity=".6"/>`;
    g+=`<polyline fill="none" stroke="var(--${c})" stroke-width="2" stroke-linejoin="round" points="${r.map(p=>X(p.N)+","+Y(p[o.v])).join(" ")}"/>`;
    for(const p of r)g+=`<circle cx="${X(p.N)}" cy="${Y(p[o.v])}" r="4.5" fill="var(--${c})" stroke="var(--bg)" stroke-width="2"/>`}
  el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${o.label}">${g}</svg><div class="tip" hidden></div>`;
  const svg=el.firstChild,tip=el.lastChild,line=svg.querySelector(".x");
  svg.onpointermove=e=>{const b=svg.getBoundingClientRect(),px=(e.clientX-b.left)/b.width*W;
    const n=xs.reduce((a,c)=>Math.abs(X(c)-px)<Math.abs(X(a)-px)?c:a);
    line.setAttribute("x1",X(n));line.setAttribute("x2",X(n));line.setAttribute("visibility","visible");
    tip.innerHTML=`<strong>${n} ${T.nodes}</strong><br>`+o.series.map(c=>[c,rows(c,o.s).find(r=>r.N===n)]).filter(a=>a[1]).map(([c,r])=>`${NAME[c]}${FR?"\u00a0":""}: ${pct(r[o.v],1)}`).join("<br>");
    tip.hidden=false;const left=X(n)/W*b.width;tip.style.top="8px";
    tip.style.left=Math.max(0,Math.min(left+12+tip.offsetWidth>b.width?left-12-tip.offsetWidth:left+12,b.width-tip.offsetWidth))+"px"};
  svg.onpointerleave=()=>{tip.hidden=true;line.setAttribute("visibility","hidden")};
}
const small=innerWidth<560;
chart($("c1"),{s:4,v:"rec",series:C,max:1,ticks:[0,.25,.5,.75,1],w:small?400:820,h:small?300:380,label:T.a1});
for(const s of[1,2,3,4]){const d=document.createElement("div");d.className="chart";$("c2").append(d);
  chart(d,{s,v:"cov",range:true,series:["published","paper"],max:.2,ticks:[0,.05,.1,.15,.2],w:400,h:270,title:T.theme(s),label:T.theme(s)+". "+T.a2})}
const table=(head,body)=>`<table><thead><tr>${head.map(h=>`<th>${h}</th>`).join("")}</tr></thead><tbody>${body.map(r=>`<tr>${r.map(x=>`<td>${x}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
$("t1").innerHTML=table([T.cond,...rows("paper",4).map(r=>r.N+" "+T.nodes)],C.map(c=>[NAME[c],...rows(c,4).map(r=>pct(r.rec,1))]));
$("t2").innerHTML=table([T.themes,T.N,NAME.published,NAME.paper,NAME.exhaustive_free],[1,2,3,4].flatMap(s=>rows("paper",s).map(r=>{const f=c=>{const q=rows(c,s).find(x=>x.N===r.N);return q?pct(q.cov,1):T.none};return[s,r.N,f("published"),f("paper"),f("exhaustive_free")]})));
