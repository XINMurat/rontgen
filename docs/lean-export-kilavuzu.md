# Lean export ve matematiksel geçiş kılavuzu (tam metin)

Skill içindeki kısa hali: `skill/rontgen/references/lean-export.md`.

## Bildirim düzeyinde açıklamalar ve export kanıtı

Kaynakta görünmeyen üretilmiş bildirimleri veya elaboration sonrası bağımlılıkları açıklamak için bu ek yolu kullanın. Normal kaynak/import ölçümü bundan bağımsızdır; Lean kurulumu ya da export indirmesi her Röntgen çalışmasının koşulu değildir.

### Kanıt modeli

- Kaynak kanıtı: commit + repo içi yol + satır/aralık + dosya hash'i.
- Export kanıtı: yayın adresi + doğrulanmış SHA-256 + format/Lean sürümü + tam bildirim adı + tip/gövde ifade kimlikleri + sorgu aracı sürümü/hash'i.
- Üretilmiş bir bildirimde kaynak satırı yoksa export kanıtını koruyun; satır uydurmayın.
- Referansın gözlenmesi, açıklamasının doğru olduğu veya ispatın yeniden doğrulandığı anlamına gelmez. Açıklama yorumu ve ikinci okuyucu durumu ayrı alanlardır.
- Dosya importu, tip referansı, ispat gövdesi referansı ayrı kenar türleridir. Kaynak adı/namespace eşleşmesi anlamsal eşdeğerlik değildir.
- Tam indeksleme, sorgulanan bildirim sayısı, kayıtlı kaynak okuması ve çekirdek doğrulaması ayrı ölçülerdir. Export sorgularını okunan.tsv'ye eklemeyin. Gerçekten açılan kaynak aralıklarını açıldıkları sırada kaydedin.

### Ortak veri ve pano

Opsiyonel girdi: `<docs>/lean-export/bildirimler.json`, şema: `schemas/bildirimler.schema.json`. `pano.py --docs <docs>` bu dosyayı bulursa bildirim bölümünü ekler. İçe aktarma metriği değişmez. Bölüm TR/EN kartları, tip/gövde filtresi, seçili bildirimin doğrudan komşuları ve sorgulanmamış hedefleri gösterir. Matematiksel rol sınıflamasını yalnız isimden otomatik türetmeyin.

`python scripts/dogrula.py --schema bildirimler <dosya>` biçimi kontrol eder. `scripts/bildirim.py:validate` kenarların ham referanslarla eşitliğini, frontier ve sayaç tutarlılığını kontrol eder. Bilinmeyen şema veya tutarsız veride pano üretimini durdurun.

Bir kart: ifade/özet, varsayımlar, sonuç, zincirdeki rol, açık soru, kaynak veya export dayanağı, ikinci okuyucu durumu ve sonraki okuma bağlantıları içerir. Ham tip/gövde referansları ayrıntıda korunur. İfade özetini tam Lean tipi olarak sunmayın. Universe veya binder bilgisi atlanıyorsa belirtin.

### Kılavuz şablonu

1. İnceleme tarihi, kaynak commit'i ve export kimliği.
2. Önceki kaynak okuma turlarıyla yeni export turlarını eşleyen tablo.
3. Aynı ortak veriden üretilmiş bildirim kartları.
4. Kaynak tanımlarına bağlı kavram sözlüğü; tanımın açılmadığı sınırları belirtin.
5. Konu bazında ikinci okuyucu durumu ve açık sorular.

### Kabul ölçütleri

Ana sonuç, ara teorem ve üretilmiş yardımcı bildirim üzerinde kullanıcı şunları bulabilmeli: ne söylüyor; hangi girdileri kullanıyor; hangi bilgi henüz bilinmiyor. Sorgulanmamış düğüm yaprak gibi gösterilmemeli. İkinci okuyucu yapılmadığında görünür olmalı. Dil değişimi ve dar ekran denenmeli. Bunun bir kullanılabilirlik başarısı olduğunu söylemek için ayrıca gerçek okuyucu deneyi gerekir.

