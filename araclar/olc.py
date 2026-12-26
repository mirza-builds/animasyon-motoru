"""Film kaç saniye duruyor? Motorun ölçmediği şeyi ölçer: görüntü hikayeye yetişiyor mu.

Kullanım (depo kökünden):
    python araclar/olc.py examples/kayisi
    python araclar/olc.py stories/benim-hikayem --esik 0.6 --en-az 3

Her saniyede kameranın baktığı noktayı hesaplar. Aynı sahnede kalıp bu nokta
saniyede 0,6 birimden az oynuyorsa o saniye "duruyor" sayılır. 3 saniye ve üstü
duran yerler listelenir. Render gerekmez, sadece scene.py ve words.json okunur.

Neden piksel farkı değil: kar yağınca ve kamera hafifçe kayınca pikseller değişir
ama ekrandaki şey aynı kalır. Piksel farkına bakan ilk deneme 0 hata buldu, yanıldı.
Neden kamera hareketi şart değil: kamera kayarken konu aynı kalabilir. Bunu şart
koşan deneme 4 saniyelik bir takılmayı kaçırdı.
"""
import argparse
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

from engine.camera import project


def duranlar(sc, esik=0.6, en_az=3):
    def bakis(t):
        sh = sc.shot(round(t * sc.fps))
        eye, basis, lens, vp, focus = project(sh.spline(t))
        return sh.name, eye - basis[:, 2] * focus

    seri, bulunan, onceki = [], [], bakis(0)
    for t in range(1, int(sc.length)):
        simdi = bakis(t)
        if simdi[0] == onceki[0] and np.linalg.norm(simdi[1] - onceki[1]) < esik:
            seri.append(t)
        else:
            if len(seri) >= en_az:
                bulunan.append((seri[0] - 1, seri[-1], onceki[0]))
            seri = []
        onceki = simdi
    if len(seri) >= en_az:
        bulunan.append((seri[0] - 1, seri[-1], onceki[0]))
    return bulunan


def main():
    ap = argparse.ArgumentParser(description="Filmin durduğu saniyeleri ölçer.")
    ap.add_argument("klasor", type=Path, help="içinde scene.py olan hikaye klasörü")
    ap.add_argument("--esik", type=float, default=0.6, help="bakış noktası saniyede en az kaç birim oynamalı")
    ap.add_argument("--en-az", type=int, default=3, help="kaç saniyeden uzun duruşlar listelensin")
    a = ap.parse_args()
    sahne = runpy.run_path(str(a.klasor / "scene.py"))["scene"]
    for ad, sc in (sahne if isinstance(sahne, dict) else {"": sahne}).items():
        if ad:
            print("--", ad)
        bulunan = duranlar(sc, a.esik, a.en_az)
        for b, s, sahne_adi in bulunan:
            print("DURAN: %d-%d sn (%d sn) sahne=%s" % (b, s, s - b, sahne_adi))
        print(
            "duran toplam: %d sn | en uzun: %d sn | kesme sayısı: %d"
            % (sum(s - b for b, s, _ in bulunan), max([s - b for b, s, _ in bulunan] or [0]), len(sc.shots) - 1)
        )


if __name__ == "__main__":
    main()
