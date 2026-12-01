"""Context bundle for one Lean file: the definitions and lemma statements it calls from elsewhere in the project.

For each name used in the target file and declared in another file under the source root, the bundle gives the
declaration's place (path:line), its kind, its doc comment and its signature up to `:=` or `where` (no proof body).
It is meant to be handed to a reader or a translator next to the file, so that objects defined elsewhere are not
reconstructed by guesswork. Matching is by name only (no elaboration): a short name with several declarations is
listed as ambiguous with its candidates; names from outside the root (e.g. Mathlib) are not resolved.

Usage: python baglam_paketi.py <src-root> <file.lean> [--kinds def,structure,...] [--max N] [-o OUT.md]
       python baglam_paketi.py --self-test
"""
import argparse
import re
import sys
from pathlib import Path

from lean_dili import DECL, SCOPE, strip_comments

TOKEN = re.compile(r"[A-Za-z_][A-Za-z0-9_'₀-₉.]*")
ALL_KINDS = ('def', 'abbrev', 'structure', 'class', 'inductive', 'theorem', 'lemma', 'instance', 'axiom', 'opaque')
DEF_KINDS = ('def', 'abbrev', 'structure', 'class', 'inductive')
SKIP = {'fun', 'by', 'have', 'show', 'from', 'with', 'at', 'in', 'let', 'if', 'then', 'else', 'match', 'do', 'calc',
        'exact', 'intro', 'simp', 'rw', 'refine', 'obtain', 'using', 'where', 'Type', 'Prop', 'Sort'}


def declarations(text):
    """(line, kind, full name) with namespaces applied; line is 1-based."""
    t = strip_comments(text)
    events = sorted([(m.start(), 's', m) for m in SCOPE.finditer(t)] + [(m.start(), 'd', m) for m in DECL.finditer(t)],
                    key=lambda e: e[0])
    stack, out = [], []
    for pos, kind, m in events:
        if kind == 's':
            word, name = m.group(1), m.group(2)
            if word == 'end':
                if stack:
                    stack.pop()
            else:
                stack.append(name if word == 'namespace' else '')
            continue
        dkind, name = m.group(2), m.group(3)
        if not name or dkind == 'example':
            continue
        name = name[1:] if name.startswith('_root_.') else '.'.join([s for s in stack if s] + [name])
        out.append((t.count('\n', 0, m.start()) + 1, dkind, name))
    return out


def index(root):
    full, short = {}, {}
    for p in sorted(Path(root).rglob('*.lean')):
        rel = p.relative_to(root).as_posix()
        for line, kind, name in declarations(p.read_text(encoding='utf-8', errors='replace')):
            rec = (rel, line, kind, name)
            full.setdefault(name, rec)
            short.setdefault(name.rsplit('.', 1)[-1], []).append(rec)
    return full, short


def used_names(text):
    names = set()
    for tok in TOKEN.findall(strip_comments(text)):
        tok = tok.strip('.')
        if tok and tok not in SKIP:
            names.add(tok)
    return names


def resolve(names, full, short, own):
    """name -> list of records; full-name hits first, then the last segment."""
    hits = {}
    for n in sorted(names):
        if n in full and full[n][0] != own:
            hits[n] = [full[n]]
            continue
        cands = [r for r in short.get(n.rsplit('.', 1)[-1], []) if r[0] != own]
        if cands:
            hits[n] = cands
    by_decl = {}
    for n, recs in hits.items():
        key = tuple(recs) if len(recs) > 1 else recs[0]
        by_decl.setdefault(key, n)
    return by_decl


def excerpt(root, rec, max_lines=25):
    """Doc comment directly above the declaration and its signature up to `:=` / `where`."""
    lines = (Path(root) / rec[0]).read_text(encoding='utf-8', errors='replace').splitlines()
    i = rec[1] - 1
    start = i
    if i > 0 and lines[i - 1].rstrip().endswith('-/'):
        j = i - 1
        while j >= 0 and '/--' not in lines[j]:
            j -= 1
        if j >= 0:
            start = j
    body, k = [], i
    while k < len(lines) and len(body) < max_lines:
        body.append(lines[k])
        if ':=' in lines[k] or re.search(r'\bwhere\s*$', lines[k]):
            break
        k += 1
    return lines[start:i] + body


