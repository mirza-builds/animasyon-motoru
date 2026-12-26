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
| Kayısı örneği | 64 saniyelik Türkçe bir Short'un sahne kodu, metni ve kelime saatleri. | `examples/kayisi/` |

Motor kodunda değişen tek dosya `engine/export/__init__.py`. Değişen her dosyanın başında bunu söyleyen bir not var. Tam liste [NOTICE](NOTICE) dosyasında.

## Kurulum

Boş bir klasörde Claude Code'u aç ve şu satırı yapıştır:

```
Install the animation-engine skill from github.com/GITHUB_HESAP/animasyon-motoru and check my setup.
```

Claude depoyu indirir, paketleri kurar ve bilgisayarını kontrol eder. Sonunda bir tablo çıkar: Python, ekran kartı, FFmpeg ve ElevenLabs anahtarı. Son satır uyarı verebilir. Anahtar yalnızca yapay zeka sesi kullanacaksan gerekir. Kurulum bitince Claude Code'da `/animation-engine` yaz.

Elle kurmak istersen:

```
git clone https://github.com/GITHUB_HESAP/animasyon-motoru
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
python -m engine still examples/kayisi --at 2 14 51
python araclar/olc.py examples/kayisi
python araclar/kamera.py examples/kayisi
```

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

Motorun dört ölçümü var: kafa oranı, kenar ışığı, ayak kayması ve kamera sarsıntısı. Kayısı Short'unun ilk sürümü dördünü de geçti. Film yine de zayıftı, çünkü 64 saniyenin 32'sinde ekranda yeni bir şey olmuyordu. Motor bunu ölçmüyor.

`araclar/olc.py` bunu ölçer. Her saniyede kameranın baktığı noktayı hesaplar. Aynı sahnede bu nokta saniyede 0,6 birimden az oynuyorsa o saniye duruyor sayılır. 3 saniye ve üstü duruşları listeler:

```
DURAN: 49-54 sn (5 sn) sahne=damla
duran toplam: 14 sn | en uzun: 5 sn | kesme sayısı: 14
```

Kayısı Short'unda rakamlar şöyle değişti:

| Sürüm | Duran süre | En uzun duruş | Kesme |
| --- | --- | --- | --- |
| v1 | 32 sn | 9 sn | 9 |
| v2 | 23 sn | 5 sn | 11 |
| v3 | 11 sn | 5 sn | 14 |
| v6 (örnekteki sahne) | 14 sn | 5 sn | 14 |

`araclar/kamera.py` her sahne için motorun kamera ölçümünü yazar. Sınırlar `python -m engine check` ile aynı: izole sarsıntı %5'in altında, izole dönüş 0,1 derecenin altında. Tam render beklemeden sonuç alırsın.

## Sekiz adımlı hikaye formülü

Formül özgün motordan geliyor. Örnekler kayısı hikayesinden.

1. Saçma görünen ama akıllıca olan bir hareket. İlk üç saniye, soru değil görüntü. Adam don gecesinde ağaçlarına su sıkıyor.
2. "Bakın" ve tehlikedeki şey, tek nefeste. Vadinin bir yıllık parası o çiçeklerde.
3. İnanmayan biri ve bir espri. Komşu: "Ağaçları buzdolabına mı çeviriyorsun?"
4. Daha akıllı görünen rakip. Kalabalık onu seçer. Sobacı komşu ve ateşin başındaki köy.
5. Tırmanış, iki üç görüntüyle. Termometre eksi dörde iniyor, dallar buz tutuyor.
6. Felaket rakibin başına gelir ve ekranda görünür. Rüzgar sobaların sıcağını götürüyor.
7. "Bir dakika, nasıl yani?" ve gerçek mekanizma, evdeki bir eşyayla. Donan her damla minik bir soba.
8. Baştaki bir ayrıntıya dönen son cümle. "Hortumun kaç metre?"

Süre 55-65 saniye. Hikayede neyin gerçek, neyin uydurma olduğunu ayrı yazdır.

## Sık yapılan hatalar

Hepsi kayısı Short'u yapılırken yaşandı.

Ölçek. İlk karelerde karakter 3,4 birim, ağaç 2,5 birim boyundaydı ve kamera kafaları kesiyordu. Tam render'dan önce `still` ile birkaç kare al.

Altyazıda boş kutu. "bağırdı" kelimesinde ğ kutu çıktı. `ENGINE_CAPTION_FONT` ayarla.

Ölçümler geçti diye filmi bitmiş saymak. İlk sürümde motorun dört ölçümü de geçti, ayak kayması 0,00008 pikseldi. Aynı sürümde çiçek karesi 4 saniye, buz karesi 10 saniye ekranda kaldı. `araclar/olc.py` çalıştır.

Duruşu piksel farkıyla ölçmek. İlk deneme karelerin piksel farkına baktı ve 0 hata buldu. Kar yağıyor ve kamera hafifçe kayıyor, pikseller değişiyor ama ekrandaki şey aynı. Kameranın baktığı noktayı ölç.

Kameranın bir nesnenin içinden geçmesi. 8. saniyede ekran 1 saniye turkuaz oldu, çünkü kamera bir çiçek topunun içinden geçti. Başka bir sahnede köylünün kafasının içinden geçti. Kamera yolunu dalların altına ya da kafaların üstüne al.

Birbirine çok yakın iki kamera noktası. Bir sahnede iki nokta 0,02 saniye arayla duruyordu, çünkü biri sabit bir süreye, öbürü bir kelimeye bağlıydı ve seslendirmede çakıştılar. İzole sarsıntı %20 çıktı, sınır %5. Nokta kaydırılınca %0,41 oldu. `araclar/kamera.py` bunu render beklemeden gösterir.

Bütün filmi tek ışıkla çekmek. İlk dört sürümde her sahne "night" idi ve kareler yan yana konunca hepsi aynı maviydi. İlk 27 saniye "dusk" yapıldı. Sahne başına tek kelime değişti.

Bir sahne için eklenen nesneyi öbür sahnelerde unutmak. Açıklama sahnesi için eklenen dal başka bir sahnede adamın yüzünün önünden geçti, bir başkasında havada duran çıplak bir çubuk gibi göründü. Nesneyi yalnızca gereken sahnede çiz.

Baştan yüksek kalitede render almak. 1943 karelik film M2 MacBook'ta 540x960 taslakta 3 dakika 16 saniye, 1080p'de 10 dakika 20 saniye sürdü. Önce taslak.

## Depoda ne var

```
engine/            özgün motor (tek değişiklik: export/__init__.py)
araclar/           bu sürümün üç aracı
examples/kayisi/   bu sürümün Türkçe örneği
examples/          quick-test, character-swap, avalanche: özgün motorun örnekleri
prompts/ docs/     özgün motorun İngilizce istemleri ve belgeleri
tests/             test_engine.py özgün, test_turkce.py bu sürümün
```

`docs/img` klasöründeki görseller ve `examples/avalanche` özgün projeye ait. Bu sayfada kullanılmadı.

## Lisans

Apache 2.0. [LICENSE](LICENSE) dosyası değişmedi. [NOTICE](NOTICE) dosyasında özgün proje ve bu sürümde değişenler yazıyor. Motoru yeniden yayınlarsan NOTICE dosyasını koru. Fredoka yazı tipi SIL Open Font License 1.1 ile lisanslı (`engine/fonts/OFL.txt`).

Özgün motor: [github.com/nocodehack/animation-engine](https://github.com/nocodehack/animation-engine), yapan [NoCodeHack](https://www.youtube.com/@nocodehack).
