#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rontgen -- three checks on top of the structure measurement.

1. Cross count. A reader that drops an import form drops it silently: one
   Lean release lost 443 of 738 links and the report looked complete. Each
   language's reader now says how many import statements it read, and a second,
   deliberately crude pattern counts the lines that look like one. The two
   are printed side by side; a gap goes to the top of the report.
2. Cones. From each root (a file that imports and that nothing imports), which
   files does it pull in, how many lines, and what is the longest chain? On a
   proof release the cone of the main theorem is what the theorem rests on;
   what lies outside every cone is carried along, not used.
3. Copies. A definition written in more than one file: the same text ([K],
   a copy) or the same name with a different text ([H], two things that may
   or may not be meant to agree).

[H] limits: the crude count reads comments and strings too, so it can run a
little above the reader on healthy code; only a clear gap is flagged. A copy
is compared as text between two outline marks, not as a parsed definition.

    python scripts/denetim.py --self-test
"""
from __future__ import annotations

import hashlib
import re
import sys
from collections import defaultdict

KABA = {   # family -> crude pattern, on raw text; never the reader's own pattern
    "lean": re.compile(r"^[ \t]*(?:\w+[ \t]+)*import[ \t]+\S", re.M),
    "py": re.compile(r"^[ \t]*(?:import[ \t]+[\w.]|from[ \t]+\S+[ \t]+import\b)", re.M),
    "web": re.compile(r"""(?:\bfrom|\bimport)\s*['"]|(?<![.\w$])(?:require|import)\s*\(\s*['"`]"""),
    "rs": re.compile(r"^[ \t]*(?:pub(?:\([^)]*\))?[ \t]+)?(?:use[ \t]+[\w:{*]|mod[ \t]+\w+[ \t]*;)", re.M),
    "go": re.compile(r'^[ \t]*(?:import[ \t]+)?(?:[\w.]+[ \t]+)?"[^"\s]+"[ \t]*(?://[^\n]*)?$', re.M),
    "java": re.compile(r"^[ \t]*import[ \t]+[\w.`*]", re.M),
    "c": re.compile(r"^[ \t]*#[ \t]*include\b", re.M),
    "cs": re.compile(r"^[ \t]*(?:global[ \t]+)?using[ \t]+(?:static[ \t]+)?(?!var\b)[\w.]+[ \t]*(?:;|=[ \t]*[\w.]+)", re.M),
}
GAP, MIN_GAP = 0.9, 3              # flagged when the reader saw under 90% of the crude count and at least 3 fewer
SKIP_KIND = {"namespace", "section", "uc", "mod", "impl"}
SKIP_NAME = {"main", "init", "new", "default", "setup", "run", "__init__", "test", "toString", "equals", "hashCode"}


def trim(body: str) -> str:
    """Drop the comments at the end of a definition's text: they introduce the NEXT definition. Linear, no backtracking."""
    while True:
        b = body.rstrip()
        last = b.rsplit("\n", 1)[-1].lstrip()
        if b.endswith("-/") and "/-" in b:
            b = b[:b.rindex("/-")]
        elif b.endswith("*/") and "/*" in b:
            b = b[:b.rindex("/*")]
        elif last.startswith(("//", "--", "#", "@[")):
            b = b[:len(b) - len(b.rsplit("\n", 1)[-1])] if "\n" in b else ""
        if b == body:
            return b
        body = b


MIN_BODY = 30                      # characters: below this two texts agree by accident (`def x := 0`)


def cross_count(files: dict, read: dict) -> dict:
    """files = {path: (family, text)}, read = {family: statements the reader read} -> {family: {kaba, okunan, uyari}}."""
    crude = defaultdict(int)
    for _, (fam, text) in files.items():
        if fam in KABA:
            if fam == "go":                         # imports stand before the first declaration; tests hold other languages in strings
                text = re.split(r"^(?:func|var|const|type)\b", text, maxsplit=1, flags=re.M)[0]
            crude[fam] += len(KABA[fam].findall(text))
    out = {}
    for fam in sorted(set(crude) | set(read)):
        k, o = crude.get(fam, 0), read.get(fam)
        if not k and not o:
            continue
        out[fam] = {"kaba": k, "okunan": o, "uyari": o is None and k > 0 or (o is not None and o < GAP * k and k - o >= MIN_GAP)}
    return out


