"""Kendi ses kaydını senaryoya hizalar, motorun okuduğu voice.mp3 ve words.json dosyalarını yazar.

Kullanım (depo kökünden):
    pip install faster-whisper          (bir kere, .venv içine)
    python araclar/kendi_sesin.py examples/kayisi kayit.wav
    python araclar/kendi_sesin.py examples/kayisi kayit.wav --dene     (dosya yazmaz, sadece farkları gösterir)

Klasörde script.txt olmalı. Kelime saatleri kayıttan gelir (faster-whisper, bilgisayarında
çalışır, ses hiçbir yere gönderilmez). Yazım script.txt'den alınır, böylece altyazıda
kelimeler senaryodaki gibi görünür. Senaryoda olup okunmayan, fazla söylenen ya da farklı
duyulan yerler listelenir. Eski voice.mp3 ve words.json "yedek-" ön ekiyle saklanır.

Kayıt temiz olmalı: tekrarları kes, gürültüyü al, sonra bu aracı çalıştır.
"""
import argparse
import difflib
import json
import re
import shutil
import subprocess
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

from engine.audio import ffmpeg
from engine.voice import _validate


def sade(x):
    return re.sub(r"[^\wçğıöşüâîû]", "", x.replace("İ", "i").replace("I", "ı").lower())


def dinle(kayit, model, dil):
    """Kaydı 16 kHz mono yapar, faster-whisper ile kelime saatlerini çıkarır."""
    ham = subprocess.run(
        [ffmpeg(), "-v", "error", "-i", str(kayit), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
        check=True,
        stdout=subprocess.PIPE,
    ).stdout
    ses = np.frombuffer(ham, np.int16).astype(np.float32) / 32768
    try:
        import av  # noqa: F401
    except ImportError:
        # faster-whisper PyAV'yi sadece dosya açmak için ister. Sesi ffmpeg ile açtık, gerekmez.
        sys.modules["av"] = types.ModuleType("av")
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper kurulu değil. Kur: pip install faster-whisper")
    m = WhisperModel(model, device="cpu", compute_type="int8")
    parcalar, _ = m.transcribe(
        ses,
        language=dil,
        beam_size=5,
        word_timestamps=True,
        vad_filter=False,
        condition_on_previous_text=False,
        temperature=0,
    )
    return [[x.start, x.end, x.word.strip()] for p in parcalar for x in p.words if x.word.strip()]


def hizala(duyulan, senaryo):
    """Duyulan kelimeleri senaryo kelimeleriyle eşler. (saatli kelimeler, farklar) döner."""
    cikti, fark = [], []
    eslesme = difflib.SequenceMatcher(None, [sade(x[2]) for x in duyulan], [sade(x) for x in senaryo], autojunk=False)
    for tur, i1, i2, j1, j2 in eslesme.get_opcodes():
        if tur == "equal":
            cikti += [[duyulan[i1 + k][0], duyulan[i1 + k][1], senaryo[j1 + k]] for k in range(i2 - i1)]
        elif tur == "replace":
            t0, t1, n = duyulan[i1][0], duyulan[i2 - 1][1], j2 - j1
            cikti += [[t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n, senaryo[j1 + k]] for k in range(n)]
            fark.append(
                f"{t0:7.1f}  duyulan: {' '.join(x[2] for x in duyulan[i1:i2])}  |  senaryo: {' '.join(senaryo[j1:j2])}"
            )
        elif tur == "delete":
            fark.append(f"{duyulan[i1][0]:7.1f}  FAZLA SÖYLENDİ: {' '.join(x[2] for x in duyulan[i1:i2])}")
        else:
            fark.append(f"{(duyulan[i1 - 1][1] if i1 else 0):7.1f}  OKUNMADI: {' '.join(senaryo[j1:j2])}")
    kelimeler, son = [], 0.0
    for s, e, w in cikti:  # motor üst üste binen kelime kabul etmez
        s = max(round(s, 3), son)
        e = max(round(e, 3), s)
        kelimeler.append(dict(w=w, s=s, e=e))
        son = e
    return kelimeler, fark


def main():
    ap = argparse.ArgumentParser(description="Kendi ses kaydını senaryoya hizalar.")
    ap.add_argument("klasor", type=Path, help="içinde script.txt olan hikaye klasörü")
    ap.add_argument("kayit", type=Path, help="ses kaydı (wav, mp3, m4a)")
    ap.add_argument("--model", default="medium", help="faster-whisper modeli (small daha hızlı, medium daha doğru)")
    ap.add_argument("--dil", default="tr")
    ap.add_argument("--dene", action="store_true", help="dosya yazma, sadece farkları göster")
    a = ap.parse_args()
    senaryo = (a.klasor / "script.txt").read_text(encoding="utf-8-sig").split()
    duyulan = dinle(a.kayit, a.model, a.dil)
    kelimeler, fark = hizala(duyulan, senaryo)
    print(len(duyulan), "duyulan kelime,", len(senaryo), "senaryo kelimesi,", len(fark), "fark")
    for f in fark:
        print(f)
    _validate(kelimeler)
    if a.dene:
        return 0
    for f in ("voice.mp3", "words.json"):
        if (a.klasor / f).exists() and not (a.klasor / ("yedek-" + f)).exists():
            shutil.copy(a.klasor / f, a.klasor / ("yedek-" + f))
    subprocess.run(
        [ffmpeg(), "-v", "error", "-y", "-i", str(a.kayit), "-vn", "-b:a", "256k", str(a.klasor / "voice.mp3")],
        check=True,
    )
    (a.klasor / "words.json").write_text(json.dumps(kelimeler, ensure_ascii=False, indent=1), encoding="utf-8")
    print("yazıldı:", a.klasor / "voice.mp3", a.klasor / "words.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
