#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rontgen -- Python and JavaScript/TypeScript: `import` graph, with counts.

Both used to be read by one pattern each inside yapi.py, with no account of
what the pattern did not match. A Lean release showed what that costs: 443 of
738 links were dropped and nothing said so. The same shape was here:

  Python  `from pkg import mod`, `from . import x`, `from .m import y`,
          `import a, b`                      -> no edge, no count
          `import json` with `utils/json.py` -> a false edge
  JS/TS   `require('./x')`, `import('./x')`, `./x.js` naming `x.ts`,
          tsconfig `paths` / `baseUrl`, workspace package names
                                             -> no edge, no count

Each import now ends in exactly one bucket, and the report prints all of them:
K (resolved in the repository), dis (outside it), belirsiz (more than one
candidate), cozulemeyen (points into the repository, no file found), varlik
(a non-source file: css, svg, json), taninmayan (a form not read at all).

[H] limits, stated in the report by the counts themselves: text patterns, no
parser. A Python import inside a string that starts a line is read as code;
`sys.path` changes and `importlib` are not followed; a bundler alias declared
outside tsconfig / jsconfig is counted as external.

    python scripts/betik_dili.py --self-test
"""
from __future__ import annotations

import json
import posixpath
import re
import sys

PY_FROM = re.compile(r"^[ \t]*from[ \t]+(\.*)([\w.]*)[ \t]+import[ \t]+(\([^)]*\)|[^\n\\]*(?:\\\n[^\n\\]*)*)", re.M)
PY_IMPORT = re.compile(r"^[ \t]*import[ \t]+([^\n\\]*(?:\\\n[^\n\\]*)*)", re.M)
PY_DYNAMIC = re.compile(r"\b(?:importlib\.import_module|__import__)\s*\(")
PY_COMMENT = re.compile(r"#[^\n]*")

WEB_STATIC = re.compile(r"""(?:\bfrom|\bimport)\s*(['"])([^'"\n]+)\1""")
WEB_CALL = re.compile(r"""(?<![.\w$])(require|import)\s*\(\s*(?:(['"`])([^'"`\n$]*)\2\s*[,)]|([^)\n]{0,60}))""")
# Strings are matched first and kept: a glob in a string ("src/*") is not the start of a comment. On a bundler's
# test script one such string hid 37 thousand characters, up to the next `*/`; the cross count caught it (934 of 1202).
WEB_TOKEN = re.compile(r"""("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)|/\*.*?\*/|(?<![:\\/])//[^\n]*""", re.S)


def web_clean(text: str) -> str:
    """Comments out, strings kept."""
    return WEB_TOKEN.sub(lambda m: m.group(1) or " ", text)
WEB_EXT = (".ts", ".tsx", ".js", ".jsx", ".vue", ".mjs", ".cjs", ".mts", ".cts")
WEB_SWAP = {".js": (".ts", ".tsx"), ".jsx": (".tsx",), ".mjs": (".mts",), ".cjs": (".cts",)}   # TypeScript ESM names the output file
JSON_COMMENT = re.compile(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', re.S)
TRAILING_COMMA = re.compile(r",(\s*[}\]])")


def _new_counts() -> dict:
    return {"K": 0, "dis": 0, "belirsiz": 0, "cozulemeyen": 0, "varlik": 0, "taninmayan": 0, "satir": 0}


def _finish(counts: dict, missed: list, unread: list) -> dict:
    counts["ornek"] = sorted(missed)[:10]
    counts["taninmayan_ornek"] = sorted(unread)[:10]
    return counts


# ---------------------------------------------------------------- Python

def py_imports(text: str) -> list:
    """-> [(level, module, [names])]; level 0 is absolute, names is [] for a plain `import`."""
    t = PY_COMMENT.sub("", text)
    out = []
    for dots, mod, names in PY_FROM.findall(t):
        ns = [n.split(" as ")[0].strip() for n in re.sub(r"[()\\\n]", " ", names).split(",")]
        out.append((len(dots), mod, [n for n in ns if n and n != "*"]))
    for body in PY_IMPORT.findall(t):
        for part in body.replace("\\\n", " ").split(","):
            name = part.split(" as ")[0].strip()
            if re.fullmatch(r"[\w.]+", name or ""):
                out.append((0, name, []))
    return out


def py_edges(files: dict, known) -> tuple:
    """files = {path: text} of .py files -> (edges set, counts, package roots)."""
    pys = sorted(p for p in known if p.endswith(".py"))
    packages = {posixpath.dirname(p) for p in pys if posixpath.basename(p) == "__init__.py"}
    index, tops = {}, set()
    for p in pys:
        mod = p[:-3]
        if mod.endswith("/__init__"):
            mod = mod[:-9]
        parts = [x for x in mod.split("/") if x]
        for i in range(len(parts)):
            # a suffix is importable only where its parent is not itself a package: `import json` must not
            # land on utils/json.py when utils/ is a package
            if i == 0 or "/".join(parts[:i]) not in packages:
                index.setdefault(".".join(parts[i:]), []).append(p); tops.add(parts[i])
    out, counts, missed, unread = set(), _new_counts(), [], []

    def absolute(name):
        hit = index.get(name, [])
        return hit[0] if len(hit) == 1 else ("?" if hit else None)

    def relative(src, level, name):
        base = posixpath.dirname(src)
        for _ in range(level - 1):
            base = posixpath.dirname(base)
        stem = posixpath.join(base, *name.split(".")) if name else base
        for cand in (stem + ".py", stem + "/__init__.py"):
            if cand in known:
                return cand
        return None

    for p, text in files.items():
        bare = PY_COMMENT.sub("", text)
        counts["satir"] += len(PY_FROM.findall(bare)) + len(PY_IMPORT.findall(bare))
        for level, mod, names in py_imports(text):
            find = (lambda n: relative(p, level, n)) if level else absolute
            wanted = [f"{mod}.{n}" if mod else n for n in names] if names else [mod]
            parent = find(mod) if (mod or level) and names else None
            hits = {find(full) or parent for full in wanted}        # one statement, one count per distinct target
            for hit in sorted(h for h in hits if h):
                if hit == "?":
                    counts["belirsiz"] += 1
                elif hit != p:                              # else: a package importing from its own __init__
                    counts["K"] += 1; out.add((p, hit))
            if not any(hits):
                if level or wanted[0].split(".")[0] in tops:
                    counts["cozulemeyen"] += 1; missed.append(f"{p}: {'.' * level}{wanted[0]}")
                else:
                    counts["dis"] += 1
        for _ in PY_DYNAMIC.finditer(PY_COMMENT.sub("", text)):
            counts["taninmayan"] += 1; unread.append(f"{p}: importlib / __import__")
    return out, _finish(counts, missed, unread), sorted(packages)[:20]


# ---------------------------------------------------------------- JavaScript / TypeScript

def _loose_json(text: str):
    try:
        return json.loads(TRAILING_COMMA.sub(r"\1", JSON_COMMENT.sub(lambda m: m.group(1) or "", text)))
    except ValueError:
        return None


def web_aliases(manifests: dict) -> tuple:
    """tsconfig / jsconfig `baseUrl` + `paths`, package.json names -> ([(prefix, [target dirs])], unreadable)."""
    out, bad = [], []
    for path, text in sorted(manifests.items()):
        data = _loose_json(text)
        d = posixpath.dirname(path) or "."
        if not isinstance(data, dict):
            bad.append(path); continue
        if posixpath.basename(path) == "package.json":
            if isinstance(data.get("name"), str) and d != ".":
                out.append((data["name"], [d + "/src", d]))
            continue
        co = data.get("compilerOptions") if isinstance(data.get("compilerOptions"), dict) else {}
        base = posixpath.normpath(posixpath.join(d, co.get("baseUrl", ".")))
        for key, targets in (co.get("paths") or {}).items():
            if isinstance(targets, list):
                out.append((key.rstrip("*").rstrip("/"), [posixpath.normpath(posixpath.join(base, str(t).rstrip("*").rstrip("/")))
                                                       for t in targets]))
        if "baseUrl" in co:
            out.append(("", [base]))
    return sorted(out, key=lambda x: -len(x[0])), bad


def web_resolve(stem: str, known):
    stem = posixpath.normpath(stem)
    root, ext = posixpath.splitext(stem)
    cands = [stem] + [root + e for e in WEB_SWAP.get(ext, ())] + [stem + e for e in WEB_EXT] + [stem + "/index" + e for e in WEB_EXT]
    return next((c for c in cands if c in known), None)


def web_imports(text: str) -> tuple:
    """-> (specifiers, unread forms): static import / export-from, require() and import() with a literal."""
    t = web_clean(text)
    specs, unread = [s for _, s in WEB_STATIC.findall(t)], []
    for m in WEB_CALL.finditer(t):
        if m.group(3) is not None:
            specs.append(m.group(3))
        elif m.group(4).strip() and ":" not in m.group(4) and not re.match(r"\)\s*[{:]", t[m.end():m.end() + 8]):
            unread.append(f"{m.group(1)}({m.group(4).strip()[:40]})")
    return specs, unread


def web_edges(files: dict, known, manifests: dict) -> tuple:
    """files = {path: text} of JS / TS files -> (edges set, counts, alias prefixes)."""
    aliases, bad = web_aliases(manifests)
    out, counts, missed, unread = set(), _new_counts(), [], [f"{b}: okunamayan JSON" for b in bad]
    counts["taninmayan"] = len(bad)
    for p, text in files.items():
        specs, odd = web_imports(text)
        counts["satir"] += len(specs)
        for form in odd:
            counts["taninmayan"] += 1; unread.append(f"{p}: {form}")
        for spec in specs:
            spec = spec.split("?")[0]
            local = spec.startswith(".")
            stems = [posixpath.join(posixpath.dirname(p), spec)] if local else []
            if not local:
                for prefix, targets in aliases:
                    if prefix and (spec == prefix or spec.startswith(prefix + "/") or (prefix.endswith(("@", "~")) and spec.startswith(prefix))):
                        local = True
                        stems += [posixpath.join(t, spec[len(prefix):].lstrip("/")) for t in targets]
                    elif not prefix:
                        stems += [posixpath.join(t, spec) for t in targets]      # baseUrl: tried, but a miss is external
            hit = next((h for h in (web_resolve(s, known) for s in stems) if h), None)
            if hit and hit != p:
                counts["K"] += 1; out.add((p, hit))
            elif hit:
                pass
            elif local and posixpath.splitext(spec)[1].lower() not in ("",) + WEB_EXT:
                counts["varlik"] += 1
            elif local:
                counts["cozulemeyen"] += 1; missed.append(f"{p}: {spec}")
            else:
                counts["dis"] += 1
    return out, _finish(counts, missed, unread), sorted({a for a, _ in aliases if a})[:20]


def self_test() -> int:
    ok = []

    def check(name, cond):
        ok.append(cond); print(("ok   " if cond else "FAIL ") + name)

    src = ("import os, pkg.b as bb\nfrom pkg import a, yok\nfrom . import kardes\nfrom .alt import x\nfrom .. import ust\nfrom ..yok import z\n"
           "from pkg.a import f  # from pkg import sahte\nfrom pkg import (\n    c,\n    d as dd,\n)\nimport json\n"
           "m = importlib.import_module(ad)\n")
    known = {"app/main.py", "app/kardes.py", "app/alt/__init__.py", "ust.py", "pkg/__init__.py", "pkg/a.py", "pkg/b.py", "pkg/c.py",
             "pkg/json.py", "pkg/d/__init__.py", "t1/dup.py", "t2/dup.py"}
    check("python: bicimler ayristirilir", py_imports("import a.b as c, d\nfrom . import x\nfrom ..p import (y,\n z as w)\n")
          == [(1, "", ["x"]), (2, "p", ["y", "z"]), (0, "a.b", []), (0, "d", [])])
    e, c, _ = py_edges({"app/main.py": src}, known)
    check("python: alt modul, goreli, parantezli, virgullu importlar [K]",
          {b for _, b in e} == {"pkg/b.py", "pkg/a.py", "app/kardes.py", "app/alt/__init__.py", "pkg/c.py", "pkg/d/__init__.py",
                                "pkg/__init__.py", "ust.py"} and c["K"] == 9)
    check("python: `import json` paketin icindeki json.py'ye baglanmaz", ("app/main.py", "pkg/json.py") not in e and c["dis"] == 2)
    check("python: bulunamayan goreli import cozulemeyen, importlib taninmayan",
          c["cozulemeyen"] == 1 and c["ornek"] == ["app/main.py: ..yok.z"] and c["taninmayan"] == 1)
    e2, c2, _ = py_edges({"x.py": "import dup\n"}, known | {"x.py"})
    check("python: iki aday belirsiz sayilir, bag kurulmaz", not e2 and c2["belirsiz"] == 1)

    web = ("import a from './a'\nimport './yan'\nexport * from \"./b.js\"\nconst c = require('./c')\nconst d = await import('./d')\n"
           "import e from '@/lib/e'\nimport f from '@acme/ortak'\nimport g from 'react'\nimport './stil.css'\nimport h from './yok'\n"
           "// import z from './yorum'\nconst u = 'http://x/y'; import k from './k'\nconst v = require(ad)\n"
           "class S { import(data: Kayit) {} }\nx.import(y)\nimport t from 'src/lib/e'\n")
    kn = {"src/m.ts", "src/a.ts", "src/yan.js", "src/b.ts", "src/c/index.js", "src/d.tsx", "src/lib/e.ts", "paket/ortak/src/index.ts",
          "src/k.ts"}
    man = {"tsconfig.json": '{\n  // yorum\n  "compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["src/*"],}},\n}',
           "paket/ortak/package.json": '{"name": "@acme/ortak"}', "bozuk/tsconfig.json": "{ bozuk"}
    sp, odd = web_imports(web)
    check("web: static, require, import() okunur; yorum okunmaz; degiskenli cagri taninmayan",
          sp == ["./a", "./yan", "./b.js", "@/lib/e", "@acme/ortak", "react", "./stil.css", "./yok", "./k", "src/lib/e", "./c", "./d"]
          and odd == ["require(ad)"])
    e, c, al = web_edges({"src/m.ts": web}, kn, man)
    check("web: goreli, .js -> .ts, index, alias, baseUrl, calisma alani paketi [K]",
          {b for _, b in e} == kn - {"src/m.ts"} and c["K"] == 9 and al == ["@", "@acme/ortak"])
    check("web: dis, varlik, cozulemeyen, taninmayan ayri sayilir",
          (c["dis"], c["varlik"], c["cozulemeyen"], c["taninmayan"]) == (1, 1, 1, 2) and c["ornek"] == ["src/m.ts: ./yok"])
    g = ("const g = ['src/*', \"lib/*\"];\nimport a from './a';\n/* import x from './yorum' */\nconst u = 'http://x/y'; // import z from './z'\n"
         "const h = `tmp/*`;\nimport b from \"./b\"; /* son */\n")
    check("dizgideki `/*` yorum baslatmaz; gercek yorumdaki import sayilmaz", web_imports(g)[0] == ["./a", "./b"])
    print(f"\n{sum(ok)}/{len(ok)} gecti")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv else 0)