def cones(hard, lines: dict, source, wanted=(), top: int = 8) -> dict:
    """hard = {(a, b)} file edges, lines = {path: n} -> cone of each root, their union, the longest chain."""
    out = defaultdict(set)
    for a, b in hard:
        if a in source and b in source:
            out[a].add(b)
    imported = {b for bs in out.values() for b in bs}
    roots = sorted(p for p in out if p not in imported)

    def reach(start):
        seen, stack = {start}, [start]
        while stack:
            for q in out.get(stack.pop(), ()):
                if q not in seen:
                    seen.add(q); stack.append(q)
        return seen

    total = sum(lines.get(p, 0) for p in source) or 1
    rows, union = [], set()
    for r in roots[:2000]:
        c = reach(r); union |= c
        rows.append({"root": r, "files": len(c), "lines": sum(lines.get(p, 0) for p in c)})
    rows.sort(key=lambda x: (-x["lines"], x["root"]))
    named = []
    for w in wanted:
        if w in source:
            c = reach(w)
            outside = sorted(source - c)
            by_dir = defaultdict(int)
            for p in outside:
                by_dir["/".join(p.split("/")[:-1]) or "."] += 1
            named.append({"root": w, "files": len(c), "lines": sum(lines.get(p, 0) for p in c), "outside": len(outside),
                          "outside_by_dir": dict(sorted(by_dir.items(), key=lambda x: (-x[1], x[0]))[:12])})
        else:
            named.append({"root": w, "missing": True})
    depth, order = {}, []                               # longest chain: iterative DFS, a cycle's back edge is ignored
    for start in sorted(out):
        stack = [(start, iter(sorted(out[start])))]
        if start in depth:
            continue
        on_path = {start}
        while stack:
            node, it = stack[-1]
            nxt = next((q for q in it if q not in on_path and q not in depth), None)
            if nxt is None:
                stack.pop(); on_path.discard(node)
                best = max(((depth.get(q, (1, None))[0], q) for q in out.get(node, ()) if q not in on_path), default=(0, None))
                depth[node] = (best[0] + 1, best[1]); order.append(node)
            else:
                on_path.add(nxt); stack.append((nxt, iter(sorted(out.get(nxt, ())))))
    chain = []
    if depth:
        node = max(depth, key=lambda p: (depth[p][0], p))
        while node is not None and node not in chain:
            chain.append(node); node = depth.get(node, (0, None))[1]
    lone = source - union - set(out) - imported
    return {"roots": len(roots), "top": rows[:top], "union_files": len(union), "union_lines": sum(lines.get(p, 0) for p in union),
            "total_files": len(source), "total_lines": total, "lone": len(lone), "lone_examples": sorted(lone)[:8],
            "named": named, "longest_chain": chain}


def copies(outlines: dict, texts: dict, fam_of, is_test=lambda p: False, top: int = 15) -> dict:
    """outlines = {path: (lines, [(line, depth, kind, name)])} -> names declared in more than one file, split by text.

    Same text is looked for under the bare name: a release that repeats a definition under each file's own namespace
    repeats it all the same. Different text counts as a clash only under the same qualified name; the bare-name
    cases with different namespaces (`add`, `mono` in ten namespaces) are counted in one number, not listed."""
    seen = defaultdict(list)                            # (family, bare name) -> [(path, line, digest, qualified)]
    for p, (_, marks) in outlines.items():
        if is_test(p) or p not in texts:
            continue
        fam, rows, scope = fam_of(p), texts[p].split("\n"), []
        starts = sorted({m[0] for m in marks})
        for line, d, kind, name in marks:
            if kind == "namespace":
                scope = scope[:d] + [name]
            if kind in SKIP_KIND or not name or name in SKIP_NAME or name.startswith(("test", "Test", "_", "(")):
                continue
            if fam != "lean" and d > 0:
                continue                                # a method name repeats by design; only top-level definitions
            nxt = next((s for s in starts if s > line), len(rows) + 1)
            body = "\n".join(rows[line - 1:min(nxt - 1, line + 199)])       # the next definition's doc comment is not this one's text
            body = re.sub(r"\s+", " ", trim(body)).strip()
            digest = hashlib.sha1(body.encode("utf-8")).hexdigest() if len(body) >= MIN_BODY else None
            seen[(fam, name)].append((p, line, digest, ".".join(scope[:d] + [name])))
    same, differ, apart = [], [], 0
    for (fam, name), hits in seen.items():
        if len({h[0] for h in hits}) < 2:
            continue
        by_digest, by_qual = defaultdict(list), defaultdict(list)
        for h in hits:
            by_digest[h[2]].append(h); by_qual[h[3]].append(h)

        def row(label, hs):
            return {"name": label, "family": fam, "files": len({h[0] for h in hs}), "where": [f"{h[0]}:{h[1]}" for h in sorted(hs)[:4]]}
        copied = [hs for dg, hs in by_digest.items() if dg and len({h[0] for h in hs}) > 1]
        clash = [(q, hs) for q, hs in by_qual.items() if len({h[0] for h in hs}) > 1 and len({h[2] for h in hs}) > 1]
        same += [row(name, max(copied, key=len))] if copied else []
        differ += [row(q, hs) for q, hs in clash]
        apart += 0 if copied or clash else 1
    key = lambda x: (-x["files"], x["name"])
    return {"names": len(seen), "multi": len(same) + len(differ) + apart, "same": len(same), "differ": len(differ), "apart": apart,
            "same_top": sorted(same, key=key)[:top], "differ_top": sorted(differ, key=key)[:top]}


