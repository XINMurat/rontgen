"""Reading-guide skeleton from <docs>/lean-export/gecisler.json.

Writes a Markdown draft in which every line carries one tag: [K] read in source (with path:line from the card),
[Y] interpretation (the card's reason, reviewed by its author only) or [O] not read (the card's open part).
The draft is a starting point, not a guide: the summary, the theorem statements and the closing section are left
as TODO for the author, and the draft says it has not been tested on a reader.

Usage: python okuma_iskeleti.py <docs> [--lang tr|en] [-o OUT.md]
       python okuma_iskeleti.py --self-test
"""
import argparse
import json
import sys
from pathlib import Path

from bildirim import route_of, transition_data

T = {
    'tr': {'legend': ['**Etiketler:**', '- **[K]** kaynakta okundu; dosya:satır verilir.',
                      '- **[Y]** yorum: açıklama, kaynakta yazılı değil (yalnız yazarı gözden geçirdi).',
                      '- **[O]** okunmadı: yeri biliniyor, içi denetlenmedi.'],
           'not': '**Bu taslak neyi söylemez:** ispatın doğru olup olmadığını. Rota kartlarından otomatik üretildi; '
                  'hiçbir okuyucuda sınanmadı.',
           'sum': '## 0. Bir paragrafta', 'stmt': '## 1. Ne ispatlanıyor', 'route': '## 2. Ana yol',
           'more': '## 3. Rotada olmayan kartlar', 'open': '## 4. Açık kalanlar', 'how': '## 5. Bu kılavuz nasıl yapıldı',
           'todo': 'YAPILACAK', 'in': 'Girdi', 'out': 'Sonuç', 'why': 'Neden', 'left': 'Açık kalan', 'topic': 'Konu', 'state': 'Durum',
           'todo_sum': 'Altı ya da daha az cümle; her cümleye bir etiket.',
           'todo_stmt': 'İspatlanan ifadeler ve son sonuca geçiş; dosya:satır ile.',
           'todo_how': 'Hangi okumalardan derlendiği; okuyucu turu sonucu.'},
    'en': {'legend': ['**Tags:**', '- **[S]** read in source; file:line given.',
                      '- **[I]** interpretation: an explanation not written in the source (reviewed by its author only).',
                      '- **[U]** unread: the place is known, the inside was not checked.'],
           'not': '**What this draft does not say:** whether the proof is correct. It was generated from the route cards '
                  'and has not been tested on any reader.',
           'sum': '## 0. In one paragraph', 'stmt': '## 1. What is proved', 'route': '## 2. The main route',
           'more': '## 3. Cards off the route', 'open': '## 4. What remains open', 'how': '## 5. How this guide was made',
           'todo': 'TODO', 'in': 'Input', 'out': 'Result', 'why': 'Why', 'left': 'Left open', 'topic': 'Topic', 'state': 'Status',
           'todo_sum': 'Six sentences or fewer; one tag per sentence.',
           'todo_stmt': 'The statements proved and the step to the final result, with file:line.',
           'todo_how': 'Which readings it was compiled from; the reader-round result.'},
}
TAG = {'tr': ('[K]', '[Y]', '[O]'), 'en': ('[S]', '[I]', '[U]')}


def _cell(s):
    return ' '.join(str(s).split()).replace('|', '\\|')


def card_lines(c, lang, step=None):
    k, y, o = TAG[lang]
    t = T[lang]
    src = c['source']
    head = f"{step}. " if step else '- '
    out = [f"{head}**{c['title'][lang]}** {k} `{src['path']}:{src['line']}`"]
    pad = '   ' if step else '  '
    out.append(f"{pad}- {t['in']}: {_cell(c['inputs'])} {k}")
    out.append(f"{pad}- {t['out']}: {_cell(c['result'])} {k}")
    out.append(f"{pad}- {t['why']}: {_cell(c['reason'][lang])} {y}")
    out.append(f"{pad}- {t['left']}: {_cell(c['open'][lang])} {o}")
    return out