Matematiksel bir çıkarımın nedenini açıklamak için aşağıdaki geçiş bölümünü şablonunu kullanın; bağımlılık kartıyla yetinmeyin.

## Matematiksel geçiş açıklamaları

Bildirim grafiği bir matematiksel geçişi açıklamaya yetmediğinde kullanın. Kaynak/terim izini değiştirmeden açıklama katmanı ekleyin.

Her geçiş için: nesnelerin anlamı, tam varsayımlar, nicem sırası, giriş bağıntısı, çıkış bağıntısı, kullanılan lemma, kısa gerekçe, kaynak satırı/hash ve açık kalan alt ispatlar kaydedilir. İsim eşleşmesi mekanizma sayılmaz. Girdi sayısı veya sabit referansı sayısı matematiksel adım sayısı değildir.

Asimptotik argümanda hangi sabitin hangi değişkene bağlı olduğunu yazın. Pencerelerdeki bir sınırı bütün büyük değerlere genişletmeyin. Yardımcı göstergelerin eşitliğini veya dönüşümünü ayrı adım olarak izleyin. Örnek parametreler yalnız öğretici örnektir; Lean doğrulaması yerine geçmez.

Opsiyonel pano girdisi `<docs>/lean-export/gecisler.json`: schema_version=1, iki dilli title/status, cards listesi; her kart id, title, inputs, result, reason, open, source(path,line,sha256), evidence ve review taşır. Kartlar kaynak okuması ile export gözlemini karıştırmamalı. Ayrıntılı anlatım MATEMATIKSEL-GECIS.md içinde tutulabilir. İsteğe bağlı alanlar: route (rota kart kimlikleri), question ve limits (iki dilli; başlangıç sorusu ve sınır cümlesi), route_doc, route_doc_label ve math_doc (belge yolları). `bildirimler.json` yoksa pano yalnız rotayı ve kartları gösterir; bildirim gezgini ve onun sekmesi çıkmaz. Export sorgulanmamış bir kaynak okuması için budur; bildirim verisi uydurulmaz.

Okuma iskeleti: `python skill/rontgen/scripts/okuma_iskeleti.py <docs> --lang tr|en -o TASLAK.md` aynı `gecisler.json` dosyasından
bir okuma kılavuzu taslağı yazar. Rota sırasıyla her kart bir adımdır; girdi ve sonuç kaynak satırıyla **[K]**, gerekçe **[Y]**
(yalnız yazarı gözden geçirdi), açık kalan **[O]** etiketi alır (İngilizcede [S]/[I]/[U]). Özet, ispatlanan ifadeler ve
"nasıl yapıldı" bölümleri YAPILACAK olarak bırakılır; taslak hiçbir okuyucuda sınanmadığını kendisi söyler. Taslak kılavuz değildir:
yazar boşlukları doldurur, atıfları denetler ve sonucu bir okuyucu turunda sınar.

Bağlam paketi: `python skill/rontgen/scripts/baglam_paketi.py <src-kökü> <dosya> [--kinds def,structure,…] [--max N] -o PAKET.md`
bir dosyanın kullandığı ve projede başka yerde bildirilen adları toplar: her biri için yer (yol:satır), tür, belge yorumu ve `:=` ya da
`where`'e kadar imza; ispat gövdesi yok. Eşleme yalnız ada göre yapılır (Lean ile çözümlenmez); birden çok bildirime uyan kısa adlar
"belirsiz" diye adaylarıyla listelenir, kök dışındaki adlar (ör. Mathlib) çözülmez. Bir okuyucuya ya da çevirmene dosyanın yanında
verilir: dosya dışında tanımlı nesneler tahminle kurulmasın diye. Paket kaynaktan alıntı içerir; lisansı izin vermiyorsa yayımlanmaz.
Betik Lean dışındaki dillerde de çalışır: C/C++ (`.c .h .cc .cpp .cxx .hpp .hh`), Rust (`.rs`), Go (`.go`), Java/Kotlin/Scala
(`.java .kt .kts .scala`). Bildirimler Röntgen'in dil modüllerinden (C, Rust) ya da basit kalıplardan (Go, JVM) çıkar; imza gövdenin
başladığı `{` ya da `;` işaretinde kesilir. Tür sınaması yok: aşırı yüklenmiş ya da aynı adlı bildirimler "belirsiz" listesine düşer.