def bundle(root, target, kinds=ALL_KINDS, limit=60):
    root = Path(root)
    own = Path(target).resolve().relative_to(root.resolve()).as_posix()
    full, short = index(root)
    found = resolve(used_names((root / own).read_text(encoding='utf-8')), full, short, own)
    single = sorted(((r, n) for r, n in found.items() if isinstance(r[0], str) and r[2] in kinds), key=lambda x: x[0])
    multi = sorted(n for r, n in found.items() if not isinstance(r[0], str))
    out = [f'# Bağlam paketi: `{own}`', '',
           f'Kaynak kök: `{root.name}`. Bu dosyanın kullandığı ve projede başka yerde bildirilen {len(single)} ad '
           f'(türler: {", ".join(kinds)}). Eşleme yalnız ada göre; Lean ile çözümlenmedi. İspat gövdeleri yok.', '']
    for (rel, line, kind, name), used in single[:limit]:
        out += [f'## `{name}` · {kind} · `{rel}:{line}`', '', '```lean', *excerpt(root, (rel, line, kind, name)), '```', '']
    if len(single) > limit:
        out += [f'*({len(single) - limit} ad daha; `--max` ile artırın.)*', '']
    if multi:
        out += ['## Belirsiz kısa adlar', '', 'Birden çok bildirime uyan adlar; bağlamdan seçilmeli:', '']
        for n in multi[:limit]:
            cands = next(r for r, m in found.items() if m == n)
            out.append(f'- `{n}`: ' + ', '.join(f'`{c[3]}` ({c[0]}:{c[1]})' for c in cands[:3]) + (' …' if len(cands) > 3 else ''))
        out.append('')
    return '\n'.join(out)


def self_test():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / 'A').mkdir()
        (root / 'A' / 'Defs.lean').write_text(
            'namespace Foo\n\n/-- The bound. -/\nnoncomputable def bound (n : Nat) : Nat :=\n  2 * n\n\n'
            'structure Box where\n  size : Nat\n\ntheorem bound_le (n : Nat) : n ≤ bound n := by\n  omega\n\nend Foo\n'
            'namespace Baz\ndef dup : Nat := 1\nend Baz\n', encoding='utf-8')
        (root / 'A' / 'Other.lean').write_text('namespace Bar\ndef dup : Nat := 2\nend Bar\n', encoding='utf-8')
        (root / 'A' / 'Use.lean').write_text(
            '-- uses Foo.unused in a comment only\ntheorem t (n : Nat) : n ≤ Foo.bound n := Foo.bound_le n\n'
            'def local_one : Nat := dup\nexample : Foo.Box := ⟨1⟩\n', encoding='utf-8')
        md = bundle(root, root / 'A' / 'Use.lean')
        assert '## `Foo.bound` · def · `A/Defs.lean:4`' in md, md
        assert '/-- The bound. -/' in md and '2 * n' not in md, 'doc kept, body dropped'
        assert '`Foo.bound_le` · theorem' in md and 'omega' not in md
        assert '`Foo.Box` · structure' in md
        assert 'unused' not in md.split('## ', 1)[1], 'comments ignored'
        assert '## Belirsiz kısa adlar' in md and '`dup`' in md, 'ambiguity reported'
        assert 'local_one' not in md.split('## ', 1)[1], 'own declarations excluded'
        md2 = bundle(root, root / 'A' / 'Use.lean', kinds=DEF_KINDS)
        assert 'bound_le' not in md2 and '`Foo.bound` · def' in md2, 'kind filter'
    print('ok  baglam_paketi: ad ad eslesme, belge yorumu, govde yok, belirsizlik, tur suzgeci')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('root', nargs='?')
    ap.add_argument('file', nargs='?')
    ap.add_argument('--kinds', default=','.join(ALL_KINDS))
    ap.add_argument('--max', type=int, default=60)
    ap.add_argument('-o', '--out')
    ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not (a.root and a.file):
        ap.error('root and file are required')
    md = bundle(a.root, a.file, tuple(k for k in a.kinds.split(',') if k), a.max)
    if a.out:
        Path(a.out).write_text(md, encoding='utf-8', newline='\n')
    else:
        sys.stdout.reconfigure(encoding='utf-8')
        print(md)
    return 0


if __name__ == '__main__':
    sys.exit(main())
