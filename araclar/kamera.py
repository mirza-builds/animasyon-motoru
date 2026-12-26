"""Motorun kamera ölçümünü render beklemeden çalıştırır.

Kullanım (depo kökünden):
    python araclar/kamera.py examples/kayisi

Her sahne için motorun kendi `engine.camera.metrics` fonksiyonunu çağırır ve
`python -m engine check` ile aynı sınırları kullanır: izole sarsıntı %5'in altında,
izole dönüş 0,1 derecenin altında. Sonuç birkaç saniyede gelir. Kalan sahne varsa
çıkış kodu 1 olur.
"""
import argparse
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

from engine.camera import metrics


def main():
    ap = argparse.ArgumentParser(description="Sahne sahne kamera sarsıntısını ölçer.")
    ap.add_argument("klasor", type=Path, help="içinde scene.py olan hikaye klasörü")
    a = ap.parse_args()
    sahne = runpy.run_path(str(a.klasor / "scene.py"))["scene"]
    kalan = 0
    for ad, sc in (sahne if isinstance(sahne, dict) else {"": sahne}).items():
        if ad:
            print("--", ad)
        for shot in sc.shots:
            v = metrics(shot, np.array(sc.frames(shot.name)) / sc.fps)
            gecti = v["isolated_jerk_pct"] < 5 and v["isolated_rotation_deg"] < 0.1
            kalan += not gecti
            print(
                f"{shot.name:10} {'GEÇTİ' if gecti else 'KALDI'}  "
                f"izole sarsıntı %{v['isolated_jerk_pct']:.2f}  dönüş {v['isolated_rotation_deg']:.4f}"
            )
    print("kalan:", kalan)
    return int(kalan > 0)


if __name__ == "__main__":
    sys.exit(main())
