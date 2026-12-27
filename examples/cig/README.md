# Çığ örneği

75 saniyelik bir Short. Vadinin iki yakasında iki rakip otel var. 18 sahne, 17 kesme, 14 satır, 163 kelime. Bu klasör Türkçe sürümün kendi örneği, özgün motorda yok.

![Filmin ilk 18 saniyesi, saniyede bir kare](onizleme-1.jpg)

![37. saniyeden 54. saniyeye: tipi, tek dönüş, çığ, baca](onizleme-2.jpg)

## Klasörde ne var

- `script.txt`: anlatım metni, 14 satır.
- `story.md`: sekiz adımlı hikaye, oyuncular, neyin gerçek neyin uydurma olduğu.
- `scene.py`: 18 sahne, oyuncular, oteller, top, araba ve altyazı. Bütün zamanlar `words.json` dosyasından okunur. Ses değişince sahneler yeni saatlere göre yeniden oturur.
- `dag.py`: dağ, pist, kayakçı ve akan kar. NoCodeHack'in `examples/avalanche/scene.py` dosyasından uyarlandı (Apache 2.0).
- `cig.glsl`: kar yüzeyinin gölgelendiricisi. NoCodeHack'in `examples/avalanche/slope.glsl` dosyasından uyarlandı (Apache 2.0).
- `words.json`: her kelimenin başlangıç ve bitiş saniyesi.
- `onizleme-1.jpg`, `onizleme-2.jpg`: 1080p render'ın kare tablosundan iki şerit.

## Ses dosyası yok, sesi sen kaydet ya da üret

Klasörde `voice.mp3` yok. `words.json` içindeki saatler videodaki ses kaydından alındı: metni kendi sesimle okudum, araç her kelimenin saatini çıkardı. Tek kare almak ve ölçüm yapmak için bu yeter. Video çıkarmak için ses gerekir. İki yol var.

Kendi sesin:

1. `script.txt` metnini oku ve kaydet. Tekrarları kes, gürültüyü temizle.
2. Depo kökünden çalıştır:

```
python araclar/kendi_sesin.py examples/cig kayit.wav
```

Araç `voice.mp3` ve yeni `words.json` dosyasını bu klasöre yazar. Eski `words.json` dosyası `yedek-words.json` adıyla kalır.

Üretilmiş ses: motorun kendi yolu ElevenLabs. `.env.example` dosyasını `.env` adıyla kopyala, anahtarını yaz ve `python -m engine voice examples/cig --voice <ses adı>` komutunu çalıştır. Ayrıntı `prompts/voice.md` dosyasında.

Yeni sesten sonra `araclar/kamera.py` ve `araclar/olc.py` komutlarını yeniden çalıştır. Kamera noktaları kelimelere bağlı, saatler değişince sonuç da değişir.

## Çalıştır

```
python -m engine still examples/cig --at 3 26 42          üç tek kare
python araclar/olc.py examples/cig                        film kaç saniye duruyor
python araclar/kamera.py examples/cig                     kamera sarsıntısı, sahne sahne
python -m engine render examples/cig --quality draft      taslak video (voice.mp3 gerekir)
```

## Altyazı

Bu örnek altyazıyı kendisi çizer: koyu kutu, eş aralıklı harf, okunan kelime turuncu. Kod `scene.py` içindeki `my_caption` fonksiyonunda. Yazı tipi sırası:

1. `ENGINE_CAPTION_FONT` ayarlıysa o dosya.
2. Ayarlı değilse ve macOS'taysan Menlo Bold.
3. İkisi de yoksa motorun Fredoka yazı tipi. Fredoka'da ğ, ş ve İ yok, kutu çıkar. Windows ve Linux'ta `ENGINE_CAPTION_FONT` ayarla.

Motorun kendi altyazısını istiyorsan `scene.py` içindeki `_renderer.caption = my_caption` satırını sil.

## Ölçüm sonuçları

Videodaki ses kaydıyla, Apple M2 işlemcili bir MacBook'ta:

| Ölçüm | Sonuç |
| --- | --- |
| `araclar/kamera.py` | 18 sahnenin 18'i geçti |
| `araclar/olc.py` | 3 saniye duruş, 60-63 sn, `araba1` sahnesi |
| `python -m engine check` | 36 satır geçti, 0 kaldı. Ayak kayması en çok 0,002 piksel |
| Taslak render, 540x960 | 2251 kare, 130 ile 136 saniye (o sırada bilgisayarda başka işler de çalışıyordu) |

İlk üç sürümde `sel` sahnesinin kamerası kaldı: izole sarsıntı %15,86, sonra %19,83. Dördüncü sürümde dört kamera noktası tek bir çizgiye eşit aralıkla dizildi ve sonuç %1,36 oldu.

Ses kaydı gelince saatler değişti ve bu kez `pist` sahnesi kaldı: %5,65. Üç kamera noktasının saati kaydırıldı, sonuç %0,26 oldu. `sel` sahnesi bu sesle %0,59.

## Zayıf kalan yerler

- Rakip otel açık mavi, ama gün doğumu ışığında krem rengi görünüyor.
- Ahşap otelin arkasındaki küçük kar seli bir toz bulutu. Yerde kar kütlesi akmıyor.
- Tipi sahneleri gri ve düz.
- Top ateşlenince namlu alevi 2-3 kare boyunca ekranın çoğunu beyaza boyuyor.
- 60-63 saniye arası yavaş: sürücü tavanı süpürürken kamera çok az ilerliyor.
