"""Optional Lean declaration explorer, separate from import measurements."""
from pathlib import Path
from html import escape
import json

def validate(d):
    from dogrula import check, load_schema
    errors=check(d, load_schema('bildirimler'))
    if errors:raise ValueError('; '.join(errors))
    if d.get('schema_version')!=1:raise ValueError('Unsupported declaration schema')
    rows=d['declarations'];names=[r['name'] for r in rows]
    if len(names)!=len(set(names)):raise ValueError('Duplicate declaration')
    expected={(r['name'],n,k) for r in rows for k,key in [('type','type_dependencies'),('proof','proof_dependencies')] for n in r[key]}
    actual={(e['from'],e['to'],e['kind']) for e in d['edges']}
    if expected!=actual or len(actual)!=len(d['edges']):raise ValueError('Edges differ from observed references')
    if len(d['frontier'])!=len(set(d['frontier'])):raise ValueError('Duplicate frontier target')
    if set(d['frontier'])!={n for _,n,_ in expected}-set(names):raise ValueError('Frontier incomplete')
    if d['coverage']['queried_declarations']!=len(rows):raise ValueError('Count mismatch')
    if d['coverage']['source_matches']!=sum(bool(r['source_mapping'].get('path')) for r in rows):raise ValueError('Source match count mismatch')
    for r in rows:
        if r['explanation']['review']!='author-only':raise ValueError('Unsupported review status')
        if not isinstance(r['evidence']['type_expr_id'],int):raise ValueError('Missing expression evidence')
    return d


# Optional <docs>/lean-export/yayin-baglantilari.json: where each local link points when the
# page is published. {"map": {"local/path": "https://..." | null}, "prefix": {"../lean/": "https://.../"}}
# With the file, a mapped link takes its public address and an unmapped one is left out, so a
# published page never links to a file that only exists on the measuring machine. Without it,
# links stay relative to <docs>, as before.
_LINKS = None


def load_links(docs):
    p = Path(docs)/'lean-export/yayin-baglantilari.json' if docs else None
    if not p or not p.exists():
        return None
    d = json.loads(p.read_text(encoding='utf-8'))
    for k, v in list(d.get('map', {}).items()) + list(d.get('prefix', {}).items()):
        if v is not None and not str(v).startswith(('https://', '#', '/')):
            raise ValueError('Public link must be absolute https, site-rooted or an anchor: ' + k)
    return d


def href(local):
    """Public address of a local link, or None when it must not be shown."""
    if local.startswith('#') or _LINKS is None:
        return local
    m = _LINKS.get('map', {})
    if local in m:
        return m[local]
    for pre, url in _LINKS.get('prefix', {}).items():
        if url and local.startswith(pre):
            return url + local[len(pre):]
    return None


def a(local, inner):
    u = href(local)
    return '<a href="'+escape(u, quote=True)+'">'+inner+'</a>' if u else inner

def panel(docs, lang):
    if not docs:return ''
    p=Path(docs)/'lean-export/bildirimler.json'
    global _LINKS
    if not p.exists():
        # A source-read route without an export: route and cards only, no declaration explorer.
        t=transition_data(docs)
        if not t:return ''
        _LINKS=load_links(docs)
        return start_panel(None,t,docs)+transition_panel(docs,lang)
    d=validate(json.loads(p.read_text(encoding='utf-8')))
    _LINKS=load_links(docs)
    if _LINKS is not None:d=dict(d,public_links=_LINKS)
    assets=Path(__file__).resolve().parents[1]/'assets'
    safe=json.dumps(d,ensure_ascii=False).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
    heading='Lean bildirimlerini keşfet' if lang!='en' else 'Explore Lean declarations'
    key='en' if lang=='en' else 'tr'
    static=''.join('<details><summary>'+escape(r['name'])+'</summary><p>'
                   +escape(r['explanation']['summary'][key])+'</p></details>' for r in d['declarations'])
    decl=('<section id="declarations"><h2>'+heading+'</h2><div id="declaration-app">'+static+'</div>'
            f'<noscript>{len(d["declarations"])} bildirim / declarations; '
            f'{d["coverage"]["source_matches"]} kaynak eşleşmesi / source matches. '
            'See embedded verification metadata.</noscript></section>'
            '<script type="application/json" id="declaration-data">'+safe+'</script><style>'+(assets/'bildirim.css').read_text(encoding='utf-8')+'</style>')
    # Reader order: one question and one route first, the evidence explorer after it.
    return start_panel(d,transition_data(docs),docs)+transition_panel(docs,lang)+decl