NAMES = {"lean": "Lean", "py": "Python", "web": "JS / TS", "rs": "Rust", "go": "Go", "java": "Java / Kotlin", "c": "C / C++", "cs": "C#"}


def warning(r: dict) -> list:
    """The lines that go to the TOP of the report: nothing when every reader kept up with the crude count."""
    bad = {f: v for f, v in (r.get("import_check") or {}).items() if v["uyari"]}
    if not bad:
        return []
    return ["> **Uyari — import okuma acigi.** Asagidaki dillerde import'a benzeyen satir sayisi, okuyucunun okudugundan belirgin "
            "bicimde fazla: " + "; ".join(f"{NAMES.get(f, f)} kaba sayim {v['kaba']}, okunan "
                                          f"{'yok (okuyucu yok)' if v['okunan'] is None else v['okunan']}" for f, v in bad.items())
            + ". Bu dillerin blok semasi, donguleri ve yaslanma sayilari **eksik olabilir**; once okuyucu duzeltilmeli.", ""]


def render(r: dict) -> list:
    o = []
    ic = r.get("import_check")
    if ic:
        o += ["## Import capraz sayimi `[K]`", "",
              "Okuyucunun okudugu import ifadesi ile bagimsiz, kaba bir kalibin saydigi satir. Kaba sayim yorum ve dizgi icini de sayar;",
              "kucuk fazlalik olagandir, belirgin acik **okuyucunun bir bicimi tanimadigini** gosterir.", "",
              "| Dil | Kaba sayim | Okunan | Durum |", "|---|---|---|---|"]
        o += [f"| {NAMES.get(f, f)} | {v['kaba']} | {'-' if v['okunan'] is None else v['okunan']} | "
              f"{'**acik**' if v['uyari'] else 'uyumlu'} |" for f, v in ic.items()] + [""]
    cn = r.get("cones")
    if cn and cn["roots"]:
        o += ["## Bagimlilik konileri `[K]`", "",
              f"{cn['roots']} kok dosya (import eden, kimsenin import etmedigi). Koni: kokten import zinciriyle ulasilan dosyalar. "
              f"Butun konilerin birlesimi {cn['union_files']} / {cn['total_files']} dosya, {cn['union_lines']} / {cn['total_lines']} satir; "
              f"hicbir bagi olmayan (yalniz) dosya: {cn['lone']}"
              + (f" (or. {', '.join(f'`{x}`' for x in cn['lone_examples'][:4])})" if cn["lone"] else "") + ".", "",
              "| Kok | Konideki dosya | Satir | Satir payi |", "|---|---|---|---|"]
        o += [f"| `{x['root']}` | {x['files']} | {x['lines']} | %{round(100 * x['lines'] / cn['total_lines'])} |" for x in cn["top"]] + [""]
        for n in cn["named"]:
            if n.get("missing"):
                o += [f"Istenen koni **olculmedi**: `{n['root']}` kaynak dosyalar arasinda yok.", ""]
            else:
                o += [f"Istenen koni `{n['root']}`: {n['files']} dosya, {n['lines']} satir; koninin disinda {n['outside']} dosya"
                      + (" — en cok: " + ", ".join(f"`{d}` ({k})" for d, k in n["outside_by_dir"].items()) if n["outside"] else "") + ".", ""]
        if len(cn["longest_chain"]) > 1:
            ch = cn["longest_chain"]
            o += [f"En uzun import zinciri {len(ch)} dosya: " + " → ".join(f"`{x}`" for x in (ch if len(ch) <= 8 else ch[:4] + ["…"] + ch[-3:])),
                  ""]
    cp = r.get("copies")
    if cp and cp["multi"]:
        o += ["## Birden cok dosyada tanimlanan adlar", "",
              f"{cp['names']} tanim adindan {cp['multi']} tanesi birden cok dosyada: **{cp['same']} tanesinin metni ayni** `[K]` (kopya), "
              f"**{cp['differ']} tanesinin metni farkli** `[H]` (ayni ad, uyusup uyusmadigi okunmadan bilinmez). "
              f"Ayri ad alanlarinda ayni kisa adi tasiyan, metni farkli {cp['apart']} ad listelenmedi. "
              "Metin, iskeletteki iki bildirim arasi olarak karsilastirilir; test dosyalari ve yontemler sayilmaz.", ""]
        for title, rows in (("Metni ayni", cp["same_top"]), ("Metni farkli", cp["differ_top"])):
            if rows:
                o += [f"| {title} | Dosya | Yerler |", "|---|---|---|"]
                o += [f"| `{x['name']}` | {x['files']} | {', '.join(f'`{w}`' for w in x['where'])}{' …' if x['files'] > 4 else ''} |"
                      for x in rows] + [""]
    return o


