#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rontgen -- what changed between two measurements of the same repository.

The core is re-run at each phase close; until now the two reports were compared
by eye. This reads two output folders (each with yapi.json, and rontgen.json
when it is there) and writes fark.md / fark.json: modules that appeared, went
or changed size, [K] edges gained and lost, cycles opened and closed, import
counts per language, files that crossed the size budget.

It compares measurements, not code: a module that was renamed shows as one
gone and one new, and a different `module_depth` or exclusion list between the
two runs makes the comparison meaningless -- that case is reported, not hidden.

    python scripts/fark.py --eski olcum-1 --yeni olcum-2 --out olcum-2
    python scripts/fark.py --self-test
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dil  # noqa: E402

LANG_KEYS = ("lean", "python", "web", "rust", "go", "java", "csharp", "ozel")
COUNT_KEYS = ("K", "dis", "belirsiz", "cozulemeyen", "taninmayan")


def load(folder: str, name: str):
    try:
        with io.open(os.path.join(folder, name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def compare(old: dict, new: dict, old_r=None, new_r=None) -> dict:
    """old / new = yapi.json contents; old_r / new_r = rontgen.json contents or None."""
    om, nm = old["modules"], new["modules"]
    sized = [{"module": m, "old": om[m]["lines"], "new": nm[m]["lines"], "delta": nm[m]["lines"] - om[m]["lines"]}
             for m in om if m in nm and om[m]["lines"] != nm[m]["lines"]]

    def k_edges(r):
        return {(e["from"], e["to"]) for e in r["edges"] if e["tier"] == "K"}

    def cyc(r):
        return {tuple(sorted(c)) for c in r["cycles"]}

    langs = {}
    for k in LANG_KEYS:
        a, b = (old.get(k) or {}).get("uses"), (new.get(k) or {}).get("uses")
        if a or b:
            row = {c: [(a or {}).get(c), (b or {}).get(c)] for c in COUNT_KEYS if c in (a or {}) or c in (b or {})}
            if any(x != y for x, y in row.values()):
                langs[k] = row
    out = {
        "comparable": old.get("depth") == new.get("depth") and old.get("weak_edge") == new.get("weak_edge"),
        "settings": {"depth": [old.get("depth"), new.get("depth")], "weak_edge": [old.get("weak_edge"), new.get("weak_edge")]},
        "modules_added": sorted(set(nm) - set(om)), "modules_removed": sorted(set(om) - set(nm)),
        "modules_resized": sorted(sized, key=lambda x: (-abs(x["delta"]), x["module"]))[:20],
        "lines": [sum(v["lines"] for v in om.values()), sum(v["lines"] for v in nm.values())],
        "files": [sum(v["files"] for v in om.values()), sum(v["files"] for v in nm.values())],
        "edges_added": sorted(k_edges(new) - k_edges(old)), "edges_removed": sorted(k_edges(old) - k_edges(new)),
        "cycles_opened": sorted(cyc(new) - cyc(old)), "cycles_closed": sorted(cyc(old) - cyc(new)),
        "edge_counts": [old["edge_counts"], new["edge_counts"]], "imports": langs,
        "import_gap": sorted(f for f, v in (new.get("import_check") or {}).items() if v["uyari"]),
    }
    if old_r and new_r:
        of, nf = old_r.get("files", {}), new_r.get("files", {})
        budget = new_r.get("thresholds", {}).get("max_file_lines", 600)
        out["files_added"], out["files_removed"] = len(set(nf) - set(of)), len(set(of) - set(nf))
        out["over_budget_new"] = sorted(p for p, v in nf.items() if v["lines"] > budget and of.get(p, {"lines": 0})["lines"] <= budget)
        out["over_budget_gone"] = sorted(p for p, v in of.items() if v["lines"] > budget and p in nf and nf[p]["lines"] <= budget)
        grown = [(nf[p]["lines"] - of[p]["lines"], p) for p in nf if p in of and nf[p]["lines"] != of[p]["lines"]]
        out["files_grown"] = [{"path": p, "delta": d} for d, p in sorted(grown, key=lambda x: (-abs(x[0]), x[1]))[:10]]
    return out


def render(d: dict, old_name: str, new_name: str) -> str:
    def sign(n):
        return f"+{n}" if n > 0 else str(n)

    def arrow(e):
        return f"`{e[0]}` → `{e[1]}`"

    o = [f"# Fark — {old_name} → {new_name}", "", "Iki olcum karsilastirildi; kod degil. Yeniden adlandirilan bir modul, biri giden biri gelen "
         "iki modul olarak gorunur.", ""]
    if not d["comparable"]:
        o += [f"> **Karsilastirma guvenilmez:** iki olcumun ayarlari farkli (module_depth {d['settings']['depth'][0]} → "
              f"{d['settings']['depth'][1]}, weak_edge {d['settings']['weak_edge'][0]} → {d['settings']['weak_edge'][1]}). "
              "Asagidaki farklarin bir kismi koddan degil ayardan gelir.", ""]
    if d["import_gap"]:
        o += ["> **Uyari — import okuma acigi** yeni olcumde suruyor: " + ", ".join(d["import_gap"]) + ". Bag farklari eksik olabilir.", ""]
    ec = d["edge_counts"]
    o += ["## Ozet", "", "| | Once | Sonra | Fark |", "|---|---|---|---|",
          f"| Kaynak dosya | {d['files'][0]} | {d['files'][1]} | {sign(d['files'][1] - d['files'][0])} |",
          f"| Satir | {d['lines'][0]} | {d['lines'][1]} | {sign(d['lines'][1] - d['lines'][0])} |",
          f"| `[K]` modul bagi | {ec[0]['K']} | {ec[1]['K']} | {sign(ec[1]['K'] - ec[0]['K'])} |",
          f"| `[H]` modul bagi | {ec[0]['H']} | {ec[1]['H']} | {sign(ec[1]['H'] - ec[0]['H'])} |", ""]
    o += ["## Donguler `[K]`", ""]
    o += [f"- **acildi:** {' ↔ '.join(c)}" for c in d["cycles_opened"]] + [f"- kapandi: {' ↔ '.join(c)}" for c in d["cycles_closed"]]
    o += ([] if d["cycles_opened"] or d["cycles_closed"] else ["Dongulerde degisiklik yok."]) + [""]
    o += ["## Moduller", ""]
    if d["modules_added"]:
        o += ["Yeni: " + ", ".join(f"`{m}`" for m in d["modules_added"][:30]) + (" …" if len(d["modules_added"]) > 30 else ""), ""]
    if d["modules_removed"]:
        o += ["Giden: " + ", ".join(f"`{m}`" for m in d["modules_removed"][:30]) + (" …" if len(d["modules_removed"]) > 30 else ""), ""]
    if d["modules_resized"]:
        o += ["| Modul | Once | Sonra | Fark |", "|---|---|---|---|"]
        o += [f"| `{x['module']}` | {x['old']} | {x['new']} | {sign(x['delta'])} |" for x in d["modules_resized"]] + [""]
    if not (d["modules_added"] or d["modules_removed"] or d["modules_resized"]):
        o += ["Modullerde degisiklik yok.", ""]
    o += ["## Modul baglari `[K]`", ""]
    if d["edges_added"]:
        o += [f"Yeni {len(d['edges_added'])} bag: " + "; ".join(arrow(e) for e in d["edges_added"][:20])
              + (" …" if len(d["edges_added"]) > 20 else ""), ""]
    if d["edges_removed"]:
        o += [f"Giden {len(d['edges_removed'])} bag: " + "; ".join(arrow(e) for e in d["edges_removed"][:20])
              + (" …" if len(d["edges_removed"]) > 20 else ""), ""]
    if not (d["edges_added"] or d["edges_removed"]):
        o += ["Baglarda degisiklik yok.", ""]
    if d["imports"]:
        o += ["## Import sayilari", "", "Yalniz degisen diller. Bicim: once → sonra.", "", "| Dil | " + " | ".join(COUNT_KEYS) + " |",
              "|---|" + "---|" * len(COUNT_KEYS)]
        o += [f"| {k} | " + " | ".join(f"{v[c][0]} → {v[c][1]}" if c in v else "-" for c in COUNT_KEYS) + " |"
              for k, v in d["imports"].items()] + [""]
    if "files_added" in d:
        o += ["## Dosyalar", "", f"Yeni {d['files_added']} dosya, giden {d['files_removed']} dosya.", ""]
        if d["over_budget_new"]:
            o += ["**Boyut butcesini yeni asan:** " + ", ".join(f"`{p}`" for p in d["over_budget_new"][:15]), ""]
        if d["over_budget_gone"]:
            o += ["Butcenin altina inen: " + ", ".join(f"`{p}`" for p in d["over_budget_gone"][:15]), ""]
        if d["files_grown"]:
            o += ["En cok degisen: " + ", ".join(f"`{x['path']}` ({sign(x['delta'])})" for x in d["files_grown"]), ""]
    return "\n".join(o) + "\n"


def self_test() -> int:
    ok = []

    def check(name, cond):
        ok.append(cond); print(("ok   " if cond else "FAIL ") + name)

    def y(mods, edges, cycles, k, depth=2):
        return {"depth": depth, "weak_edge": 2, "modules": {m: {"files": 1, "lines": n} for m, n in mods.items()},
                "edges": [{"from": a, "to": b, "tier": t} for a, b, t in edges], "cycles": cycles,
                "edge_counts": {"K": sum(1 for e in edges if e[2] == "K"), "H": sum(1 for e in edges if e[2] == "H"), "H_weak": 0},
                "lean": {"uses": {"K": k, "dis": 4, "cozulemeyen": 0, "taninmayan": 0}},
                "import_check": {"lean": {"kaba": 9, "okunan": k, "uyari": k < 8}}}

    a = y({"a": 100, "b": 50, "eski": 10}, [("a", "b", "K"), ("eski", "a", "K"), ("a", "eski", "H")], [], 3)
    b = y({"a": 140, "b": 50, "yeni": 30}, [("a", "b", "K"), ("b", "a", "K"), ("yeni", "a", "K")], [["b", "a"]], 9)
    ra = {"thresholds": {"max_file_lines": 100}, "files": {"a/x": {"lines": 90}, "b/y": {"lines": 50}, "eski/z": {"lines": 10}}}
    rb = {"thresholds": {"max_file_lines": 100}, "files": {"a/x": {"lines": 130}, "b/y": {"lines": 50}, "yeni/w": {"lines": 30}}}
    d = compare(a, b, ra, rb)
    check("moduller: yeni, giden, buyuyen", d["modules_added"] == ["yeni"] and d["modules_removed"] == ["eski"]
          and d["modules_resized"] == [{"module": "a", "old": 100, "new": 140, "delta": 40}])
    check("baglar: yalniz [K], eklenen ve giden", d["edges_added"] == [("b", "a"), ("yeni", "a")] and d["edges_removed"] == [("eski", "a")])
    check("donguler: acilan dongu sirasindan bagimsiz", d["cycles_opened"] == [("a", "b")] and d["cycles_closed"] == [])
    check("import sayilari: yalniz degisen sutun degisik gorunur", d["imports"]["lean"]["K"] == [3, 9] and d["import_gap"] == [])
    check("dosyalar: butceyi yeni asan, en cok degisen", d["over_budget_new"] == ["a/x"] and d["files_grown"] == [{"path": "a/x", "delta": 40}]
          and (d["files_added"], d["files_removed"]) == (1, 1))
    md = render(d, "once", "sonra")
    check("rapor: dongu, bag ve butce yazilir", "**acildi:** a ↔ b" in md and "`b` → `a`" in md and "yeni asan:** `a/x`" in md
          and "| lean | 3 → 9 |" in md and "guvenilmez" not in md)
    check("ayar farki: karsilastirma guvenilmez diye yazilir", "guvenilmez" in render(compare(a, y({"a": 1}, [], [], 9, depth=3)), "o", "s"))
    check("ayni olcum: degisiklik yok", "Modullerde degisiklik yok." in render(compare(a, a), "o", "s"))
    en = dil.cevir(md, "en")
    check("EN: basliklar cevrilir", "## Summary" in en and "**opened:**" in en and dil.leftover(en) == 0)
    print(f"\n{sum(ok)}/{len(ok)} gecti")
    return 0 if all(ok) else 1


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--eski", help="onceki olcumun cikti dizini (yapi.json)")
    p.add_argument("--yeni", help="sonraki olcumun cikti dizini (yapi.json)")
    p.add_argument("--out", help="fark.md ve fark.json buraya yazilir; verilmezse ekrana")
    p.add_argument("--lang", default="tr-ascii", help="rapor dili: tr-ascii (varsayilan), tr, en")
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test:
        return self_test()
    if not (a.eski and a.yeni):
        p.error("--eski ve --yeni gerekli")
    old, new = load(a.eski, "yapi.json"), load(a.yeni, "yapi.json")
    if not old or not new:
        print(f"olculmedi: yapi.json okunamadi ({a.eski if not old else a.yeni}); once yapi.py calistirilmali"); return 2
    d = compare(old, new, load(a.eski, "rontgen.json"), load(a.yeni, "rontgen.json"))
    md = dil.cevir(render(d, os.path.basename(os.path.normpath(a.eski)), os.path.basename(os.path.normpath(a.yeni))), a.lang)
    if not a.out:
        print(md); return 0
    os.makedirs(a.out, exist_ok=True)
    with io.open(os.path.join(a.out, "fark.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    with io.open(os.path.join(a.out, "fark.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print(f"yazildi: {os.path.join(a.out, 'fark.md')} ve fark.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