def bi(x):
    return '<span class="transition-tr">'+escape(x['tr'])+'</span><span class="transition-en">'+escape(x['en'])+'</span>'


def one_or_bi(x):
    """A card field is one string (formulas and names, the same in both languages) or {'tr':..., 'en':...}."""
    return bi(x) if isinstance(x, dict) else escape(x)


def transition_data(docs):
    p=Path(docs)/'lean-export/gecisler.json'
    if not p.exists():return None
    d=json.loads(p.read_text(encoding='utf-8'))
    if d.get('schema_version')!=1:raise ValueError('Unsupported transition schema')
    return d


def route_of(t):
    """The main reading route, as gecisler.json names it; none if it names none."""
    if not t:return []
    ids={c['id'] for c in t['cards']}
    route=t.get('route') or []
    for r in route:
        if r not in ids:raise ValueError('Route names an unknown card: '+r)
    if len(route)!=len(set(route)):raise ValueError('Route repeats a card')
    return route


START_Q={'tr':'Soru: Lean kaynağına göre aritmetik bir sınır, L-fonksiyonlarının sıfırsızlığına nasıl dönüşüyor?',
         'en':'Question: according to the Lean source, how does an arithmetic bound become zero-freeness of L-functions?'}
LIMITS={'tr':'Sınırlar: çekirdek yeniden denetimi yok, taktik izi yok, açıklamalar yazar yorumu; hiçbir insan okuyucu henüz denemedi.',
        'en':"Limits: no kernel re-check, no tactic trace, explanations are the author's reading; no human reader has tried this yet."}


ROUTE_DOC='okuyucu-simulasyonu/yol-plani/OKUMA-YOLU.md'


def start_panel(d,t,docs=None):
    cards={c['id']:c for c in t['cards']} if t else {}
    route=route_of(t)
    h=['<section id="start"><h2>'+bi({'tr':'Buradan başlayın','en':'Start here'})+'</h2>',
       '<p class="start-q">'+bi((t or {}).get('question') or START_Q)+'</p>']
    if route:
        h.append('<ol class="route">')
        for i in route:h.append('<li><a href="#t-'+escape(i,quote=True)+'">'+bi(cards[i]['title'])+'</a></li>')
        h.append('</ol><p class="muted">'+bi({'tr':'Her adım tek bir geçişi anlatır ve kaynak dosyaya bağlıdır. '
                                                   'Ayrıntılı kartlar rotadan sonra gelir.',
                                             'en':'Each step explains one transition and links to its source file. Deeper cards follow the route.'})+'</p>')
    route_doc=(t or {}).get('route_doc') or ROUTE_DOC
    if docs and (Path(docs)/route_doc).exists():
        label={'tr':'Tek okuma yolu belgesi: önkoşullar, yedi adım, nesneler, örnekler, koşullar, açık sınırlar',
               'en':'Single reading-route document (Turkish): prerequisites, seven steps, objects, examples, '
                     'conditions, open limits'}
        label=(t or {}).get('route_doc_label') or label
        if href(route_doc):h.append('<p class="start-doc">'+a(route_doc,bi(label))+'</p>')
    strip=[]
    if d:
        c=d['coverage']
        strip=[(len(d['declarations']),{'tr':'bildirim sorgulandı','en':'declarations queried'}),
               (c['source_matches'],{'tr':'kaynağa eşlendi (ad düzeyinde)','en':'matched to source (by name)'}),
               (len(d['frontier']),{'tr':'hedef henüz sorgulanmadı','en':'targets not yet queried'})]
    if t:strip.append((len(t['cards']),{'tr':'geçiş kartı','en':'transition cards'}))
    h.append('<div class="start-strip">'+''.join('<span><b>'+str(n)+'</b> '+bi(l)+'</span>' for n,l in strip)+'</div>')
    h.append('<p class="muted">'+bi((t or {}).get('limits') or LIMITS)+'</p></section>')
    return ''.join(h)


MATH_DOC='lean-export/MATEMATIKSEL-GECIS.md'


