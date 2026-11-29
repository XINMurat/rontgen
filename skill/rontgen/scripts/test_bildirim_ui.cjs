// Pure code test: DOM-shaped fixture, no browser, network or UI automation.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Node {
 constructor(tag,text=''){this.tag=tag;this.children=[];this.textContent=text;this.listeners={};this.value='';}
 append(n){this.children.push(n)} replaceChildren(...n){this.children=n} setAttribute(k,v){this[k]=v}
 addEventListener(k,fn){this.listeners[k]=fn}
 querySelector(q){return all(this).find(n=>n.tag===q)}
}
function all(n){return [n,...n.children.flatMap(all)]}
function text(n){return [n.textContent,...n.children.map(text)].join(' ')}
const data=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const root=new Node('div'),section=new Node('section');section.append(new Node('h2'));section.append(root);
const doc={documentElement:{lang:'tr'},createElement:t=>new Node(t),getElementById:id=>({'declaration-data':{textContent:JSON.stringify(data)},'declaration-app':root,declarations:section}[id])};
let observer;class MutationObserver {constructor(fn){observer=fn}observe(){}}
vm.runInNewContext(fs.readFileSync(__dirname+'/../assets/bildirim.js','utf8'),{document:doc,MutationObserver,Map,JSON});
function choose(name){const select=all(root).filter(n=>n.tag==='select')[0];select.value=name;select.listeners.change()}
assert(text(root).includes('Riemann hipotezi sonucunu'));assert.equal(all(root).filter(n=>n.role==='listitem').length,1);
choose('UpperTheory.TP.tLift_holds_k');assert(text(root).includes('Araç paketini'));assert.equal(all(root).filter(n=>n.role==='listitem').length,4);
choose('UpperTheory.GalStar.RecNotion._proof_1');assert(text(root).includes('torsiyonsuzluğunu'));assert(text(root).includes('Kaynak satırı eşleştirilemedi'));
const filter=all(root).filter(n=>n.tag==='select')[1];filter.value='type';filter.listeners.change();assert.equal(all(root).filter(n=>n.role==='listitem').length,12);
const unknown=all(root).find(n=>n.tag==='button'&&n.textContent.startsWith('Module.IsTorsionFree'));unknown.onclick();assert(text(root).includes('Bu hedef henüz sorgulanmadı'));
doc.documentElement.lang='en';observer();assert(text(root).includes('This target has not been queried'));
choose('riemannHypothesis');assert(text(root).includes('Presents the Riemann hypothesis'));
const input=all(root).find(n=>n.tag==='input');input.value='tLift_holds';input.listeners.input();assert.equal(all(root).filter(n=>n.tag==='select')[0].children.length,1);
console.log('PASS: three sample cards, typed edge counts, unqueried target, language change, search (code fixture; no browser rendering).');
