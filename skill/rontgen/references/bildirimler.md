# Bildirim düzeyinde açıklamalar ve export kanıtı

Kaynakta görünmeyen üretilmiş bildirimleri veya elaboration sonrası bağımlılıkları açıklamak için bu ek yolu kullanın. Normal kaynak/import ölçümü bundan bağımsızdır; Lean kurulumu ya da export indirmesi her Röntgen çalışmasının koşulu değildir.

## Kanıt modeli

- Kaynak kanıtı: commit + repo içi yol + satır/aralık + dosya hash'i.
- Export kanıtı: yayın adresi + doğrulanmış SHA-256 + format/Lean sürümü + tam bildirim adı + tip/gövde ifade kimlikleri + sorgu aracı sürümü/hash'i.
- Üretilmiş bir bildirimde kaynak satırı yoksa export kanıtını koruyun; satır uydurmayın.
- Referansın gözlenmesi, açıklamasının doğru olduğu veya ispatın yeniden doğrulandığı anlamına gelmez. Açıklama yorumu ve ikinci okuyucu durumu ayrı alanlardır.
- Dosya importu, tip referansı, ispat gövdesi referansı ayrı kenar türleridir. Kaynak adı/namespace eşleşmesi anlamsal eşdeğerlik değildir.
- Tam indeksleme, sorgulanan bildirim sayısı, kayıtlı kaynak okuması ve çekirdek doğrulaması ayrı ölçülerdir. Export sorgularını okunan.tsv'ye eklemeyin. Gerçekten açılan kaynak aralıklarını açıldıkları sırada kaydedin.

## Ortak veri ve pano

Opsiyonel girdi: `<docs>/lean-export/bildirimler.json`, şema: `schemas/bildirimler.schema.json`. `pano.py --docs <docs>` bu dosyayı bulursa bildirim bölümünü ekler. İçe aktarma metriği değişmez. Bölüm TR/EN kartları, tip/gövde filtresi, seçili bildirimin doğrudan komşuları ve sorgulanmamış hedefleri gösterir. Matematiksel rol sınıflamasını yalnız isimden otomatik türetmeyin.

`python scripts/dogrula.py --schema bildirimler <dosya>` biçimi kontrol eder. `scripts/bildirim.py:validate` kenarların ham referanslarla eşitliğini, frontier ve sayaç tutarlılığını kontrol eder. Bilinmeyen şema veya tutarsız veride pano üretimini durdurun.

Bir kart: ifade/özet, varsayımlar, sonuç, zincirdeki rol, açık soru, kaynak veya export dayanağı, ikinci okuyucu durumu ve sonraki okuma bağlantıları içerir. Ham tip/gövde referansları ayrıntıda korunur. İfade özetini tam Lean tipi olarak sunmayın. Universe veya binder bilgisi atlanıyorsa belirtin.

## Rehber şablonu

1. İnceleme tarihi, kaynak commit'i ve export kimliği.
2. Önceki kaynak okuma turlarıyla yeni export turlarını eşleyen tablo.
3. Aynı ortak veriden üretilmiş bildirim kartları.
4. Kaynak tanımlarına bağlı kavram sözlüğü; tanımın açılmadığı sınırları belirtin.
5. Konu bazında ikinci okuyucu durumu ve açık sorular.

## Kabul ölçütleri

Ana sonuç, ara teorem ve üretilmiş yardımcı bildirim üzerinde kullanıcı şunları bulabilmeli: ne söylüyor; hangi girdileri kullanıyor; hangi bilgi henüz bilinmiyor. Sorgulanmamış düğüm yaprak gibi gösterilmemeli. İkinci okuyucu yapılmadığında görünür olmalı. Dil değişimi ve dar ekran denenmeli. Bunun bir kullanılabilirlik başarısı olduğunu söylemek için ayrıca gerçek okuyucu deneyi gerekir.

Matematiksel bir çıkarımın nedenini açıklamak için [matematiksel-gecis.md](matematiksel-gecis.md) şablonunu kullanın; bağımlılık kartıyla yetinmeyin.