def transition_panel(docs, lang):
    d=transition_data(docs)
    if not d:return ''
    route=route_of(d)
    by={c['id']:c for c in d['cards']}
    if len(by)!=len(d['cards']):raise ValueError('Duplicate transition ID')
    h=['<section id="math-transitions"><h2>'+bi(d['title'])+'</h2><p>'+bi(d['status'])+'</p>',
       ('<p>'+a(d.get('math_doc',MATH_DOC),bi({'tr':'Ayrıntılı matematiksel açıklama',
                              'en':'Detailed mathematical explanation (Turkish)'}))+'</p>' if href(d.get('math_doc',MATH_DOC)) else '')]
    order=route+[c['id'] for c in d['cards'] if c['id'] not in route]
    for k,cid in enumerate(order):
        c=by[cid];src=c['source']
        if not isinstance(src['line'],int) or src['line']<1:raise ValueError('Invalid source line')
        path=src['path']
        if not path.startswith('src/') or '..' in Path(path).parts:raise ValueError('Invalid source path')
        if route and k==len(route):
            h.append('<h3>'+bi({'tr':'Derinlemesine kartlar','en':'Deeper cards'})+'</h3>')
        step=''
        if cid in route:
            n=route.index(cid)+1
            step='<span class="step">'+bi({'tr':f'Adım {n}/{len(route)}','en':f'Step {n}/{len(route)}'})+'</span> '
        h+=['<details id="t-'+escape(cid,quote=True)+'"><summary>'+step+bi(c['title'])+'</summary>',
            '<p class="t-reason">'+bi(c['reason'])+'</p>',
            '<p><b>'+bi({'tr':'Açık kalan: ','en':'Still open: '})+'</b>'+bi(c['open'])+'</p>',
            '<details class="t-more"><summary>'+bi({'tr':'Teknik girdi, sonuç ve kaynak','en':'Technical input, result and source'})+'</summary><dl>',
            '<dt>'+bi({'tr':'Girdi (teknik özet)','en':'Input (technical summary)'})+'</dt><dd>'+one_or_bi(c['inputs'])+'</dd>',
            '<dt>'+bi({'tr':'Sonuç','en':'Result'})+'</dt><dd>'+one_or_bi(c['result'])+'</dd></dl>',
            '<p>'+a('../lean/'+path,escape(path)+':'+str(src['line']))+'</p>',
            '<p>SHA-256: <code>'+escape(src['sha256'])+'</code> · '+escape(c['evidence'])+' · '+escape(c['review'])+'</p></details>']
        if cid in route:
            i=route.index(cid);nav=[]
            if i>0:nav.append('<a href="#t-'+escape(route[i-1],quote=True)+'">← '+bi({'tr':'Önceki adım','en':'Previous step'})+'</a>')
            if i<len(route)-1:nav.append('<a href="#t-'+escape(route[i+1],quote=True)+'">'+bi({'tr':'Sonraki adım','en':'Next step'})+' →</a>')
            h.append('<p class="t-nav">'+' · '.join(nav)+'</p>')
        h.append('</details>')
    h+=['</section><style>.transition-en{display:none}html[lang=en] .transition-tr{display:none}html[lang=en] .transition-en{display:inline}'
        '#math-transitions details{padding:12px;border:1px solid var(--line);border-radius:8px;margin:8px 0}'
        '#math-transitions details.t-more{border-style:dashed}'
        '#math-transitions summary{cursor:pointer}#math-transitions dd{margin:6px 0 12px;overflow-wrap:anywhere}#math-transitions p{overflow-wrap:anywhere}'
        '#math-transitions .step{font-size:.8em;padding:2px 6px;border:1px solid var(--line);border-radius:10px;margin-right:4px}'
        '#start{border:2px solid var(--c0);padding:20px;border-radius:14px;margin:24px 0}#start .start-q{font-size:1.1em;font-weight:600}'
        '#start .route li{margin:6px 0}#start .start-strip{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}'
        '#start .start-strip span{padding:8px;border:1px solid var(--line);border-radius:6px}#start a,#math-transitions a{color:var(--c0)}'
        'main>section[hidden]{display:none!important}#start,#math-transitions,#declarations,#math-transitions details{scroll-margin-top:72px}'
        '.pano-tabs{display:flex;gap:6px;flex-wrap:wrap;margin:16px 0;position:sticky;top:0;background:var(--bg);padding:8px 0;z-index:5}'
        '.pano-tabs button{padding:8px 14px;border:1px solid var(--line);border-radius:18px;background:var(--panel);color:var(--fg);cursor:pointer}'
        '.pano-tabs button[aria-selected=true]{border-color:var(--c0);font-weight:600}</style>']
    return ''.join(h)
