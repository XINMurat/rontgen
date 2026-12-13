#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rontgen -- C#: `using` resolved through the namespaces the repository declares.

Until now C# files were tied only by name ([H]: a type name seen in another
file) and by <ProjectReference> between projects. A `using` names a namespace,
not a file, so one more step is needed to get a file edge:

    using Acme.Billing;          the file may use Acme.Billing's types
    ... new Invoice(...) ...     Invoice is declared in Acme/Billing/Invoice.cs
    -> [K] edge to that file

A type is in reach when its namespace is the file's own, a parent of it, or
one a `using` (or `global using`, anywhere in the repository) names. An alias
`using B = Acme.Billing;` reaches the same way; `using static` and an alias to
a type name the type's namespace.

Counts, per using directive: K (names a namespace declared here and at least
one of its types is used), bos (declared here, none of its types seen in the
file), dis (not declared here), cozulemeyen (shares a root with a namespace
here, but no such namespace). Same-namespace use needs no directive: its edges
are counted in `ayni_ad_alani`. A file that declares no namespace is left to
the name rule ([H]): with nothing declared there is nothing to resolve.

A namespace often spans projects (one repository had a single namespace over
nine), so the namespace alone is not enough: an edge is drawn only into the
file's own project or one it references, directly or through others
(<ProjectReference>), and only when exactly one file in reach declares the
name. Several files in reach (a partial type, a name reused) is `belirsiz`:
counted, no edge.

[H] limits: text patterns, no compiler. A type name that is also a member
name in reach counts as use; `extern alias` and reflection are not read.

    python scripts/cs_dili.py --self-test
