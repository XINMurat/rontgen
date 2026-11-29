(() => {
const raw=document.getElementById('declaration-data');
// Without declaration data (a source-read route, no export) only the tabs below run.
const lang0=()=>document.documentElement.lang==='en'?'en':'tr',T0=(tr,en)=>lang0()==='tr'?tr:en;
if(raw){
const D=JSON.parse(raw.textContent), root=document.getElementById('declaration-app'), section=document.getElementById('declarations');
const rows=new Map(D.declarations.map(x=>[x.name,x]));let chosen='riemannHypothesis', filter='proof', search='';
if(!rows.has(chosen))chosen=D.declarations[0]?.name;
const lang=()=>document.documentElement.lang==='en'?'en':'tr';
const T=(tr,en)=>lang()==='tr'?tr:en;
const node=(tag,text,parent,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;if(parent)parent.append(n);return n;};
// Public pages map local links (see bildirim.py:href); an unmapped link shows as plain text.
function href(p){const L=D.public_links;if(!L||p.startsWith('#'))return p;if(L.map&&p in L.map)return L.map[p];for(const [pre,u] of Object.entries(L.prefix||{}))if(u&&p.startsWith(pre))return u+p.slice(pre.length);return null;}
function link(parent,text,path){const u=href(path);if(!u)return node('span',text,parent);const a=node('a',text,parent);a.href=u;return a;}
function go(name){chosen=name;render();}
function render(){
section.querySelector('h2').textContent=T('Lean bildirimlerini keşfet','Explore Lean declarations');root.replaceChildren();
const b=node('div',null,root,'decl-badges');
[D.declarations.length+T(' bildirim incelendi',' declarations queried'),D.coverage.source_matches+T(' kaynak eşleşmesi',' source matches'),D.frontier.length+T(' hedef henüz sorgulanmadı',' targets not yet queried')].forEach(t=>node('span',t,b));
node('p',T('Kaynak okuma kaydı: ','Recorded source reading: ')+D.coverage.source_read_lines_recorded+' / '+D.coverage.source_total_lines+T(' satır. Kayıt tarihi: ',' lines. Ledger date: ')+D.coverage.reading_ledger_date+T('. Export sorguları bu sayıya eklenmez.','. Export queries do not increase this count.'),root);
node('p',T('Çekirdek doğrulaması: yapılmadı · Taktik geçmişi: yok · Açıklamalar: yazar yorumu; ikinci okuyucu yok.','Kernel verification: not performed · Tactic history: unavailable · Explanations: author interpretation; no second reader.'),root);
const nav=node('p',null,root);node('span',' · ',nav);link(nav,T('Kavram sözlüğü','Glossary'),'lean-export/SOZLUK.md');node('span',' · ',nav);link(nav,T('Ortak veri','Shared data'),'lean-export/bildirimler.json');if(document.getElementById('math-transitions')){node('span',' · ',nav);link(nav,T('Matematiksel geçişler','Mathematical transitions'),'#math-transitions');}
const controls=node('div',null,root,'decl-controls'),ls=node('label',T('Bildirim ara','Search declarations'),controls),input=node('input',null,ls);input.type='search';input.value=search;
const lp=node('label',T('İncelenen bildirim','Queried declaration'),controls),select=node('select',null,lp);
function options(){select.replaceChildren();if(!rows.has(chosen)){const o=node('option',chosen+T(' · incelenmedi',' · not queried'),select);o.value=chosen;o.selected=true;}D.declarations.filter(x=>x.name.toLowerCase().includes(search.toLowerCase())).forEach(x=>{const o=node('option',x.name,select);o.value=x.name;o.selected=x.name===chosen;});}
options();input.addEventListener('input',()=>{search=input.value;options();});select.addEventListener('change',()=>go(select.value));
const lf=node('label',T('Bağlantı türü','Reference kind'),controls),sf=node('select',null,lf);
[['proof',T('İspatta kullandıkları','Used in its proof')],['type',T('İfadesinde geçenler','Named in its statement')],['both',T('Her ikisi','Both')]].forEach(([v,t])=>{const o=node('option',t,sf);o.value=v;o.selected=v===filter;});sf.addEventListener('change',()=>{filter=sf.value;render();});
node('p',T('İspatta kullandıkları: ispat gövdesinin başvurduğu bildirimler. İfadesinde geçenler: teoremin önermesindeki (tipindeki) adlar.','Used in its proof: declarations the proof body refers to. Named in its statement: names in the theorem\'s statement (its type).'),root,'muted');
const card=node('article',null,root,'decl-card');node('h3',chosen,card);const x=rows.get(chosen);
if(!x){node('p',T('Bu hedef henüz sorgulanmadı. Burada bağlantı gösterilmemesi bağımlılığı olmadığı anlamına gelmez.','This target has not been queried. No displayed outgoing edges does not mean it has no dependencies.'),card);const back=node('button',T('Ana teoreme dön','Return to main theorem'),card);back.onclick=()=>go(D.declarations[0].name);}
else{
const e=x.explanation;node('p',e.summary[lang()],card,'decl-summary');
const oq=node('p',null,card);node('b',T('Açık soru: ','Open question: '),oq);node('span',e.open_question[lang()],oq);
const m=x.source_mapping;
if(m.path){const p=node('p',null,card);link(p,m.path+':'+m.line,'../lean/'+m.path);node('span',T(' · ad düzeyinde eşleşme',' · matched by name'),p);}
else node('p',T('Kaynak satırı eşleştirilemedi. Dayanak export bildirimi.','Source location not established. Evidence is the export declaration.'),card);
const more=node('details',null,card);node('summary',T('Ayrıntı: girdiler, sonuç, rol','Detail: inputs, result, role'),more);const dl=node('dl',null,more);
[[T('Varsayımlar ve girdiler (özet)','Assumptions and inputs (summary)'),e.inputs],[T('Sonuç (özet)','Result (summary)'),e.output],[T('Zincirdeki rolü (yazar yorumu)','Role in the chain (author reading)'),e.role[lang()]],[T('İkinci okuyucu','Second reader'),T('Yapılmadı','Not performed')]].forEach(([a,b])=>{if(b){node('dt',a,dl);node('dd',b,dl);}});
if(m.path)node('p',T('Ad/namespace eşleşmesi; anlamsal eşdeğerlik bağımsız kontrol edilmedi.','Name/namespace match; semantic equivalence not independently checked.'),more);
const det=node('details',null,card);node('summary',T('Kaynak, ham referanslar ve izlenebilirlik','Source, raw references and provenance'),det);
if(x.source_excerpt)node('pre',x.source_excerpt,det);
node('pre',JSON.stringify({evidence:x.evidence,source_mapping:m,type_dependencies:x.type_dependencies,proof_dependencies:x.proof_dependencies},null,2),det);
if(chosen.includes('_proof_1')){link(det,T('Tam tip ağacı','Full type tree'),'lean-export/generated-proof-type.json');}
node('h4',T('Buradan sonra okunacak girdiler','Inputs to read next'),card);
// No recorded next reading: fall back to the queried declarations its proof body uses, and say so.
const next=x.next_reading.length?x.next_reading:x.proof_dependencies.filter(n=>rows.has(n));
if(!x.next_reading.length&&next.length)node('p',T('Kayıtlı öneri yok; ispat gövdesinin kullandığı incelenmiş bildirimler:','No recorded suggestion; queried declarations its proof body uses:'),card,'muted');
if(!next.length)node('p',T('Bu bildirim için sonraki girdi kaydedilmedi.','No next input recorded for this declaration.'),card,'muted');
next.forEach(n=>{const p=node('p',null,card),a=node('button',n,p);a.onclick=()=>go(n);});
}
node('h3',T('Doğrudan bağımlılık görünümü','Direct dependency view'),root);
node('p',T('Ok yönü: seçili bildirim → kullandığı bildirim. Sayılar sabit referanslarını sayar; matematiksel adım sayısı değildir. Kesik çerçeve: henüz sorgulanmadı.','Arrow direction: selected declaration → declaration it uses. Counts refer to constants, not mathematical steps. Dashed border: not yet queried.'),root);
const graph=node('div',null,root,'decl-graph');graph.setAttribute('role','list');graph.setAttribute('aria-label',T('Tip ve gövde bağlantıları','Type and body references'));
const edges=D.edges.filter(e=>e.from===chosen&&(filter==='both'||e.kind===filter));
node('p',edges.length+T(' görünür bağlantı',' visible references'),root);
for(const e of edges){const line=node('div',null,graph,'decl-edge');line.setAttribute('role','listitem');node('span',(e.kind==='type'?T('İfade','Statement'):T('İspat','Proof'))+' →',line);const b=node('button',e.to+(rows.has(e.to)?'':T(' · incelenmedi',' · not queried')),line,rows.has(e.to)?'':'decl-unread');b.onclick=()=>go(e.to);}
const inc=D.edges.filter(e=>e.to===chosen&&(filter==='both'||e.kind===filter));const parents=node('details',null,root);node('summary',T('İncelenen hangi bildirimler bunu kullanıyor?','Which queried declarations use this?'),parents);inc.forEach(e=>{const p=node('p',null,parents),b=node('button',e.from+' ['+e.kind+']',p);b.onclick=()=>go(e.from);});
const provenance=node('details',null,root);node('summary',T('Sürüm ve doğrulama sınırları','Versions and verification limits'),provenance);node('pre',JSON.stringify({updated:D.updated,source_commit:D.source_commit,export:D.export,verification:D.verification},null,2),provenance);
}
new MutationObserver(render).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});render();
}
// Three tabs: route, declarations, charts and structure. Without script every section stays visible.
if(document.querySelectorAll&&document.getElementById('start')){
 const main=document.getElementById('start').parentElement,all=[...main.children].filter(n=>n.tagName==='SECTION');
 const hasDecl=!!document.getElementById('declarations');
 const groups={route:['start','math-transitions'],decl:['declarations']};
 const tabOf=s=>groups.route.includes(s.id)?'route':groups.decl.includes(s.id)?'decl':'map';
 const bar=document.createElement('nav');bar.className='pano-tabs';bar.setAttribute('role','tablist');
 const names={route:['Okuma rotası','Reading route'],decl:['Bildirimler','Declarations'],map:['Grafikler ve yapı','Charts and structure']};
 const buttons={};let cur='route';
 const ts=document.getElementById('trust-sec');const emptyTrust=ts&&ts.hidden;
 const show=t=>{cur=t;all.forEach(s=>{s.hidden=tabOf(s)!==t||(s===ts&&emptyTrust);});Object.entries(buttons).forEach(([k,b])=>b.setAttribute('aria-selected',String(k===t)));};
 const label=()=>Object.entries(buttons).forEach(([k,b])=>b.textContent=T0(...names[k]));
 Object.keys(names).filter(k=>k!=='decl'||hasDecl).forEach(k=>{const b=document.createElement('button');b.type='button';b.setAttribute('role','tab');b.onclick=()=>show(k);buttons[k]=b;bar.append(b);});
 main.insertBefore(bar,all[0]);label();show('route');
 new MutationObserver(label).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
 // A link to an anchor in another tab opens that tab first.
 const reveal=()=>{const id=decodeURIComponent(location.hash.slice(1));const el=id&&document.getElementById(id);if(!el)return;const s=el.closest('section');if(s&&s.parentElement===main&&tabOf(s)!==cur)show(tabOf(s));if(el.tagName==='DETAILS')el.open=true;el.scrollIntoView();};
 window.addEventListener('hashchange',reveal);reveal();
}
})();
