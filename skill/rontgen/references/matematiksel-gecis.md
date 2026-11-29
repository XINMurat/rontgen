# Matematiksel geçiş açıklamaları

Bildirim grafiği bir matematiksel geçişi açıklamaya yetmediğinde kullanın. Kaynak/terim izini değiştirmeden açıklama katmanı ekleyin.

Her geçiş için: nesnelerin anlamı, tam varsayımlar, nicem sırası, giriş bağıntısı, çıkış bağıntısı, kullanılan lemma, kısa gerekçe, kaynak satırı/hash ve açık kalan alt ispatlar kaydedilir. İsim eşleşmesi mekanizma sayılmaz. Girdi sayısı veya sabit referansı sayısı matematiksel adım sayısı değildir.

Asimptotik argümanda hangi sabitin hangi değişkene bağlı olduğunu yazın. Pencerelerdeki bir sınırı bütün büyük değerlere genişletmeyin. Yardımcı göstergelerin eşitliğini veya dönüşümünü ayrı adım olarak izleyin. Örnek parametreler yalnız öğretici örnektir; Lean doğrulaması yerine geçmez.

Opsiyonel pano girdisi `<docs>/lean-export/gecisler.json`: schema_version=1, iki dilli title/status, cards listesi; her kart id, title, inputs, result, reason, open, source(path,line,sha256), evidence ve review taşır. Kartlar kaynak okuması ile export gözlemini karıştırmamalı. Ayrıntılı anlatım MATEMATIKSEL-GECIS.md içinde tutulabilir.

Tekrar deneyinde önceki makale, girdiler, sorular ve dış karşılaştırma tabanı sabitlenir. Yeni açıklama önce üretilir, ardından yeni makale yazılır. Ek kaynak okuması, yazarın öğrendikleri ve skill değişimi ayrıştırılamıyorsa nedensel fayda iddiası yapılmaz. Bağımsız okuyucu yoksa anlama olasılığı veya başarı yüzdesi raporlanmaz.

## Kalan açıklama boşluklarını kapatma

- Bir sembolü açıklarken tanımına kadar inin: ölçülen nesne, işaret, ağırlık, düzeltme terimi ve sınırın mutlak değer mi tek taraflı mı olduğu. Aynı adlı nesneler arasında eşitlik/eşdeğerlik kanıtını ayrıca gösterin.
- Sayısal sabit için üç ayrı soru tutun: hangi eşitsizlikte kullanılıyor, hangi önceki tahmin onu gerektiriyor, optimal mi? Kullanımın bulunması minimalite veya yazar niyetini kanıtlamaz.
- Toplamdan tekil davranış çıkarılıyorsa iptal ihtimalini inceleyin. Pozitiflik, ortak çarpan veya başka bir iptalsizlik gerekçesi kaynakta görülmeden “kutup vardır” diye atlamayın.
- Durum ayrımlarını ayrı anlatın; bir dalın okunması tüm lemmayı açıklamak sayılmaz. Kısa oran/ölçek hesabı verin ve çağrılan açık alt lemmaları adlandırın.
- Açıklık durumu: yerel mekanizma açıklandı / kuruluş kısmi / bağımsız doğrulama yapılmadı. Önceki açık kaydını yeni bulguya göre güncelleyin; eski deney girdisini önce arşivleyin.
- Tekrar ölçümünde eski soruyu yeni bulguya uydurmayın. Örneğin analitik büyüklüğün tanımı, sorunun istediği kohomolojik büyüklük hâlâ eksikse tam puan için yeterli değildir. Ölçek tavanındaki kazanımı nitel raporlayın.

## Sözleşmeler ve dönüşümler

- Uzunluk/sayım toplamlarında indeks aralığını (özellikle açık uç), ağırlığı, sonlu küme nicemini ve sonsuz değer olasılığını açık yazın. Bir `toNat` dönüşümünü sonluluk kanıtı saymayın; ayrı sonluluk koşulunu bulun.
- Varlık içeren bir veri sözleşmesini açarken alanları, eşitlikleri ve nicel sınırları ayırın. Alan tanımı, onu üreten lemma ve onu tüketen lemma üç ayrı kanıt bağlantısıdır; boş üretici bağlantısını kapanmış göstermeyin.
- İntegral dönüşümünde bölgeyi, değişken değişimini/Jacobianı, toplam-integral değişiminin dayanağını yazın. Ana dal ile istisnai dal farklıysa düzenlenen fonksiyonu asıl fonksiyonla karıştırmayın.