Tekrar deneyinde önceki makale, girdiler, sorular ve dış karşılaştırma tabanı sabitlenir. Yeni açıklama önce üretilir, ardından yeni makale yazılır. Ek kaynak okuması, yazarın öğrendikleri ve skill değişimi ayrıştırılamıyorsa nedensel fayda iddiası yapılmaz. Bağımsız okuyucu yoksa anlama olasılığı veya başarı yüzdesi raporlanmaz.

### Kalan açıklama boşluklarını kapatma

- Bir sembolü açıklarken tanımına kadar inin: ölçülen nesne, işaret, ağırlık, düzeltme terimi ve sınırın mutlak değer mi tek taraflı mı olduğu. Aynı adlı nesneler arasında eşitlik/eşdeğerlik kanıtını ayrıca gösterin.
- Sayısal sabit için üç ayrı soru tutun: hangi eşitsizlikte kullanılıyor, hangi önceki tahmin onu gerektiriyor, optimal mi? Kullanımın bulunması minimalite veya yazar niyetini kanıtlamaz.
- Toplamdan tekil davranış çıkarılıyorsa iptal ihtimalini inceleyin. Pozitiflik, ortak çarpan veya başka bir iptalsizlik gerekçesi kaynakta görülmeden “kutup vardır” diye atlamayın.
- Durum ayrımlarını ayrı anlatın; bir dalın okunması tüm lemmayı açıklamak sayılmaz. Kısa oran/ölçek hesabı verin ve çağrılan açık alt lemmaları adlandırın.
- Açıklık durumu: yerel mekanizma açıklandı / kuruluş kısmi / bağımsız doğrulama yapılmadı. Önceki açık kaydını yeni bulguya göre güncelleyin; eski deney girdisini önce arşivleyin.
- Tekrar ölçümünde eski soruyu yeni bulguya uydurmayın. Örneğin analitik büyüklüğün tanımı, sorunun istediği kohomolojik büyüklük hâlâ eksikse tam puan için yeterli değildir. Ölçek tavanındaki kazanımı nitel raporlayın.

### Sözleşmeler ve dönüşümler

- Uzunluk/sayım toplamlarında indeks aralığını (özellikle açık uç), ağırlığı, sonlu küme nicemini ve sonsuz değer olasılığını açık yazın. Bir `toNat` dönüşümünü sonluluk kanıtı saymayın; ayrı sonluluk koşulunu bulun.
- Varlık içeren bir veri sözleşmesini açarken alanları, eşitlikleri ve nicel sınırları ayırın. Alan tanımı, onu üreten lemma ve onu tüketen lemma üç ayrı kanıt bağlantısıdır; boş üretici bağlantısını kapanmış göstermeyin.
- İntegral dönüşümünde bölgeyi, değişken değişimini/Jacobianı, toplam-integral değişiminin dayanağını yazın. Ana dal ile istisnai dal farklıysa düzenlenen fonksiyonu asıl fonksiyonla karıştırmayın.

### Paket taşıma ve ilerleme ölçümü

- Bir sözleşme başka bir paketten üretiliyorsa doğrudan taşınan alanları, yeniden yazılan eşitlikleri ve yeni kanıtlanan yan koşulları ayrı kaydedin. Doğrudan üretici ile transitif temel ispatı aynı tamamlanma düzeyine koymayın.
- Birçok “yeterince büyük” sonucunu birleştirirken ortak eşik tarifini ve sabitlerin hangi seçimlerden sonra sabitlendiğini gösterin.
- Kaynakta bulunan çağrı zincirini matematiksel semantik açıklamanın yerine koymayın. Yeni bilgi yalnız zaten tavanda puanlanan bir soruyu derinleştiriyorsa puanları değiştirmeyin; kapanan yerel boşluk ve kalan alt ispatı ayrıca raporlayın.

