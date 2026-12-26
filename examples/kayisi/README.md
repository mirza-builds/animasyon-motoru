# Kayısı örneği

64 saniyelik bir Short. 15 sahne, 14 kesme, 142 kelime. Bu klasör Türkçe sürümün kendi örneği, özgün motorda yok.

## Klasörde ne var

- `script.txt`: anlatım metni.
- `story.md`: sekiz adımlı hikaye, oyuncular, neyin gerçek neyin uydurma olduğu.
- `scene.py`: sahnenin tamamı. Bütün zamanlar `words.json` dosyasından okunur. Ses değişince sahneler yeni saatlere göre yeniden oturur.
- `words.json`: her kelimenin başlangıç ve bitiş saniyesi.

## Ses dosyası yok, kendi sesini kaydet

Klasörde `voice.mp3` yok. `words.json` içindeki saatler geçici bir bilgisayar sesinden alındı. Tek kare almak ve ölçüm yapmak için bu yeter. Video çıkarmak için kendi sesin gerekir:

1. `script.txt` metnini oku ve kaydet. Tekrarları kes, gürültüyü temizle.
2. Depo kökünden çalıştır:

```
python araclar/kendi_sesin.py examples/kayisi kayit.wav
```

Araç `voice.mp3` ve yeni `words.json` dosyasını bu klasöre yazar. Eski `words.json` dosyası `yedek-words.json` adıyla kalır.

## Çalıştır

```
python -m engine still examples/kayisi --at 2 14 51        üç tek kare
python araclar/olc.py examples/kayisi                      film kaç saniye duruyor
python araclar/kamera.py examples/kayisi                   kamera sarsıntısı, sahne sahne
python -m engine render examples/kayisi --quality draft    taslak video (voice.mp3 gerekir)
```

## Altyazı

Bu örnek altyazıyı kendisi çizer: koyu kutu, eş aralıklı harf, okunan kelime turuncu. Kod `scene.py` içindeki `my_caption` fonksiyonunda. Yazı tipi sırası:

1. `ENGINE_CAPTION_FONT` ayarlıysa o dosya.
2. Ayarlı değilse ve macOS'taysan Menlo Bold.
3. İkisi de yoksa motorun Fredoka yazı tipi. Fredoka'da ğ, ş ve İ yok, kutu çıkar. Windows ve Linux'ta `ENGINE_CAPTION_FONT` ayarla.

Motorun kendi altyazısını istiyorsan `scene.py` içindeki `_renderer.caption = my_caption` satırını sil.

## Ölçüm sonuçları

Bu sahnede `araclar/olc.py` 14 saniye duruş buluyor, en uzunu 5 saniye. İlk sürümde 64 saniyenin 32'si duruyordu, en uzunu 9 saniyeydi. `araclar/kamera.py` 15 sahnenin 15'ini geçiriyor.