## Paket taşıma ve ilerleme ölçümü

- Bir sözleşme başka bir paketten üretiliyorsa doğrudan taşınan alanları, yeniden yazılan eşitlikleri ve yeni kanıtlanan yan koşulları ayrı kaydedin. Doğrudan üretici ile transitif temel ispatı aynı tamamlanma düzeyine koymayın.
- Birçok “yeterince büyük” sonucunu birleştirirken ortak eşik tarifini ve sabitlerin hangi seçimlerden sonra sabitlendiğini gösterin.
- Kaynakta bulunan çağrı zincirini matematiksel semantik açıklamanın yerine koymayın. Yeni bilgi yalnız zaten tavanda puanlanan bir soruyu derinleştiriyorsa puanları değiştirmeyin; kapanan yerel boşluk ve kalan alt ispatı ayrıca raporlayın.

## Tahminlerin iç adımları

- Yardımcı lemmanın görevi yalnız yeniden indeksleme veya eşitlikle taşıma ise bunu yeni temel tahmin olarak sunmayın. Girdi eşitsizliğinin temel kaynağını açık bırakın.
- Toplam hata hesabında tekil hatayı, indeks kümesinin boyutunu ve üçgen eşitsizliğini gösterin; ortaya çıkan katsayıyı kaynağına bağlayın.
- Eşitsizlik birleştirmelerinde çarpanların işaret koşullarını kaydedin. Adından çıkarım yapmayın: örneğin “Count” bir tam sayı sayımı yerine logaritmik sınırlar sözleşmesi olabilir.

## Doğrusal olmayan ara terimler

- Logaritma/bölme içeren bir sınırda sıfır dalını ayrı gösterin; Lean'in toplam tanımlı işlemini geleneksel kâğıt gösterimine sessizce taşımayın.
- Ağırlıklı ortalama adımında ağırlık işaretini, paydanın pozitifliğini ve boş olmama koşulunu belirtin. Supremum adımını ortalama adımından ayırın.
- Son otomasyon satırından önce kullanılan ara eşitsizlikleri ve ana terim eşitliğini gösterin. Yerel birleşimin açıklanması ile girdi geometrisinin ispatını ayrı tamamlanma düzeylerinde tutun.

## Kapanış sınırı ve yeni okuyucu soruları

Yeni soru havuzunu tarihsel puanlamadan ayrı sürümleyin; eski turları yeni ölçüte göre sessizce yeniden puanlamayın. Soru adayı gerçek okuyucuda gözlenmiş davranış değildir. Bir açık için yerel tamamlanma ölçütünü yazın; doğrudan üreticinin açıklanmasını transitif temel ispatların kapanması saymayın. Yeni bağımlılıkları mevcut açık sınırına ekleyin ve paydanın değişimini görünür tutun.

## Görev temelli okuyucu referansı

Önce soruları, boyutları ve aktarım görevini sabitleyin. Başlangıç cevabından sonra belgedeki eksiklere müdahale edin. Güncel kısa rota ile tarihsel açıklama eklerini ayırın; eski açık notlarını güncel durum gibi sunmayın. Tanımı eksik nesne için rol veya tip açıklamasını tam geometrik anlam yerine koymayın. Öğretici karşımodelin gerçek ispat örneği olmadığını belirtin. Yüksek başlangıç performansında artış uydurmayın; cevabın belgeye dayanması ve bilinmeyeni doğru belirtmesi ayrı değerlendirilir.

## Filtrelenen toplamların nesne açıklaması

Bir soyut veri alanını açıklarken onu dolduran model atamasını ve gerçek alan türünün tanımını birlikte izleyin; aynı adlı başka bir tanımdan eşitlik çıkarmayın. Filtre hangi terimi sıfırlıyor, hangisini koruyor açıkça yazın. Formülün bulunması ile girdilerin temel geometrik anlamının açıklanmasını ayrı değerlendirin. Öğretici sayısal örnek için bütün ispat koşullarını sağlayan gerçek örnek iddiasında bulunmayın.

## Koşullu alan üretimi

Alan eşitliğini taşırken destek, sınıf, indeks ve ölçek koşullarını birlikte yazın. Sözleşme alanı, doğrudan alan ataması ve sözleşmeyi kanıtlayan lemma ayrı kanıt duraklarıdır. Seçilen kümenin boşalması ile tüm toplamın sıfırlanmasını karıştırmayın; tamamlayıcı küme toplamını da izleyin. Doğrudan üretici bulunması nihai ailenin bütün önkoşullarının açıklanması değildir.