### Tahminlerin iç adımları

- Yardımcı lemmanın görevi yalnız yeniden indeksleme veya eşitlikle taşıma ise bunu yeni temel tahmin olarak sunmayın. Girdi eşitsizliğinin temel kaynağını açık bırakın.
- Toplam hata hesabında tekil hatayı, indeks kümesinin boyutunu ve üçgen eşitsizliğini gösterin; ortaya çıkan katsayıyı kaynağına bağlayın.
- Eşitsizlik birleştirmelerinde çarpanların işaret koşullarını kaydedin. Adından çıkarım yapmayın: örneğin “Count” bir tam sayı sayımı yerine logaritmik sınırlar sözleşmesi olabilir.

### Doğrusal olmayan ara terimler

- Logaritma/bölme içeren bir sınırda sıfır dalını ayrı gösterin; Lean'in toplam tanımlı işlemini geleneksel kâğıt gösterimine sessizce taşımayın.
- Ağırlıklı ortalama adımında ağırlık işaretini, paydanın pozitifliğini ve boş olmama koşulunu belirtin. Supremum adımını ortalama adımından ayırın.
- Son otomasyon satırından önce kullanılan ara eşitsizlikleri ve ana terim eşitliğini gösterin. Yerel birleşimin açıklanması ile girdi geometrisinin ispatını ayrı tamamlanma düzeylerinde tutun.

### Kapanış sınırı ve yeni okuyucu soruları

Yeni soru havuzunu tarihsel puanlamadan ayrı sürümleyin; eski turları yeni ölçüte göre sessizce yeniden puanlamayın. Soru adayı gerçek okuyucuda gözlenmiş davranış değildir. Bir açık için yerel tamamlanma ölçütünü yazın; doğrudan üreticinin açıklanmasını transitif temel ispatların kapanması saymayın. Yeni bağımlılıkları mevcut açık sınırına ekleyin ve paydanın değişimini görünür tutun.

### Görev temelli okuyucu referansı

Önce soruları, boyutları ve aktarım görevini sabitleyin. Başlangıç cevabından sonra belgedeki eksiklere müdahale edin. Güncel kısa rota ile tarihsel açıklama eklerini ayırın; eski açık notlarını güncel durum gibi sunmayın. Tanımı eksik nesne için rol veya tip açıklamasını tam geometrik anlam yerine koymayın. Öğretici karşımodelin gerçek ispat örneği olmadığını belirtin. Yüksek başlangıç performansında artış uydurmayın; cevabın belgeye dayanması ve bilinmeyeni doğru belirtmesi ayrı değerlendirilir.

### Filtrelenen toplamların nesne açıklaması

Bir soyut veri alanını açıklarken onu dolduran model atamasını ve gerçek alan türünün tanımını birlikte izleyin; aynı adlı başka bir tanımdan eşitlik çıkarmayın. Filtre hangi terimi sıfırlıyor, hangisini koruyor açıkça yazın. Formülün bulunması ile girdilerin temel geometrik anlamının açıklanmasını ayrı değerlendirin. Öğretici sayısal örnek için bütün ispat koşullarını sağlayan gerçek örnek iddiasında bulunmayın.

### Koşullu alan üretimi

Alan eşitliğini taşırken destek, sınıf, indeks ve ölçek koşullarını birlikte yazın. Sözleşme alanı, doğrudan alan ataması ve sözleşmeyi kanıtlayan lemma ayrı kanıt duraklarıdır. Seçilen kümenin boşalması ile tüm toplamın sıfırlanmasını karıştırmayın; tamamlayıcı küme toplamını da izleyin. Doğrudan üretici bulunması nihai ailenin bütün önkoşullarının açıklanması değildir.
