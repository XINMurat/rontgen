"""Context bundle for one source file: the definitions and declarations it uses from elsewhere in the project.

For each name used in the target file and declared in another file of the same language under the source root, the
bundle gives the declaration's place (path:line), its kind, its doc comment and its signature up to where the body
starts (Lean `:=` / `where`; C, C++, Rust, Go, Java, Kotlin, Scala `{` or `;`). No bodies. It is meant to be handed to
a reader or a translator next to the file, so that objects defined elsewhere are not reconstructed by guesswork.
Matching is by name only (no compiler, no type resolution): a short name with several declarations is listed as
ambiguous with its candidates; names from outside the root (Mathlib, the standard library, dependencies) are not resolved.

Languages: .lean; .c .h .cc .cpp .cxx .hpp .hh; .rs; .go; .java .kt .kts .scala.

Usage: python baglam_paketi.py <src-root> <file> [--kinds k1,k2,...] [--max N] [-o OUT.md]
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
        'exact', 'intro', 'simp', 'rw', 'refine', 'obtain', 'using', 'where', 'Type', 'Prop', 'Sort', 'return', 'for',
        'while', 'int', 'void', 'char', 'func', 'fn', 'pub', 'let', 'mut', 'const', 'var', 'val', 'new', 'this', 'self'}
C_COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)
GO_DECL = re.compile(r"^func[ \t]+(?:\([^)]*\)[ \t]*)?(\w+)|^type[ \t]+(\w+)", re.M)
JVM_TYPE = re.compile(r"^[ \t]*(?:@\w+(?:\([^)]*\))?\s+)*(?:(?:public|private|protected|internal|static|final|abstract|open|"
                      r"override|data|sealed|suspend|inline|case|implicit|lazy)\s+)*(class|interface|enum|record|object|trait|fun|def)"
                      r"\s+(\w+)", re.M)
JAVA_METHOD = re.compile(r"^[ \t]*(?:(?:public|private|protected|static|final|abstract|synchronized|default|native)\s+)+"
                         r"(?:<[^>]*>\s*)?[\w<>\[\],.? ]+?\s+(\w+)\s*\(", re.M)


def _line_of(t, pos):
    return t.count('\n', 0, pos) + 1


def _blank(rx, text):
    return rx.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), text)


def declarations(text):
    """Lean: (line, kind, full name) with namespaces applied; line is 1-based."""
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


def decls_c(text):
    import c_dili
    return [(line, kind, name) for line, _, kind, name in c_dili.outline(text, _line_of)]


def decls_rust(text):
    import rust_dili
    return [(line, kind, name) for line, _, kind, name in rust_dili.outline(text, _line_of) if kind not in ('impl', 'mod')]


def decls_go(text):
    t = _blank(C_COMMENT, text)
    return [(_line_of(t, m.start()), 'func' if m.group(1) else 'type', m.group(1) or m.group(2)) for m in GO_DECL.finditer(t)]


def decls_jvm(text):
    t = _blank(C_COMMENT, text)
    out = {(_line_of(t, m.start(2)), m.group(1), m.group(2)) for m in JVM_TYPE.finditer(t)}
    out |= {(_line_of(t, m.start(1)), 'method', m.group(1)) for m in JAVA_METHOD.finditer(t)}
    return sorted(out)


# extension group -> (extensions, declarations, comment stripper, fence, body start)
LANGS = {
    'lean': (('.lean',), declarations, strip_comments, 'lean', re.compile(r':=|\bwhere\s*$')),
    'c': (('.c', '.h', '.cc', '.cpp', '.cxx', '.hpp', '.hh'), decls_c, lambda t: _blank(C_COMMENT, t), 'c', re.compile(r'[{;]')),
    'rust': (('.rs',), decls_rust, lambda t: _blank(C_COMMENT, t), 'rust', re.compile(r'[{;]')),
    'go': (('.go',), decls_go, lambda t: _blank(C_COMMENT, t), 'go', re.compile(r'[{;]|\)\s*$')),
    'jvm': (('.java', '.kt', '.kts', '.scala'), decls_jvm, lambda t: _blank(C_COMMENT, t), 'java', re.compile(r'[{;=]')),
}


def lang_of(path):
    ext = Path(path).suffix.lower()
    for key, spec in LANGS.items():
        if ext in spec[0]:
            return key
    raise ValueError(f'unsupported file type: {ext}')


def index(root, lang='lean'):
    exts, decls = LANGS[lang][0], LANGS[lang][1]
    full, short = {}, {}
    for p in sorted(q for q in Path(root).rglob('*') if q.suffix.lower() in exts and q.is_file()):
        rel = p.relative_to(root).as_posix()
        for line, kind, name in decls(p.read_text(encoding='utf-8', errors='replace')):
            rec = (rel, line, kind, name)
            full.setdefault(name, rec)
            short.setdefault(re.split(r'\.|::', name)[-1], []).append(rec)
    return full, short


def used_names(text, lang='lean'):
    """Names used in the file. In C, Rust and JVM code a name after a lower-case receiver (`a.iter()`, `self.len`)
    is a method or field of a value whose type is unknown here; matching it by name alone pulls in every unrelated
    declaration of that name, so such names are left out. Go keeps them: `pkg.Name` is how packages are used."""
    names = set()
    clean = LANGS[lang][2](text)
    for m in TOKEN.finditer(clean):
        tok = m.group().strip('.')
        if not tok or tok in SKIP:
            continue
        if lang == 'lean':
            names.add(tok)
            continue
        parts = [s for s in tok.split('.') if s]
        before = clean[:m.start()].rstrip()[-1:]
        chained = lang != 'go' and (m.group().startswith('.') or before == '.')
        after = clean[m.end():].lstrip()[:1]
        # a lower-case bare name that is neither called nor reached by a path is most likely a local variable
        prev_word = re.findall(r'\w+', clean[max(0, m.start() - 12):m.start()])[-1:]
        local = (lang != 'go' and len(parts) == 1 and parts[0][:1].islower() and after != '(' and before != ':'
                 and not clean[m.end():m.end() + 1] == '!'
                 and prev_word not in (['struct'], ['enum'], ['union'], ['class'], ['new'], ['impl'], ['dyn']))
        if parts[0] not in SKIP and not chained and not local:
            names.add(parts[0])
        for prev, cur in zip(parts, parts[1:]):
            if cur in SKIP:
                continue
            if lang != 'go' and prev[:1].islower():
                continue
            names.add(cur)
    return names


def resolve(names, full, short, own):
    """Map each matched declaration (or tuple of candidates) to the name used for it."""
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


DOC_LINE = re.compile(r'^\s*(///|//!|//|\*|/\*|\*/|#\[doc)')


def excerpt(root, rec, lang='lean', max_lines=25):
    """Doc comment directly above the declaration and its signature up to the start of the body."""
    lines = (Path(root) / rec[0]).read_text(encoding='utf-8', errors='replace').splitlines()
    i = rec[1] - 1
    start = i
    if lang == 'lean':
        if i > 0 and lines[i - 1].rstrip().endswith('-/'):
            j = i - 1
            while j >= 0 and '/--' not in lines[j]:
                j -= 1
            start = j if j >= 0 else i
    else:
        j = i - 1
        while j >= 0 and (DOC_LINE.match(lines[j]) or re.match(r'^\s*@\w+', lines[j])):
            j -= 1
        start = j + 1
    stop = LANGS[lang][4]
    body, k = [], i
    while k < len(lines) and len(body) < max_lines:
        m = stop.search(lines[k])
        if m:
            body.append(lines[k] if lang == 'lean' else lines[k][:m.end()].rstrip() + (' …' if m.group() == '{' else ''))
            break
        body.append(lines[k])
        k += 1
    return lines[start:i] + body


def bundle(root, target, kinds=None, limit=60):
    root = Path(root)
    lang = lang_of(target)
    own = Path(target).resolve().relative_to(root.resolve()).as_posix()
    full, short = index(root, lang)
    text = (root / own).read_text(encoding='utf-8')
    own_names = {re.split(r'\.|::', d[2])[-1] for d in LANGS[lang][1](text)}
    names = {n for n in used_names(text, lang) if re.split(r'\.|::', n)[-1] not in own_names}
    found = resolve(names, full, short, own)
    single = sorted(((r, n) for r, n in found.items() if isinstance(r[0], str) and (not kinds or r[2] in kinds)),
                    key=lambda x: x[0])
    multi = sorted(n for r, n in found.items() if not isinstance(r[0], str))
    what = ', '.join(kinds) if kinds else 'hepsi'
    out = [f'# Bağlam paketi: `{own}`', '',
           f'Kaynak kök: `{root.name}`, dil: {lang}. Bu dosyanın kullandığı ve projede başka yerde bildirilen {len(single)} ad '
           f'(türler: {what}). Eşleme yalnız ada göre; derleyiciyle çözümlenmedi. Gövdeler yok.', '']
    for (rel, line, kind, name), used in single[:limit]:
        out += [f'## `{name}` · {kind} · `{rel}:{line}`', '', '```' + LANGS[lang][3],
                *excerpt(root, (rel, line, kind, name), lang), '```', '']
    if len(single) > limit:
        out += [f'*({len(single) - limit} ad daha; `--max` ile artırın.)*', '']
    if multi:
        out += ['## Belirsiz kısa adlar', '', 'Birden çok bildirime uyan adlar; bağlamdan seçilmeli:', '']
        for n in multi[:limit]:
            cands = next(r for r, m in found.items() if m == n)
            out.append(f'- `{n}`: ' + ', '.join(f'`{c[3]}` ({c[0]}:{c[1]})' for c in cands[:3]) + (' …' if len(cands) > 3 else ''))
        out.append('')
    return '\n'.join(out)


def _tree(root, files):
    for rel, text in files.items():
        p = Path(root) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')


def self_test():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _tree(root, {
            'A/Defs.lean': 'namespace Foo\n\n/-- The bound. -/\nnoncomputable def bound (n : Nat) : Nat :=\n  2 * n\n\n'
                           'structure Box where\n  size : Nat\n\ntheorem bound_le (n : Nat) : n ≤ bound n := by\n  omega\n\nend Foo\n'
                           'namespace Baz\ndef dup : Nat := 1\nend Baz\n',
            'A/Other.lean': 'namespace Bar\ndef dup : Nat := 2\nend Bar\n',
            'A/Use.lean': '-- uses Foo.unused in a comment only\ntheorem t (n : Nat) : n ≤ Foo.bound n := Foo.bound_le n\n'
                          'def local_one : Nat := dup\nexample : Foo.Box := ⟨1⟩\n'})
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
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _tree(root, {
            'c/lib.h': 'int box_area(int w, int h);\nstruct point { int x; int y; };\n',
            'c/lib.c': '#include "lib.h"\n/* Area of a box. */\nint box_area(int w, int h) {\n  return w * h;\n}\n',
            'c/main.c': '#include "lib.h"\nint main(void) { struct point p; return box_area(2, 3); }\n',
            'rs/geo.rs': '/// Area of a box.\npub fn area(w: u32, h: u32) -> u32 {\n    w * h\n}\npub struct Pt { x: u32 }\n',
            'rs/main.rs': 'mod geo;\nfn main() { let p = geo::Pt { x: 1 }; println!("{}", geo::area(2, 3)); }\n',
            'go/geo.go': 'package geo\n// Area of a box.\nfunc Area(w, h int) int {\n\treturn w * h\n}\ntype Pt struct{ X int }\n',
            'go/main.go': 'package main\nimport "geo"\nfunc main() { _ = geo.Pt{X: 1}; println(geo.Area(2, 3)) }\n',
            'java/Geo.java': '/** Area of a box. */\npublic class Geo {\n  public static int area(int w, int h) {\n'
                             '    return w * h;\n  }\n}\n',
            'java/Main.java': 'public class Main {\n  public static void main(String[] a) { System.out.println(Geo.area(2, 3)); }\n}\n'})
        c = bundle(root, root / 'c' / 'main.c')
        assert 'box_area' in c and 'return w * h' not in c, c
        assert '/* Area of a box. */' in c and '`point`' in c, 'C doc and struct'
        r = bundle(root, root / 'rs' / 'main.rs')
        assert '`area` · fn' in r and '/// Area of a box.' in r and 'w * h' not in r and '`Pt` · struct' in r, r
        g = bundle(root, root / 'go' / 'main.go')
        assert '`Area` · func' in g and '// Area of a box.' in g and 'return w * h' not in g and '`Pt` · type' in g, g
        j = bundle(root, root / 'java' / 'Main.java')
        assert '`Geo` · class' in j and '`area` · method' in j and 'return w * h' not in j and '/** Area of a box. */' in j, j
        try:
            lang_of('x.py')
            raise AssertionError('unsupported type accepted')
        except ValueError:
            pass
    print('ok  baglam_paketi: lean, c, rust, go, java; belge yorumu, govde yok, belirsizlik, tur suzgeci')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('root', nargs='?')
    ap.add_argument('file', nargs='?')
    ap.add_argument('--kinds', default='')
    ap.add_argument('--max', type=int, default=60)
    ap.add_argument('-o', '--out')
    ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not (a.root and a.file):
        ap.error('root and file are required')
    kinds = tuple(k for k in a.kinds.split(',') if k) or None
    md = bundle(a.root, a.file, kinds, a.max)
    if a.out:
        Path(a.out).write_text(md, encoding='utf-8', newline='\n')
    else:
        sys.stdout.reconfigure(encoding='utf-8')
        print(md)
    return 0


if __name__ == '__main__':
    sys.exit(main())
