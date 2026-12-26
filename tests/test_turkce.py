"""Türkçe sürümün (animasyon-motoru) testleri. Render gerekmez.
Çalıştır: python -m unittest tests.test_turkce"""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from engine import export

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "araclar"))

ADAYLAR = [
    "/System/Library/Fonts/Supplemental/Verdana Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/verdanab.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def bos_kutu(font, harf):
    """Yazı tipinde harf yoksa Pillow 'tanımsız' kutusunu çizer."""
    return bytes(font.getmask(harf)) == bytes(font.getmask("\uffff"))


class TestTurkce(unittest.TestCase):
    def test_varsayilan_fredoka(self):
        with patch.dict(os.environ, {"ENGINE_CAPTION_FONT": ""}):
            font = export._font(100)
        self.assertEqual(font.getname(), ("Fredoka", "Bold"))
        self.assertTrue(bos_kutu(font, "ğ"))

    def test_secilen_yazi_tipi(self):
        yol = next((p for p in ADAYLAR if Path(p).exists()), None)
        if not yol:
            self.skipTest("Türkçe harfli bir sistem yazı tipi bulunamadı")
        with patch.dict(os.environ, {"ENGINE_CAPTION_FONT": yol}):
            font = export._font(100)
            for harf in "çğıöşüÇĞİÖŞÜ":
                self.assertFalse(bos_kutu(font, harf), harf)
            export._label.cache_clear()
            kare = np.zeros((960, 540, 3))
            export.caption(kare, 0.2, [dict(w="bağırdı", s=0, e=1)])
            self.assertGreater(kare.max(), 200)
        export._label.cache_clear()

    def test_olmayan_dosya(self):
        with patch.dict(os.environ, {"ENGINE_CAPTION_FONT": "/yok/boyle-bir-dosya.ttf"}):
            with self.assertRaises(OSError):
                export._font(100)

    def test_hizalama(self):
        from kendi_sesin import hizala

        from engine.voice import _validate

        duyulan = [[0.1, 0.4, "Adam"], [0.5, 0.9, "don"], [1.0, 1.3, "gecesi"], [1.4, 1.9, "bağırdı"], [2.0, 2.2, "hı"]]
        kelimeler, fark = hizala(duyulan, 'Adam, don gecesinde "bağırdı." Sonra'.split())
        self.assertEqual([k["w"] for k in kelimeler], ["Adam,", "don", "gecesinde", '"bağırdı."', "Sonra"])
        self.assertEqual((kelimeler[0]["s"], kelimeler[3]["e"], kelimeler[4]["e"]), (0.1, 1.9, 2.2))
        self.assertEqual(len(fark), 2)  # gecesi/gecesinde ve hı/Sonra: saat kayıttan, yazım senaryodan
        _validate(kelimeler)


if __name__ == "__main__":
    unittest.main()