def skeleton(t, lang='tr'):
    if lang not in T:
        raise ValueError('lang must be tr or en')
    if not t:
        raise ValueError('No gecisler.json: nothing to build a guide from')
    L = T[lang]
    cards = {c['id']: c for c in t['cards']}
    route = route_of(t)
    order = route or [c['id'] for c in t['cards']]
    lines = [f"# {t['title'][lang]}", '', _cell(t['status'][lang]), '', L['not'], '', *L['legend'], '']
    if t.get('question'):
        lines += [f"*{_cell(t['question'][lang])}*", '']
    lines += [L['sum'], '', f"{L['todo']}: {L['todo_sum']}", '', L['stmt'], '', f"{L['todo']}: {L['todo_stmt']}", '',
              L['route'], '']
    for i, cid in enumerate(order, 1):
        lines += card_lines(cards[cid], lang, i)
    rest = [c for c in t['cards'] if c['id'] not in order]
    if rest:
        lines += ['', L['more'], '']
        for c in rest:
            lines += card_lines(c, lang)
    lines += ['', L['open'], '', f"| {L['topic']} | {L['state']} |", '|---|---|']
    lines += [f"| {_cell(c['title'][lang])} | {_cell(c['open'][lang])} |" for c in t['cards']]
    if t.get('limits'):
        lines += ['', _cell(t['limits'][lang])]
    lines += ['', L['how'], '', f"{L['todo']}: {L['todo_how']}", '']
    return '\n'.join(lines)


def _fixture():
    bi = lambda s: {'tr': s + ' tr', 'en': s + ' en'}  # noqa: E731
    card = lambda i: {'id': i, 'title': bi('T' + i), 'inputs': 'in|' + i, 'result': 'out ' + i, 'reason': bi('why ' + i),  # noqa: E731
                      'open': bi('open ' + i), 'source': {'path': 'src/' + i + '.lean', 'line': 7, 'sha256': 'x'},
                      'evidence': 'source-read', 'review': 'author-only'}
    return {'schema_version': 1, 'title': bi('Guide'), 'status': bi('Status'), 'question': bi('Q?'),
            'limits': bi('Limits'), 'cards': [card('a'), card('b'), card('c')], 'route': ['b', 'a']}


def self_test():
    t = _fixture()
    md = skeleton(t, 'tr')
    assert md.index('**Tb tr**') < md.index('**Ta tr**'), 'route order'
    assert '1. **Tb tr** [K] `src/b.lean:7`' in md
    assert 'why a tr [Y]' in md and 'open a tr [O]' in md
    assert 'in\\|a [K]' in md, 'pipes escaped'
    assert md.count('YAPILACAK') == 3 and 'sınanmadı' in md
    assert '## 3. Rotada olmayan kartlar' in md and '**Tc tr**' in md
    en = skeleton(t, 'en')
    assert '[S] `src/a.lean:7`' in en and 'why a en [I]' in en and 'open a en [U]' in en and 'TODO' in en
    t2 = dict(t, route=['zz'])
    try:
        skeleton(t2)
        raise AssertionError('unknown route card accepted')
    except ValueError:
        pass
    t3 = dict(t)
    del t3['route']
    assert '## 3.' not in skeleton(t3, 'tr').split('## 4.')[0], 'no off-route section without a route'
    print('ok  okuma_iskeleti: sira, etiketler, kacis, iki dil, eksik rota')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('docs', nargs='?')
    ap.add_argument('--lang', default='tr', choices=['tr', 'en'])
    ap.add_argument('-o', '--out')
    ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.docs:
        ap.error('docs is required')
    md = skeleton(transition_data(a.docs), a.lang)
    if a.out:
        Path(a.out).write_text(md, encoding='utf-8', newline='\n')
    else:
        sys.stdout.reconfigure(encoding='utf-8')
        print(md)
    return 0


if __name__ == '__main__':
    sys.exit(main())