def self_test() -> int:
    ok = []

    def check(name, cond):
        ok.append(cond); print(("ok   " if cond else "FAIL ") + name)

    lean = "module\npublic import A.B\nimport A.C\nmeta import A.D\npublic import A.E\npublic meta import A.F\n"
    files = {"X.lean": ("lean", lean), "a.py": ("py", "import os\nfrom . import b\nx = 'from here on'\n"),
             "m.ts": ("web", "import a from './a'\nconst b = require('./b')\nobj.import(x)\n")}
    cc = cross_count(files, {"lean": 1, "py": 2, "web": 2})
    check("capraz sayim: Lean'de 5 satirdan 1'i okunmussa acik; uyumlu diller isaretlenmez",
          cc["lean"] == {"kaba": 5, "okunan": 1, "uyari": True} and not cc["py"]["uyari"] and cc["web"]["kaba"] == 2)
    check("capraz sayim: okuyucusu olmayan dil acik sayilir", cross_count(files, {})["py"]["uyari"])
    check("uyari: acik raporun basina yazilir, aciksiz rapora yazilmaz",
          "Lean kaba sayim 5, okunan 1" in warning({"import_check": cc})[0] and warning({"import_check": {"py": cc["py"]}}) == [])
    hard = {("Main", "A"), ("A", "B"), ("B", "C"), ("Yan", "C"), ("C", "A")}
    src = {"Main", "A", "B", "C", "Yan", "Tek", "Dis"}
    cn = cones(hard, {p: 10 for p in src}, src, wanted=("Yan", "Yok"))
    check("koni: kokler, koni boyu, birlesim, yalniz dosya", cn["roots"] == 2 and cn["top"][0] == {"root": "Main", "files": 4, "lines": 40}
          and cn["union_files"] == 5 and cn["lone"] == 2)
    check("koni: istenen kok ve disinda kalanlar; olmayan kok olculmedi",
          cn["named"][0]["files"] == 4 and cn["named"][0]["outside"] == 3 and cn["named"][1] == {"root": "Yok", "missing": True})
    check("koni: en uzun zincir dongude takilmaz", cn["longest_chain"][0] == "Main" and len(cn["longest_chain"]) == 4)
    a = "namespace N\ndef tower (n : Nat) : Nat := if n = 0 then 1 else 2 ^ tower (n - 1)\ntheorem t : True := trivial_but_long_enough_to_count\nend N\n"
    b = a.replace("trivial_but_long_enough_to_count", "by simp; exact trivial_other_text_here")
    marks = [(1, 0, "namespace", "N"), (2, 1, "def", "tower"), (3, 1, "theorem", "t")]
    cp = copies({"A.lean": (4, marks), "B.lean": (4, marks), "C.lean": (4, marks[:2] + [(3, 1, "theorem", "u")])},
                {"A.lean": a, "B.lean": b, "C.lean": a.replace("theorem t", "theorem u")}, lambda p: "lean")
    check("kopya: ayni metin [K] yalin adla, farkli metin [H] nitelikli adla", cp["same"] == 1 and cp["differ"] == 1
          and cp["same_top"][0]["name"] == "tower" and cp["same_top"][0]["files"] == 3 and cp["differ_top"][0]["name"] == "N.t" and cp["apart"] == 0)
    py = {"a.py": (3, [(1, 0, "class", "K"), (2, 1, "def", "calis")]), "b.py": (3, [(1, 0, "class", "L"), (2, 1, "def", "calis")])}
    check("kopya: yontem adlari sayilmaz", copies(py, {"a.py": "class K:\n def calis(): pass\n", "b.py": "class L:\n def calis(): pass\n"},
                                                   lambda p: "py")["multi"] == 0)
    md = "\n".join(render({"import_check": cc, "cones": cn, "copies": cp}))
    check("rapor: uc bolum yazilir", "**acik**" in md and "Istenen koni `Yan`" in md and "`tower`" in md and "olculmedi" in md)
    print(f"\n{sum(ok)}/{len(ok)} gecti")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv else 0)
