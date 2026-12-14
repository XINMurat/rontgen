#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rontgen -- Java / Kotlin: `import` statements resolved to files of the repository.

WHY THIS EXISTS
---------------
After Go, the same gap was checked for the JVM family: an import names a
class by its package path (`import com.acme.billing.Invoice;`), which lives in
`.../com/acme/billing/Invoice.java` under some source root (`src/main/java`,
`app/src/main/kotlin`, ...). The root is not guessed: any repository file whose
path ends with the package path counts, and an import that matches two
files is ambiguous and drawn to neither. `import a.b.*` reaches every file of
that package directory. Same-package references need no import and are not
seen: that is the blind spot this module leaves.

Checked on two real repositories (a Java library, a Kotlin HTTP client):
- every import line was also counted as "not read" (the read positions were
  compared at the wrong offset);
- what is ours and what is external was a fixed list of prefixes (`com`,
  `org`, ...), so `okio.X` or `junit.framework.Test` counted as unresolved.
  The repository says it itself: an import under a package some file of the
  repository declares is ours, the rest is external;
- Kotlin imports members: `a.B.Companion.f` (up to three trailing segments
  are dropped to reach the class file) and top-level functions `a.b.f`, whose
  file has any name. Those are looked up by declaration (`fun f`, `val f`,
  ...) in the files of package directory `a/b`: one declaring file is an
  edge, several are ambiguous;
- a path match is dropped when the file found declares another package:
  `okio.Buffer` matched a file of package `okhttp3.okio` and drew a cycle
  between build modules that the build forbids;
