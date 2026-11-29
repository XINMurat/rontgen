---
title: "Röntgen — examples / örnekler"
description: "Röntgen's one-page output on real codebases: two Lean 4 formalisations of one proof, Rust and Go."
---

# Röntgen

<div id="pane-en" markdown="1">

## See it on real code

Each page below is one `pano.html` exactly as `pano.py` wrote it: one file, no network, a TR / EN switch. They carry
counts and module and file names, never source code, and each project keeps its own licence.

| Project | Language | Size | Page |
|---|---|---|---|
| riemann-lean | Lean 4 | 175,187 files, 17.5 million lines | [open →](ornekler/riemann-lean.html) |
| grh-lean (shortened proof) | Lean 4 | 805 files, 477,000 lines | [open →](ornekler/grh-lean.html) |
| helix | Rust | 296 files | [open →](ornekler/helix.html) |
| esbuild | Go | 196 files | [open →](ornekler/esbuild.html) |

The Lean page maps the structure of a release that claims a proof of the Riemann Hypothesis, and carries six reading
rounds: about 1,200 lines from `Main.lean` down to the Galois row and the proof of the window bound, eight module notes (in
Turkish), every sentence cited. A blind second reader held 11 of 12 for round 1 and 11 of 12 for rounds 2–6. It says nothing about whether the proof holds.

The grh-lean page is the shortened rewrite of the same proof, read on a separate path: a reading route of eight steps and
seven deeper cards, each pinned to a source line, from six reading rounds of about 1,500 lines. It has no declaration
explorer, because no export was queried for it. The [case study](https://xinmurat.github.io/case-study-lean-reader.html)
compares the two, and the [records](https://xinmurat.github.io/lean-reader/kisa/) are published. It says nothing about whether the proof holds either.

The same output is made for any repository with `python scripts/pano.py --docs rontgen-out --repo .` after `yapi.py`
(and `rontgen.py`, for hotspots). [Back to the overview](./)

</div>

<div id="pane-tr" markdown="1" class="pane-init">

## Gerçek kod üzerinde görün

Aşağıdaki her sayfa, `pano.py`'nin yazdığı haliyle bir `pano.html`: tek dosya, ağ gerekmez, TR / EN düğmesi. Sayılar ve
modül ve dosya adları taşırlar, kaynak kod asla; her proje kendi lisansını korur.

| Proje | Dil | Boyut | Sayfa |
|---|---|---|---|
| riemann-lean | Lean 4 | 175.187 dosya, 17,5 milyon satır | [aç →](ornekler/riemann-lean.html#tr) |
| grh-lean (kısa ispat) | Lean 4 | 805 dosya, 477 bin satır | [aç →](ornekler/grh-lean.html#tr) |
| helix | Rust | 296 dosya | [aç →](ornekler/helix.html#tr) |
| esbuild | Go | 196 dosya | [aç →](ornekler/esbuild.html#tr) |

Lean sayfası, Riemann Hipotezi'nin bir ispatını iddia eden bir yayının yapısını haritalar ve altı okuma turunu taşır:
`Main.lean`'den Galois satırına, onun kaynaklarına ve pencere sınırının kanıtına inen yaklaşık 1.200 satır, sekiz modül notu, her cümle atıflı. Kör ikinci
okuyucu tur 1'de ve tur 2–6'da 12'nin 11'ini doğruladı.
İspatın geçerli olup olmadığı hakkında bir şey söylemez.

grh-lean sayfası aynı ispatın kısa yeniden yazımı; ayrı bir yolda okundu: yaklaşık 1.500 satırlık altı okuma turundan çıkan,
sekiz adımlık bir okuma rotası ve yedi derinlemesine kart, her biri bir kaynak satırına bağlı. Bildirim gezgini yok, çünkü bu
sürüm için export sorgulanmadı. İkisi [vaka çalışmasında](https://xinmurat.github.io/case-study-lean-reader.html#tr) karşılaştırılıyor;
[kayıtlar](https://xinmurat.github.io/lean-reader/kisa/#tr) yayında. Bu sayfa da ispatın geçerliliği hakkında bir şey söylemez.

Aynı çıktı her depo için, `yapi.py`'den (sıcak noktalar için `rontgen.py`'den de) sonra
`python scripts/pano.py --docs rontgen-out --repo .` ile üretilir. [Genel bakışa dön](./#tr)

</div>