"""
from __future__ import annotations

import posixpath
import re
import sys

COMMENT_OR_STRING = re.compile(r'//[^\n]*|/\*.*?\*/|@"(?:""|[^"])*"|"(?:\\.|[^"\\\n])*"', re.S)
USING = re.compile(r"^[ \t]*(global[ \t]+)?using[ \t]+(static[ \t]+)?(?:(\w+)[ \t]*=[ \t]*)?([\w.]+)(?:<[^;\n]*>)?[ \t]*;", re.M)
NAMESPACE = re.compile(r"^[ \t]*namespace[ \t]+([\w.]+)", re.M)
TYPE = re.compile(r"\b(?:class|record(?:[ \t]+(?:class|struct))?|interface|enum|struct)[ \t]+([A-Z]\w*)")
DELEGATE = re.compile(r"\bdelegate[ \t]+[\w<>\[\],.? ]+?[ \t]+([A-Z]\w*)[ \t]*[<(]")
WORD = re.compile(r"\b[A-Z]\w*")
PROJECT_REF = re.compile(r"<ProjectReference\s+Include=\"([^\"]+)\"", re.I)


def declared(text: str) -> tuple:
    """-> (namespaces declared, type names declared). A file with no namespace declares into ''."""
    t = COMMENT_OR_STRING.sub(" ", text)
    return (NAMESPACE.findall(t) or [""]), set(TYPE.findall(t)) | set(DELEGATE.findall(t))


def projects(manifests: dict) -> tuple:
    """{.csproj path: text} -> (project dirs, {dir: dirs it may use, itself and every project it references, transitively})."""
    dirs = {posixpath.dirname(p) or ".": p for p in manifests}
    direct = {}
    for d, p in dirs.items():
        refs = (posixpath.dirname(posixpath.normpath(posixpath.join(d, r.replace("\\", "/")))) or "." for r in PROJECT_REF.findall(manifests[p]))
        direct[d] = {r for r in refs if r in dirs}
    reach = {}
    for d in dirs:
        seen, stack = {d}, [d]
        while stack:
            for r in direct.get(stack.pop(), ()):
                if r not in seen:
                    seen.add(r); stack.append(r)
        reach[d] = seen
    return sorted(dirs, key=len, reverse=True), reach


def edges(files: dict, known, manifests: dict = None) -> tuple:
    """files = {path: text} of .cs files, manifests = {.csproj path: text} -> (edges set, counts, root namespaces)."""
    pdirs, reach = projects(manifests or {})

    def project_of(p):
        return next((d for d in pdirs if d == "." or p.startswith(d + "/")), None)
    types = {}                                          # namespace -> {type name: [files]}
    clean = {p: COMMENT_OR_STRING.sub(" ", t) for p, t in files.items()}
    own = {}
    for p, text in files.items():
        spaces, names = declared(text)
        own[p] = spaces
        for ns in spaces:
            for n in names:
                types.setdefault(ns, {}).setdefault(n, []).append(p)
    roots = {ns.split(".")[0] for ns in types if ns}
    glob = [m.group(4) for t in clean.values() for m in USING.finditer(t) if m.group(1)]
    out = set()
    counts, missed = {"K": 0, "dis": 0, "bos": 0, "cozulemeyen": 0, "belirsiz": 0, "ayni_ad_alani": 0, "satir": 0}, []

    def resolve(target, static):
        if target in types:
            return target
        head = target.rsplit(".", 1)[0] if "." in target else ""
        return head if (static or "." in target) and head in types and target.rsplit(".", 1)[-1] in types[head] else None

    for p, t in clean.items():
        words, mine, vague = set(WORD.findall(t)), project_of(p), set()
        allowed = reach.get(mine)                       # None: no project file above this one, nothing to hold it to

        def link(ns):
            hit = 0
            if not ns:
                return 0                                # no namespace declared: nothing was declared to resolve, stays [H]
            for name in words & set(types.get(ns, ())):
                cand = [q for q in types[ns][name] if allowed is None or project_of(q) in allowed]
                if len(cand) == 1 and cand[0] != p:
                    out.add((p, cand[0])); hit += 1
                elif len(cand) > 1 and p not in cand:   # one name, several files in reach: not resolved, no edge
                    vague.add((ns, name))
            return hit

        for ns in own[p]:                               # own namespace and its parents: no directive needed
            parts = ns.split(".") if ns else []
            for i in range(len(parts), -1, -1):
                counts["ayni_ad_alani"] += link(".".join(parts[:i]))
        for g in glob:
            ns = resolve(g, False)
            if ns is not None:
                link(ns)
        for m in USING.finditer(t):
            counts["satir"] += 1
            ns = resolve(m.group(4), bool(m.group(2)))
            if ns is not None:
                counts["K" if link(ns) or m.group(1) else "bos"] += 1
            elif m.group(4).split(".")[0] in roots:
                counts["cozulemeyen"] += 1; missed.append(f"{p}: using {m.group(4)}")
            else:
                counts["dis"] += 1
        counts["belirsiz"] += len(vague)
    counts["ornek"] = sorted(missed)[:10]
    return out, counts, sorted(roots)[:20]


def self_test() -> int:
    ok = []

    def check(name, cond):
        ok.append(cond); print(("ok   " if cond else "FAIL ") + name)

    files = {
        "Bill/Invoice.cs": "namespace Acme.Billing;\npublic class Invoice { public Tax T; }\npublic delegate void Odendi(Invoice i);\n",
        "Bill/Tax.cs": "namespace Acme.Billing { public record struct Tax(decimal Oran); }\n",
        "Bill/Fis.cs": "namespace Acme.Billing;\npublic class Fis { }\n",
        "Core/Id.cs": "namespace Acme { public struct Id {} }\n",
        "Ship/Box.cs": "namespace Acme.Shipping;\npublic class Box { }\n",
        "App/Usings.cs": "global using Acme.Shipping;\n",
        "App/Run.cs": ("using System;\nusing Acme.Billing;\nusing B = Acme.Billing.Tax;\nusing static Acme.Billing.Invoice;\nusing Acme.Yok;\n"
                       "using Acme.Shipping; // Fis burada yorumda\nnamespace Acme.App;\nclass Run { Invoice i; Id id; Box b;\n"
                       "  void F() { using var s = new Akis(); var x = \"Fis\"; } }\n"),
        "App/Bos.cs": "using Acme.Billing;\nnamespace Acme.App;\nclass Bos { }\n",
    }
    e, c, roots = edges(files, set(files))
    got = {b for a, b in e if a == "App/Run.cs"}
    check("using + kullanilan tip: dosya bagi; ust ad alani ve global using de erisir",
          got == {"Bill/Invoice.cs", "Bill/Tax.cs", "Core/Id.cs", "Ship/Box.cs"})
    check("yorumdaki ve dizgideki ad bag kurmaz; `using var` yonerge sayilmaz", "Bill/Fis.cs" not in got and c["satir"] == 8)
    check("sayilar: K, bos, dis, cozulemeyen ayri", (c["K"], c["bos"], c["dis"], c["cozulemeyen"]) == (5, 1, 1, 1)
          and c["ornek"] == ["App/Run.cs: using Acme.Yok"])
    two = {"A/A.csproj": '<ProjectReference Include="..\\B\\B.csproj" />', "B/B.csproj": "", "C/C.csproj": "",
           }
    fs = {"A/a.cs": "namespace V;\nclass Aa { Bb b; Cc c; Dd d; }\n", "B/b.cs": "namespace V;\nclass Bb { Aa geri; }\n",
          "C/c.cs": "namespace V;\nclass Cc { }\n", "B/d1.cs": "namespace V;\npartial class Dd { }\n",
          "B/d2.cs": "namespace V;\npartial class Dd { }\n"}
    e3, c3, _ = edges(fs, set(fs), two)
    check("proje siniri: basvurulmayan projeye bag yok, ters yone bag yok; cok dosyali ad belirsiz",
          e3 == {("A/a.cs", "B/b.cs")} and c3["belirsiz"] == 1)
    check("ayni ad alani: yonergesiz bag", ("Bill/Invoice.cs", "Bill/Tax.cs") in e and c["ayni_ad_alani"] >= 2 and roots == ["Acme"])
    print(f"\n{sum(ok)}/{len(ok)} gecti")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv else 0)
