# Animasyon motoru (Türkçe sürüm)

Bir hikayeden 9:16 animasyon Short çıkaran, kodla çalışan bir motor. Karakterler, kamera, ışık, altyazı ve ses efektleri Python ve ModernGL ile üretilir. Blender yok, elle çizim yok. Sahne kodunu Claude Code ya da Codex yazar, sen karelere bakıp karar verirsin.

## Bu depo nedir

Bu depo, [NoCodeHack'in animation-engine projesinin](https://github.com/nocodehack/animation-engine) Türkçe sürümü. Motoru NoCodeHack yazdı ve Apache 2.0 lisansıyla yayınladı. Bu sürüm o kodun üstüne beş şey ekler. Motorun geri kalanı özgün haliyle duruyor (6f31782 numaralı sürüm). Özgün İngilizce anlatım [README.en.md](README.en.md) dosyasında.

## Bu sürümde ne farklı

| Ek | Ne yapar | Dosya |
| --- | --- | --- |
| Türkçe altyazı | Motorun yazı tipinde ğ, ş ve İ yok, bu harfler boş kutu çıkıyor. `ENGINE_CAPTION_FONT` ile altyazı yazı tipini seçersin. | `engine/export/__init__.py` |
| Kendi sesin | Kaydını senaryoya hizalar, `voice.mp3` ve `words.json` yazar. Bilgisayarında çalışır, ses bir yere gönderilmez. | `araclar/kendi_sesin.py` |
| Duruş ölçümü | Filmin kaç saniye durduğunu sayar. Render gerekmez. | `araclar/olc.py` |
| Kamera ölçümü | Motorun kamera sarsıntısı ölçümünü render beklemeden çalıştırır. | `araclar/kamera.py` |
| Çığ örneği | İki rakip otelin hikayesi: 65 saniye, 18 sahne, 14 satır. Sahne kodu, metin ve kelime saatleri. | `examples/cig/` |

Motor kodunda değişen tek dosya `engine/export/__init__.py`. Değişen her dosyanın başında bunu söyleyen bir not var. Tam liste [NOTICE](NOTICE) dosyasında.

## Kurulum

Boş bir klasörde Claude Code'u aç ve şu satırı yapıştır:

```
Install the animation-engine skill from github.com/mirza-builds/animasyon-motoru and check my setup.
```

Claude depoyu indirir, paketleri kurar ve bilgisayarını kontrol eder. Sonunda bir tablo çıkar: Python, ekran kartı, FFmpeg ve ElevenLabs anahtarı. Son satır uyarı verebilir. Anahtar yalnızca yapay zeka sesi kullanacaksan gerekir. Kurulum bitince Claude Code'da `/animation-engine` yaz.

Elle kurmak istersen:

```
git clone https://github.com/mirza-builds/animasyon-motoru
cd animasyon-motoru
bash install.sh                                          # macOS / Linux
powershell -ExecutionPolicy Bypass -File install.ps1     # Windows
```

Kurulum `.venv` klasörü açar, `requirements.txt` paketlerini kurar ve `python -m engine doctor` komutunu çalıştırır. Aşağıdaki komutlarda `python` yerine `.venv/bin/python` (Windows'ta `.venv\Scripts\python.exe`) kullan.

Gerekenler: Python 3.10 ya da üstü, OpenGL 3.3 destekli bir ekran kartı, Claude Code ya da Codex. Özgün motor Windows'ta denenmişti. Bu sürümdeki örnek Apple M2 işlemcili bir MacBook'ta çalıştırıldı.

## Hızlı başlangıç

Önce motorla gelen altı saniyelik sahneyi dene:

```
python -m engine render examples/quick-test --quality draft
```

Sonra Türkçe örneğe bak. Bu üç komut render beklemez ya da tek kare alır:

```
python -m engine still examples/cig --at 3 26 42
python araclar/olc.py examples/cig
python araclar/kamera.py examples/cig
```

![Çığ örneğinin ilk 18 saniyesi, saniyede bir kare](examples/cig/onizleme-1.jpg)

Örnekte ses dosyası yok. Sesi sen kaydeder ya da üretirsin, yolu [examples/cig/README.md](examples/cig/README.md) dosyasında.

Kendi Short'un için Claude Code'da `/animation-engine` yaz ve doğruluğunu kontrol ettiğin tek bir bilgi ver. Skill sırayla hikayeyi yazar, sesi bağlar, en zor sahneyi tek başına dener ve her adımda senden onay bekler.

Komutlar:

```
python -m engine doctor                                    kurulumu kontrol et
python -m engine still stories/benim --at 1.5 3 6          tek kareler
python -m engine render stories/benim --quality draft      taslak 540p / preview 1080p / final 4K
python -m engine sheet stories/benim/out/draft.mp4         saniyede bir karelik tablo
python -m engine check stories/benim                       kafa, kenar ışığı, ayak, kamera ölçümleri
```

## Türkçe altyazı

Motorun yazı tipi Fredoka. İçinde ğ, ş, Ğ, Ş ve İ yok. "bağırdı" kelimesi "ba□ırdı" çıkar. Çözüm için render'dan önce Türkçe harfleri olan bir yazı tipi dosyası göster:

```
export ENGINE_CAPTION_FONT="/System/Library/Fonts/Supplemental/Verdana Bold.ttf"    # macOS
set ENGINE_CAPTION_FONT=C:\Windows\Fonts\verdanab.ttf                               # Windows
```

Linux'ta DejaVu Sans Bold dosyasının yolunu yaz. Değişken boşsa motor özgün haliyle Fredoka kullanır. Depoya yeni yazı tipi dosyası eklenmedi. macOS'taki Arial Rounded Bold'da da ğ ve ş yok, onu seçme.

Sahne başlığı ve tabela yazıları (`signs`) da aynı yazı tipini kullanır.

## Kendi sesinle

Motorun kendi yolu ElevenLabs: ya sesi orada üretirsin ya da kaydını oraya gönderip kelime saatlerini alırsın. Bu sürümdeki araç aynı işi bilgisayarında yapar:

```
pip install faster-whisper
python araclar/kendi_sesin.py stories/benim kayit.wav
```

Klasörde `script.txt` olmalı. Araç kaydı dinler, her kelimenin saatini bulur ve yazımı senaryodan alır. Okumadığın, fazla söylediğin ya da farklı duyulan yerleri saniyesiyle listeler. `--dene` eklersen dosya yazmaz, yalnızca bu listeyi gösterir. İlk çalıştırmada model iner (medium modeli yaklaşık 1,5 GB). Daha hızlı ama daha az doğru sonuç için `--model small` yaz.

Kaydı önce temizle: tekrarları kes, gürültüyü al. Ses kilitlendikten sonra görüntü sese uyar, ses görüntüye uymaz.

## Ölçüm araçları

Motorun dört ölçümü var: kafa oranı, kenar ışığı, ayak kayması ve kamera sarsıntısı. Hiçbiri görüntünün hikayeye yetişip yetişmediğine bakmaz. Bir film dört ölçümü de geçip saniyelerce aynı kareyi gösterebilir.

`araclar/olc.py` bunu ölçer. Her saniyede kameranın baktığı noktayı hesaplar. Aynı sahnede bu nokta saniyede 0,6 birimden az oynuyorsa o saniye duruyor sayılır. 3 saniye ve üstü duruşları listeler. Çığ örneğinin çıktısı:

```
DURAN: 51-54 sn (3 sn) sahne=araba1
duran toplam: 3 sn | en uzun: 3 sn | kesme sayısı: 17
```

Piksel farkı bu iş için yanlış ölçü. Kar yağarken ve kamera hafifçe kayarken pikseller değişir ama ekrandaki şey aynı kalır.

`araclar/kamera.py` her sahne için motorun kamera ölçümünü yazar. Sınırlar `python -m engine check` ile aynı: izole sarsıntı %5'in altında, izole dönüş 0,1 derecenin altında. Tam render beklemeden sonuç alırsın.

Çığ Short'unda `sel` sahnesinin kamerası şöyle değişti:

| Sürüm | Ne değişti | İzole sarsıntı | Sonuç |
| --- | --- | --- | --- |
| v1 | ilk hali | %15,86 | kaldı |
| v2 | öbür sahneler düzeldi, `sel` aynı | %19,83 | kaldı |
| v3 | ortadaki nokta silindi | %19,83 | kaldı |
| v4 (örnekteki sahne) | dört nokta tek çizgide, eşit aralıkla | %1,36 | geçti |

Dört sürümde de duran süre 3 saniye, kesme sayısı 17 idi.

## Sekiz adımlı hikaye formülü

Formül özgün motordan geliyor. Örnekler çığ hikayesinden.

1. Saçma görünen ama akıllıca olan bir hareket. İlk üç saniye, soru değil görüntü. Adam her sabah kendi otelinin tepesindeki dağa top atıyor.
2. "Bakın" ve tehlikedeki şey, tek nefeste. Vadide iki otel var, kayakçılar her kış birini seçiyor.
3. İnanmayan biri ve bir espri. Muhtar: "Oğlum, bizi gömmeye mi çalışıyorsun?"
4. Daha akıllı görünen rakip. Kalabalık onu seçer. Karşı otel topu, zili, kapı çarpmayı yasaklıyor ve müşteriler köprüden ona geçiyor.
5. Tırmanış, iki üç görüntüyle. Dokunulmamış pist, sonra elli yılın en büyük tipisi.
6. Felaket rakibin başına gelir ve ekranda görünür. Tek bir kayakçı dönüyor, dağ iniyor, şık otelden bir baca kalıyor.
7. "Bir dakika, nasıl yani?" ve gerçek mekanizma, evdeki bir eşyayla. Arabanın tavanındaki kar: her sabah süpürürsen bir avuç, bir hafta bırakırsan ilk frende ön cama iner.
8. Baştaki bir ayrıntıya dönen son cümle. Topun ipini artık muhtar çekiyor. "Hâlâ pijamayla."

Süre 55-65 saniye. Hikayede neyin gerçek, neyin uydurma olduğunu ayrı yazdır.

## Sık yapılan hatalar

Hepsi çığ Short'u yapılırken yaşandı.

Ölçek. İlk karelerde araba sürücüye göre fazla yüksekti. Araba küçültüldü, tavanı 2,53 birime indi. Tam render'dan önce `still` ile birkaç kare al. Bu filmde ilk tam render'dan önce 77 tek kareye bakıldı.

Altyazıda boş kutu. Fredoka'da ğ yok, "dağa" kelimesi kutuyla çıkar. `ENGINE_CAPTION_FONT` ayarla.

Cümlenin söylediği şeyin karede olmaması. Anlatıcı "karşılıklı iki otel" derken karede yalnızca rakip otel vardı, ahşap otel alt kenarda bir baca olarak görünüyordu. Muhtar "Oğlum" diye bağırırken topçu kare dışındaydı. İkinci sürümde iki kamera da yeniden kuruldu.

Ters duran yazı. YASAK tabelası kameranın tarafından aynadaki gibi okunuyordu. Tabela 180 derece döndürüldü.

Kameranın bir nesnenin içinde durması. Kar katlarını gösteren sahnede kamera 48,4. saniyede bir katın içindeydi ve kare koyu mavi bir kama oldu. Kamera yığının dışına alındı.

Işığın yanlış yüze düşmesi. Arabanın güneş alan yanı kameraya dönük değildi, sürücünün yüzü gölgedeydi. Araba ters yöne çevrildi.

Sarsıntıyı yanlış yerde aramak. `sel` sahnesinde ortadaki kamera noktası silindi, sonuç %19,83'te kaldı. Sorun sahnenin başındaki ve sonundaki noktaların aralığındaydı. Dört nokta eşit aralıkla dizilince %1,36 oldu. `araclar/kamera.py` bunu render beklemeden gösterir.

Efektin oyuncuyu kapatması. Namlu alevi topçudan büyüktü ve yüzünü 2-3 kare kapattı. Alev 0,7'ye küçültüldü.

Baştan yüksek kalitede render almak. 1958 karelik film M2 MacBook'ta 540x960 taslakta 78 ile 81 saniye sürdü. 1080p render, bilgisayar başka işlerle doluyken 29 dakika sürdü. Önce taslak.

## Depoda ne var

```
engine/            özgün motor (tek değişiklik: export/__init__.py)
araclar/           bu sürümün üç aracı
examples/cig/      bu sürümün Türkçe örneği
examples/          quick-test, character-swap, avalanche: özgün motorun örnekleri
prompts/ docs/     özgün motorun İngilizce istemleri ve belgeleri
tests/             test_engine.py özgün, test_turkce.py bu sürümün
```

`docs/img` klasöründeki görseller ve `examples/avalanche` özgün projeye ait. Bu sayfadaki tek resim çığ örneğinden. `examples/cig/dag.py` ve `examples/cig/cig.glsl`, `examples/avalanche` içindeki `scene.py` ve `slope.glsl` dosyalarından uyarlandı. İki dosyanın da ilk satırlarında bu yazıyor.

## Lisans

Apache 2.0. [LICENSE](LICENSE) dosyası değişmedi. [NOTICE](NOTICE) dosyasında özgün proje ve bu sürümde değişenler yazıyor. Motoru yeniden yayınlarsan NOTICE dosyasını koru. Fredoka yazı tipi SIL Open Font License 1.1 ile lisanslı (`engine/fonts/OFL.txt`).

Özgün motor: [github.com/nocodehack/animation-engine](https://github.com/nocodehack/animation-engine), yapan [NoCodeHack](https://www.youtube.com/@nocodehack).