- a file that imports from itself (its own Companion) is resolved, no edge.
"""
from __future__ import annotations

import posixpath
import re
import sys

IMPORT = re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+)(\.\*)?\s*;?\s*(?:as\s+\w+)?\s*$", re.M)
COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)
IMPORT_LINE = re.compile(r"^[ \t]*import\b[^\n]*", re.M)
EXT = (".java", ".kt", ".kts")
PACKAGE = re.compile(r"^\s*package\s+([\w.]+)", re.M)


def declares(text: str, name: str) -> bool:
    return bool(re.search(r"\b(?:fun|val|var|class|object|interface|typealias)\b[^\n=({]*?(?<![\w])" + re.escape(name) + r"\b", text))


def edges(files: dict, known, _manifests=None):
    """files = {path: text} of .java/.kt files -> (edges set, counts, source roots seen)."""
    by_suffix, by_dir = {}, {}
    for p in known:
        if p.endswith(EXT):
            stem = p.rsplit(".", 1)[0]
            parts = stem.split("/")
            for i in range(len(parts)):
                by_suffix.setdefault("/".join(parts[i:]), []).append(p)
            by_dir.setdefault(posixpath.dirname(p), []).append(p)
    out, counts, missed, roots, unread = set(), {"K": 0, "dis": 0, "cozulemeyen": 0, "belirsiz": 0, "taninmayan": 0, "satir": 0}, [], set(), []
    clean = {p: COMMENT.sub(" ", text).replace("`", "").replace(";", ";\n") for p, text in files.items()}   # Kotlin `in`, two imports on a line
    pkg_of = {p: m.group(1) for p, t in clean.items() for m in [PACKAGE.search(t)] if m}
    ours = set(pkg_of.values())
    fits = lambda q, pkg: pkg_of.get(q, pkg) == pkg       # a file that declares another package is not the one meant

    def member(segs):
        """Kotlin top-level `pkg.name`: the files of the package directory that declare the name."""
        for k in range(len(segs) - 1, 0, -1):
            pkg = "/".join(segs[:k])
            found = [q for d in by_dir if d == pkg or d.endswith("/" + pkg) for q in by_dir[d] if fits(q, ".".join(segs[:k]))]
            if found:
                return [q for q in found if q in clean and declares(clean[q], segs[k])]
        return []

    for p, t in clean.items():
        read = [m.span() for m in IMPORT.finditer(t)]
        counts["satir"] += len(read)
        for m in IMPORT_LINE.finditer(t):
            if not any(a <= m.start() + m.group(0).index("import") < b for a, b in read):
                counts["taninmayan"] += 1; unread.append(f"{p}: {m.group(0).strip()[:60]}")
        for name, star in IMPORT.findall(t):
            path = name.replace(".", "/")
            if star:
                dirs = [d for d in by_dir if d == path or d.endswith("/" + path)]
                hits = [q for d in dirs for q in by_dir[d] if fits(q, name)]
                many = len({posixpath.dirname(q) for q in hits}) > 1                      # the same package under two source roots: not guessed
            else:
                segs = path.split("/")                    # static import, nested class, Companion member: trailing segments off
                key = next(("/".join(segs[:n]) for n in range(len(segs), max(len(segs) - 4, 0), -1) if "/".join(segs[:n]) in by_suffix), path)
                hits = [q for q in by_suffix.get(key, []) if fits(q, posixpath.dirname(key).replace("/", "."))] or member(segs)
                many = len(set(hits) - {p}) > 1
            own = p in hits
            hits = [q for q in hits if q != p]
            if (hits and not many) or (own and not hits):
                counts["K"] += 1
                out |= {(p, q) for q in set(hits)}
                roots |= {q.rsplit(".", 1)[0][: -len(key) - 1] or "." for q in hits if not star and q.rsplit(".", 1)[0].endswith(key)}
            elif hits:
                counts["belirsiz"] += 1
            elif not any(name == pk or name.startswith(pk + ".") for pk in ours):
                counts["dis"] += 1                        # under no package this repository declares
            else:
                counts["cozulemeyen"] += 1
                missed.append(f"{p}: {name}")
    counts["ornek"] = sorted(missed)[:10]
    counts["taninmayan_ornek"] = sorted(unread)[:10]
    return out, counts, sorted(roots)


def self_test() -> int:
    ok = []

    def check(name, cond):
        ok.append(cond); print(("ok   " if cond else "FAIL ") + name)

    known = {"app/src/main/java/com/acme/bill/Invoice.java", "app/src/main/java/com/acme/bill/Tax.java",
             "core/src/main/kotlin/com/acme/core/Money.kt", "app/src/main/java/com/acme/App.java",
             "x/com/acme/dup/A.java", "y/com/acme/dup/A.java"}
    src = ("package com.acme;\n// import com.acme.sahte.Yok;\nimport com.acme.bill.Invoice;\nimport static com.acme.core.Money.of;\n"
           "import com.acme.bill.*;\nimport java.util.List;\nimport com.acme.dup.A;\nimport com.acme.gone.X;\nimport okio.Buffer;\n")
    e, c, roots = edges({"app/src/main/java/com/acme/App.java": src}, known)
    a = "app/src/main/java/com/acme/App.java"
    check("tekli import dosyaya; static import sinifa; * paketin her dosyasina",
          e == {(a, "app/src/main/java/com/acme/bill/Invoice.java"), (a, "core/src/main/kotlin/com/acme/core/Money.kt"),
                (a, "app/src/main/java/com/acme/bill/Tax.java")} and c["K"] == 3)
    check("iki dosyaya uyan import belirsiz, cizilmez; deponun bildirmedigi paket dis; bildirdigi paketin eksigi cozulemeyen",
          c["belirsiz"] == 1 and c["dis"] == 2 and c["cozulemeyen"] == 1 and c["ornek"] == [f"{a}: com.acme.gone.X"]
          and c["taninmayan"] == 0 and c["satir"] == 7)
    check("kaynak koku cikarilir", "app/src/main/java" in roots and "core/src/main/kotlin" in roots)
    k = {"a/K.kt", "a/b/in/C.kt", "a/b/D.kt"}
    e2, c2, _ = edges({"a/K.kt": "import a.b.`in`.C\nimport a.b.D;import a.b.D\nimport a.b.{X, Y}\n"}, k)
    check("Kotlin ters tirnak, bir satirda iki import okunur; okunmayan sayilir",
          c2["K"] == 3 and c2["taninmayan"] == 1 and c2["taninmayan_ornek"] == ["a/K.kt: import a.b.{X, Y}"])
    kf = {"m/src/a/Url.kt": "package a\nclass Url { companion object { fun String.toUrl() = 1 } }\n",
          "m/src/a/util/-Util.kt": "package a.util\nfun <T> List<T>.closeAll() {}\nval Int.half: Int get() = this / 2\n",
          "m/src/a/util/Other.kt": "package a.util\nfun unrelated() {}\n",
          "m/src/x/a/Url.kt": "package x.a\nclass Url { companion object { val me = 1 } }\n",
          "m/src/b/Use.kt": "package b\nimport a.Url.Companion.toUrl\nimport a.util.closeAll\nimport a.util.half\nimport a.util.missing\n"}
    e3, c3, _ = edges(kf, set(kf))
    _, c5, _ = edges({"m/src/x/a/Url.kt": "package x.a\nimport x.a.Url.Companion.me\n" + kf["m/src/x/a/Url.kt"][12:]}, set(kf))
    check("Kotlin: dosya kendi Companion'ini import ederse cozulmus sayilir", c5["K"] == 1 and c5["cozulemeyen"] == 0)
    check("Kotlin: Companion uyesi sinif dosyasina; ust duzey fonksiyon ve ozellik bildiren dosyaya; bildirilmeyen cozulemeyen",
          e3 == {("m/src/b/Use.kt", "m/src/a/Url.kt"), ("m/src/b/Use.kt", "m/src/a/util/-Util.kt")} and c3["K"] == 3
          and c3["cozulemeyen"] == 1 and c3["taninmayan"] == 0)
    print(f"\n{sum(ok)}/{len(ok)} gecti")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv else 0)
