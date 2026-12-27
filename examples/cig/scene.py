"""Çığ: vadinin iki yakasında iki otel. Bütün zamanlar words.json'dan okunur (W yardımcıları),
ses değişince sahneler kendiliğinden yeniden oturur. Elle yazılmış saniye yok.
Dağ, pist, kayakçı ve akan kar: dag.py (motorun examples/avalanche örneğinden uyarlama, Apache 2.0).
Depo kökünden çalıştır: python -m engine still examples/cig --at 3 26 42"""

import json
import re
import sys
from math import atan2, cos, exp, pi, sin
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

import dag  # noqa: E402
from engine.animation import gesture, steps  # noqa: E402
from engine.camera import Shot  # noqa: E402
from engine.characters import CharacterSpec, pose  # noqa: E402
from engine.characters.presets import fur, guest  # noqa: E402
from engine.characters.presets import skier as rider  # noqa: E402
from engine.core import V, align, ease, lerp, roll, rot, sat, unit, up  # noqa: E402
from engine.environments import bell, bridge, frost, house, lantern, pine  # noqa: E402
from engine.lighting import SUNS  # noqa: E402
from engine.scene import Scene  # noqa: E402

WORDS = json.loads((HERE / "words.json").read_text(encoding="utf-8"))


def _n(s):
    return re.sub(r"[^\wçğıöşüâ]", "", s.replace("I", "ı").replace("İ", "i").lower())


def Wi(word, k=0, tam=False):
    """Index of the k-th word that starts with `word` (tam=True: the whole word must match)."""
    key = _n(word)
    hits = [i for i, w in enumerate(WORDS) if (_n(w["w"]) == key if tam else _n(w["w"]).startswith(key))]
    return hits[k]


def W(word, k=0, end=False, tam=False):
    """Start (or end) second of the k-th occurrence of `word`, read from the voice."""
    return WORDS[Wi(word, k, tam)]["e" if end else "s"]


LENGTH = round(WORDS[-1]["e"] + 1.0, 2)


# ---- this example draws its own captions (mono box, active word orange) ------
# The engine's Fredoka has no ğ, ş or İ, so Turkish words came out with empty boxes.
# Font order: ENGINE_CAPTION_FONT if set, else Menlo Bold (macOS), else the engine font.
MENLO = Path("/System/Library/Fonts/Menlo.ttc")


def _yazi(size):
    import os

    from PIL import ImageFont

    from engine.export import _font

    if size not in _fonts:
        if os.environ.get("ENGINE_CAPTION_FONT", "").strip() or not MENLO.exists():
            _fonts[size] = _font(size)
        else:
            _fonts[size] = ImageFont.truetype(str(MENLO), size, index=1)
    return _fonts[size]


def _chunks():
    out, cur = [], []
    for w in WORDS:
        if cur and len(" ".join(x["w"] for x in cur + [w])) > 19:
            out.append(cur)
            cur = []
        cur.append(w)
        if len(cur) == 3 or w["w"].rstrip('"')[-1:] in ".,?!:":
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


CHUNKS = _chunks()
_fonts = {}
HOLD = 0.6  # a chunk stays this long after its last word unless the next one starts


def chunk_at(t):
    """The chunk on screen at t: always the newest chunk that has started, so no gap opens between chunks."""
    idx = -1
    for i, c in enumerate(CHUNKS):
        if c[0]["s"] - 0.03 <= t:
            idx = i
        else:
            break
    if idx < 0 or t >= CHUNKS[idx][-1]["e"] + HOLD:
        return None
    return CHUNKS[idx]


def my_caption(frame, t, words):
    from PIL import Image, ImageDraw

    ch = chunk_at(t)
    if ch is None:
        return
    H, Wd = frame.shape[:2]
    size = round(Wd * 0.066)
    f = _yazi(size)
    txt = [w["w"].strip('"').rstrip('.,:"') for w in ch]
    gap = size * 0.55
    wd = [f.getlength(x) for x in txt]
    tot = sum(wd) + gap * (len(txt) - 1)
    k = min(1.0, (t - ch[0]["s"] + 0.03) / 0.1)
    k = 1 - (1 - k) ** 3
    pad, hh = size * 0.42, size * 0.82
    x0, yc = Wd / 2 - tot / 2, 0.70 * H + size * 0.2 * (1 - k)
    box = [int(x0 - pad), int(yc - hh), int(x0 + tot + pad), int(yc + hh)]
    box = [max(0, box[0]), max(0, box[1]), min(Wd, box[2]), min(H, box[3])]
    roi = frame[box[1]:box[3], box[0]:box[2]]
    im = Image.fromarray(roi[:, :, ::-1]).convert("RGBA")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], round(size * 0.16), fill=(8, 8, 10, int(224 * k)),
                        outline=(70, 70, 76, int(255 * k)), width=max(1, size // 22))
    x = x0 - box[0]
    for j, w in enumerate(txt):
        a0 = ch[j]["s"]
        a1 = ch[j + 1]["s"] if j + 1 < len(ch) else 1e9
        col = (217, 119, 87) if a0 - 0.03 <= t < a1 - 0.03 else (244, 244, 240)
        d.text((x, im.size[1] / 2 + size * 0.04), w, font=f, fill=(*col, int(255 * k)), anchor="lm")
        x += wd[j] + gap
    roi[:] = np.asarray(Image.alpha_composite(im, ov).convert("RGB"))[:, :, ::-1]


import engine.renderer as _renderer  # noqa: E402

_renderer.caption = my_caption

# ---- beat times, all taken from the voice --------------------------------
T_TOP1 = W("top", 0, tam=True)
T_BAKIN = W("bakın")
T_KARSILIKLI = W("karşılıklı")
T_KAYAKCILAR = W("kayakçılar")
T_HER3 = W("her", 2, tam=True)  # "Her gün doğumunda"
T_CIKIYOR = W("çıkıyor", end=True)
T_BUM = W("bum")
T_SEL = W("otelin", 0, tam=True)  # "otelin arkasından"
T_MUHTAR = W("muhtar")
T_OGLUM = W("oğlum")
T_GOMMEYE = W("gömmeye")
T_KARSI = W("karşı", 0, tam=True)
T_TERSINI = W("tersini")
T_TOPU = W("topu", 0, tam=True)
T_ZILI = W("zili")
T_KAPI = W("kapı")
T_YASAK = W("yasakladı")
T_BUTUN = W("bütün", 0)
T_ONLARIN = W("onların")
T_PURUZ = W("pürüzsüzdü")
T_DOKUN = W("dokunulmamıştı", 0)
T_CUNKU = W("çünkü")
T_DOKUN2 = W("dokunulmamıştı", 1)
T_SONRA = W("sonra")
T_TIPI = W("tipisi")
T_ATMAYA = W("atmaya")
T_KARSI2 = W("karşı", 1, tam=True)
T_HAVA = W("hava")
T_DONUS = W("dönüş")
T_DAG = W("bütün", 1)
T_OTELDEN = W("otelden")
T_BACA = W("baca")
T_BIRDK = WORDS[Wi("dakika") - 1]["s"]  # "Bir dakika"
T_KAR = W("kar", 1, tam=True)  # "Kar kat kat"
T_KAT1 = W("kat", 0, tam=True)
T_KAT2 = W("kat", 1, tam=True)
T_BIRIKIR = W("birikir")
T_ZAYIF = W("zayıftır")
T_ARABA = W("arabanızın")
T_HER4 = W("her", 3, tam=True)  # "Her sabah süpürürseniz"
T_SUPUR = W("süpürürseniz")
T_AVUC = W("avuçtur")
T_HAFTA = WORDS[Wi("hafta") - 1]["s"]  # "bir hafta"
T_BIRAK = W("bırakırsanız")
T_FREN = W("frende")
T_CAMA = W("cama")
T_ERTESI = W("ertesi")
T_TOPUN = W("topun")
T_CEKIYOR = W("çekiyordu")
T_MUHTAR2 = W("muhtar", 1)
T_PIJAMA2 = W("pijamayla", 1)

# the cannon goes off four times: hook, "bum", in the storm, and the last frame
FIRES = (T_TOP1, T_BUM, T_ATMAYA, W("pijamayla", 1, end=True) - 0.1)

# ---- cast ----------------------------------------------------------------
topcu = CharacterSpec("Topcu", "curl", "#ffd9b0", "#a4572a", "#f0c65a", hair="#3a2418",
                      ratio=1.08, band=(1.04, 1.12), expression="determined")
muhtar = CharacterSpec("Muhtar", "knit", "#ffd3a6", "#6a4fc0", "#f6eedd", hat="#6a4fc0",
                       ratio=1.07, band=(1.03, 1.11), expression="surprised")
rakip = CharacterSpec("Rakip", "swept", "#ffe0c0", "#22304f", "#9fd3e8", hair="#1d1a24",
                      ratio=1.06, band=(1.02, 1.10), expression="smile")
surucu = CharacterSpec("Surucu", "plain", "#ffd9b8", "#2f8f6b", "#f4e6b0",
                       ratio=1.06, band=(1.02, 1.10), expression="neutral")
gezgin = CharacterSpec("Gezgin", "plain", "#ffcfa0", "#d98a2b", "#fff0c8",
                       ratio=1.06, band=(1.02, 1.10), expression="smile")
CAST = (topcu, muhtar, rakip, rider, surucu, guest, fur, gezgin)

# ---- layout ----------------------------------------------------------------
base = dag.base
HEAD = up * 2.85


def RW(x, h, z):
    """A point on the right slope (the quiet hotel's piste)."""
    return dag.world(x, h, z)


def LW(x, h, z):
    """A point on the left slope (above the cannon hotel): the terrain is mirrored at x = -83."""
    return dag.world(x, h, z) + V(-83, 0, 0)


CH = V(-88.5, base, 73.0)  # wooden hotel
TH = 2.2  # terrace height
TD = V(-75.0, base + TH, 70.5)  # terrace deck, top centre
SX, RL = 3.0, 5.0  # stairs: x offset on the deck, run length
CN = TD + V(-1.5, 0, -1.8)  # cannon
AIM = unit(V(-0.10, 0.52, -0.85))
FWD = unit(V(AIM[0], 0, AIM[2]))
SIDE = unit(np.cross(up, FWD))
RC = np.column_stack((SIDE, up, FWD))
RB = align(AIM)
TG = LW(-1.0, 0.0, 24.0)  # where the ball lands
TS = CN + V(2.1, 0, 1.2)  # the gunner's spot
MP = TD + V(3.0, 0, 1.6)  # where the muhtar shouts from
BRIDGE = V(-41, base + 0.24, 94)
RV = V(-2.0, base, 86.0)  # rival in front of his hotel
SUS = V(2.0, base, 84.5)
BELL = V(6.3, base + 2.6, 84.0)
DOOR = V(9.5, base, 81.3)
RIV2 = RW(-6.5, 0, 56.5)  # rival at the foot of his untouched piste
EX = V(112.0, base, 104.0)  # empty white plain for the two explanations
RZ = EX[2] + 30.0  # the car's road
pots = []


def face(p, q):
    d = np.asarray(q) - p
    return atan2(d[0], d[2])


class Boya:
    """Routes the reference hotel's geometry through other materials (no pink hotel)."""

    def __init__(self, m, table):
        self.m, self.t = m, table

    def _k(self, k, c):
        if k == 36:  # awning stripes: teal and cream instead of red and cream
            return 59 if c == 0 else 57
        return self.t.get(k, k)

    def box(self, p, size, k, c=0, R=np.eye(3)):
        if k == 30:  # walls: pale blue
            return self.m.box(p, size, 60, 1.3, R)
        self.m.box(p, size, self._k(k, c), c, R)

    def ball(self, pos, size, k, c=0, *a, **kw):
        self.m.ball(pos, size, self._k(k, c), c, *a, **kw)

    def shape(self, p, r, h, k, c=0, *a, **kw):
        self.m.shape(p, r, h, self._k(k, c), c, *a, **kw)


def world(m):
    dag.landscape(m)
    # the quiet hotel: pale blue walls, glass, teal trim
    dag.hotel(Boya(m, {30: 68, 32: 59, 34: 73, 72: 57}))
    bridge(m, BRIDGE)
    pots.clear()
    # the cannon hotel: a big warm wooden chalet
    pots.append(house(m, CH, w=14, h=10.5, c=0.35))
    for x, z, w in [(-103, 98, 8), (-89, 105, 7.5), (-74, 113, 8.5), (-101, 117, 7),
                    (-8, 101, 8), (6, 109, 7.5), (21, 99, 8.5), (35, 111, 7), (22, 121, 8), (-7, 119, 7.5)]:
        pots.append(house(m, V(x, base, z), w, w * 0.85, 0.2 + 0.07 * (x % 9)))

    # terrace: wooden deck on posts, rails on three sides, stairs to the south
    def d(x, y, z, a, b, c, k=44, v=0.5):
        m.box(TD + V(x, y, z), V(a, b, c), k, v)

    d(0, -0.15, 0, 12, 0.3, 9)
    for j in range(13):
        d(-6 + j + 0.5, 0.005, 0, 0.92, 0.03, 9, 44, (j * 0.37) % 1)
    for x in (-5.6, 0, 5.6):
        for z in (-4.1, 4.1):
            d(x, -TH / 2 - 0.2, z, 0.42, TH, 0.42)
    rails = [(-5.9, z) for z in np.arange(-4.4, 4.5, 1.76)] + [(5.9, z) for z in np.arange(-4.4, 4.5, 1.76)]
    rails += [(x, 4.4) for x in (-4.4, -2.9, -1.4, 0.1, 5.0)]
    for x, z in rails:
        d(x, 0.55, z, 0.18, 1.1, 0.18)
        m.ball(TD + V(x, 1.14, z), (0.16, 0.09, 0.16), 24, n=8, m=6)
    for x in (-5.9, 5.9):
        d(x, 1.0, 0, 0.14, 0.14, 8.9)
        d(x, 1.1, 0, 0.2, 0.08, 8.9, 24)
    d(-2.9, 1.0, 4.4, 6.1, 0.14, 0.14)
    d(-2.9, 1.1, 4.4, 6.1, 0.08, 0.2, 24)
    n = 8
    for i in range(n):
        top = TH * (1 - (i + 0.5) / n)
        m.box(V(TD[0] + SX, base + top / 2, TD[2] + 4.5 + (i + 0.5) * RL / n), V(2.6, top, RL / n + 0.02), 44, (i * 0.31) % 1)
    lantern(m, TD + V(5.9, 1.6, 4.4))
    lantern(m, TD + V(-5.9, 1.6, -4.4))

    # the quiet hotel's doorstep: the ban sign, the bell wrapped in wool, the padded door
    m.rod(SUS - up * 0.2, SUS + up * 3.9, 0.09, 44)
    m.box(SUS + V(0, 3.0, 0.1), V(2.9, 1.45, 0.16), 50)
    m.box(SUS + V(0, 3.78, 0.1), V(3.0, 0.14, 0.3), 24)
    post = BELL + V(-1.3, 0, 0)
    m.rod(V(post[0], base - 0.2, post[2]), post + up * 1.75, 0.1, 44)
    m.rod(post + up * 1.66, BELL + up * 1.66 + V(0.3, 0, 0), 0.08, 44)
    bell(m, BELL, True)
    m.box(DOOR + V(0, 1.95, 0), V(2.5, 3.9, 0.3), 31)
    m.box(DOOR + V(0, 1.85, 0.12), V(2.0, 3.6, 0.2), 44, 0.7)
    m.ball(DOOR + V(0.7, 1.8, 0.28), 0.11, 48)
    m.ball(DOOR + V(-0.95, 1.9, 0.3), (0.24, 1.3, 0.5), 53, n=14, m=10)
    for y in (1.2, 2.6):
        m.box(DOOR + V(-0.95, y, 0.3), V(0.56, 0.1, 1.06), 35)
    # "YASAK" at the foot of the untouched piste, and a snow gauge by the entrance
    s = RW(-8.6, 0, 55.5)
    m.rod(s - up * 0.3, s + up * 3.3, 0.09, 44)
    m.box(s + V(0, 2.6, -0.1), V(2.7, 1.3, 0.16), 51, 0, rot(pi))
    m.box(s + V(0, 3.3, 0.1), V(2.8, 0.14, 0.3), 24)
    for j in range(9):
        m.box(GAUGE + up * (0.25 + 0.5 * j), V(0.2, 0.5, 0.2), 36, j % 2)
    for i in range(9):
        pine(m, V(EX[0] - 14 + i * 5.5, base - 0.1, RZ - 6.5 - 1.5 * (i % 2)), 5.5 + 1.7 * (i % 3), i)
    for i in range(4):
        lantern(m, V(EX[0] - 9 + i * 8, base + 2.2, RZ - 3.6))
        m.rod(V(EX[0] - 9 + i * 8, base - 0.2, RZ - 3.6), V(EX[0] - 9 + i * 8, base + 1.9, RZ - 3.6), 0.07, 44)


GAUGE = RV + V(2.6, 0, -1.2)

# ---- the cannon ------------------------------------------------------------


def kick(t):
    return max([exp(-(t - f) * 6.0) for f in FIRES if 0 <= t - f < 1.5] or [0.0])


def cannon(m, t):
    """Draws the cannon; returns the muzzle and the point the cord is tied to."""
    p = CN - FWD * 0.45 * kick(t)
    for d in (-1, 1):
        c = p + SIDE * d * 0.62 + up * 0.55
        m.ball(c, (0.1, 0.55, 0.55), 44, 0.2, RC, 16, 8)
        m.ball(c + SIDE * d * 0.09, (0.06, 0.17, 0.17), 48, 0, RC, 10, 6)
    m.box(p + up * 0.62 - FWD * 0.25, V(0.8, 0.26, 1.7), 44, 0.6, RC)
    m.box(p + up * 0.3 - FWD * 1.05, V(0.3, 0.6, 0.3), 44, 0.6, RC)
    piv = p + up * 0.98
    o = piv - AIM * 0.85
    m.shape(o, [0.01, 0.2, 0.3, 0.31, 0.27, 0.24, 0.22, 0.27, 0.28, 0.2, 0.01],
            [-0.12, -0.1, 0, 0.3, 0.9, 1.5, 2.0, 2.02, 2.2, 2.22, 2.1], 35, 0, RB, 18)
    m.shape(o, [0.33, 0.33], [0.4, 0.56], 48, 0, RB, 18)
    m.shape(o, [0.275, 0.275], [1.38, 1.5], 48, 0, RB, 18)
    m.ball(o - AIM * 0.2, 0.14, 48)
    return piv + AIM * 1.4, o + up * 0.3


_r = np.random.default_rng(31).random((6, 320))


def mini_slide(fx, t, t0):
    """The small slide the cannon sets off behind the wooden hotel."""
    dt = t - t0
    if not 0 < dt < 4.2:
        return
    u = sat(dt / 2.6)
    fade = (1 - ease(2.6, 4.2, dt)) * min(1.0, dt * 4)
    a, b, c, d, e, g = _r[:, :260]
    zf = 24 + 33 * ease(0, 1, u)
    z = zf - b * 8 * (0.35 + u)
    x = -84.5 - 3.0 * u + (a - 0.5) * 13 * (0.45 + u) + 0.6 * np.sin(z * 0.4)
    y = dag.height(z) + 0.3 + c * 4.2 * (0.4 + u) * (0.5 + 0.5 * np.sin(3 * dt + 9 * g) ** 2)
    fx.emit(np.stack((x, y, z), 1), 0.9 + 2.3 * d * (0.4 + u), (0.4 + 0.5 * e) * fade, 1, e)
    fx.emit(np.stack((x + 0.6 * (g - 0.5), y + 1.2 * g, z + 1.5 * a), 1), 0.02 + 0.07 * d**3, 0.8 * fade, 0, g)


def fire(m, fx, t, mz):
    """Flash, flame, smoke, the ball in the air, the puff on the slope and the little slide."""
    flash = 0.0
    for f in FIRES:
        dt = t - f
        if not 0 <= dt < 6:
            continue
        flash = max(flash, 1.5 * exp(-dt / 0.1))
        if dt < 0.14:
            m.ball(mz + AIM * (0.5 + 2.0 * dt), V(0.3, 0.7, 0.3) * (1 - dt / 0.14), 52, 1, RB, 12, 8)
        if dt < 1.9:
            u = dt / 1.9
            a, b, c, d = _r[:4, :30]
            p = mz + AIM[None] * (0.5 + 3.4 * u**0.5 * a[:, None]) + (np.stack((b, c * 0 + 0.5, d), 1) - 0.5) * 2.2 * u**0.6
            fx.emit(p + up * 1.1 * u, 0.3 + 1.3 * u * (0.5 + a), 0.6 * (1 - u), 3, b)
        if dt < 0.8:
            q = dt / 0.8
            m.ball(lerp(mz, TG, q) + up * 5.0 * q * (1 - q), 0.17, 35, n=10, m=7)
        elif dt < 2.2:
            fx.powder(TG + up * 0.4, (dt - 0.8) / 1.4, 5.5)
        mini_slide(fx, t, f + 0.85)
    if flash > 0.004:
        m.uniforms.update(flash=flash, burst=tuple(mz))


# ---- people ----------------------------------------------------------------


def yuru(m, t, spec, p0, yaw, s, y_of=None, stride=0.85, running=False, id=None, hold=None, expression=None,
         turn=0.0, nod=0.0):
    """A walker on a straight line: p0 + heading * s, where s is the distance covered so far.
    Like engine.animation.walk, but s is ours (so it can follow the voice), the ground may climb,
    and one hand can hold something."""
    A = rot(yaw)

    def pt(dist):
        p = p0 + A[:, 2] * dist
        return p + up * y_of(dist) if y_of else p

    def at(j, d):
        return pt((j + 0.5) * stride) + A @ V(0.17 * d, 0, 0)

    phase = s / stride
    feet = steps(phase, at, contact=0.69 if running else 1.0)
    o = pt(s)
    swing = cos(phase * pi)
    hands = [o + A @ V(0.476 * d, 1.52 + 0.22 * running + 0.13 * swing**2, 0.12 + d * swing * 0.48) for d in (-1, 1)]
    if hold is not None:
        hands[1] = hold(o, A)
    h, H = pose(m, t, spec, o, yaw, feet=feet, hands=hands, bob=(0.14 if running else 0.07) * sin(phase * pi) ** 2,
                lean=0.16 if running else 0.043, bank=0.054 * swing, id=id, expression=expression, turn=turn, nod=nod)
    return h, H, o, A


def gunner(m, t, spec, tie, yaw, id, expression=None, turn=0.0, at=None):
    """Whoever holds the cord: stands at the gunner's spot and yanks on every shot."""
    o = TS if at is None else at
    A = rot(yaw)
    pull = max([gesture(t, f - 0.25, f + 0.35) for f in FIRES])
    d = 1 if np.linalg.norm(o + A @ V(0.5, 2, 0) - tie) < np.linalg.norm(o + A @ V(-0.5, 2, 0) - tie) else -1
    rest = o + A @ V(0.52 * d, 1.75, 0.35)
    away = unit((rest - tie) * V(1, 0, 1))
    hand = rest + away * 0.55 * pull + up * 0.25 * pull
    hands = [None, None]
    hands[(d + 1) // 2] = hand
    h, H = pose(m, t, spec, o, yaw, turn=turn, nod=-0.06 - 0.1 * pull, lean=-0.1 * pull, hands=hands, id=id,
                expression=expression)
    mid = lerp(tie, hand, 0.5) - up * 0.3 * (1 - pull)
    for a, b in ((tie, mid), (mid, hand)):
        m.rod(a, b, 0.025, 57, 0, 6)
    return h, H


def cord_hand(o, yaw, tie):
    A = rot(yaw)
    d = 1 if np.linalg.norm(o + A @ V(0.5, 2, 0) - tie) < np.linalg.norm(o + A @ V(-0.5, 2, 0) - tie) else -1
    return o + A @ V(0.52 * d, 1.75, 0.35)


def stair_y(s):
    return TH * sat((s - 3.0) / RL)


RUN0 = V(TD[0] + SX, base, TD[2] + 4.5 + RL + 3.0)


def run_s(t):
    return 3.16 * (t - T_OGLUM) + 8.6


def run_pos(t):
    s = run_s(t)
    return RUN0 + V(0, stair_y(s), -s)


GUESTS = [(guest, -0.9), (fur, 0.9), (gezgin, -0.7), (guest, 0.9)]
V_WALK = 0.85 * 2.3


def guests(m, t, t0, x0, direction, look=0.0):
    """Four guests in a file on the bridge; the second one pulls the red suitcase."""
    yaw = direction * pi / 2
    for i, (spec, dz) in enumerate(GUESTS):
        p0 = V(x0 - direction * 2.5 * i, BRIDGE[1], BRIDGE[2] + dz * direction)
        s = V_WALK * (t - t0) + 40.0
        p0 = p0 - rot(yaw)[:, 2] * 40.0
        hold = None
        if i == 1:
            hold = lambda o, A: o + A @ V(0.45, 1.15, -0.5)  # noqa: E731
        h, H, o, A = yuru(m, t + i * 0.37, spec, p0, yaw, s + i * 0.31, id=f"misafir{i}", hold=hold,
                          expression="smile" if i % 2 else None, turn=look * (0.5 + 0.2 * i))
        m.air.breath(h, H, t + i)
        if i == 1:
            grip = o + A @ V(0.45, 1.15, -0.5)
            c = o + A @ V(0.45, 0.72, -1.25)
            m.rod(grip, c + A @ V(0, 0.5, 0.2), 0.03, 35, 0, 6)
            m.box(c, V(0.62, 0.95, 0.36), 54, 0, A)
            m.box(c + A @ V(0, 0.2, 0), V(0.66, 0.07, 0.4), 35, 0, A)
            m.box(c + A @ V(0, -0.2, 0), V(0.66, 0.07, 0.4), 35, 0, A)
            for dx in (-0.22, 0.22):
                m.ball(c + A @ V(dx, -0.55, 0), 0.1, 35, n=8, m=6)


# ---- the two explanations ----------------------------------------------------
LAYERS = [(0.6, 24, None), (0.5, 68, None), (0.5, 24, T_KAR), (0.2, 60, T_KAT1), (0.55, 68, T_KAT2), (0.6, 24, T_BIRIKIR)]


def layers(m, fx, t):
    """Kar kat kat birikir: slabs land on the beat; one thin layer is weak and lets go."""
    y = 0.0
    slip = ease(T_ZAYIF + 0.2, T_ZAYIF + 0.85, t)
    blink = t > T_ZAYIF - 0.05 and sin((t - T_ZAYIF) * 22) > -0.3
    for i, (h, k, t0) in enumerate(LAYERS):
        drop = 0.0 if t0 is None else 3.5 * (1 - ease(t0 - 0.22, t0, t))
        if t0 is not None and t < t0 - 0.22:
            y += h
            continue
        shift = V(1.3 * slip, -0.25 * slip, 0) if i > 3 else V(0, 0, 0)
        R = roll(-0.1 * slip) if i > 3 else np.eye(3)
        kk = 52 if (i == 3 and blink) else k
        m.box(EX + V(0, y + h / 2 + drop, 0) + shift, V(5.2 - 0.12 * i, h, 3.2 - 0.1 * i), kk, 0, R)
        if t0 is not None and 0 <= t - t0 < 0.5:
            fx.powder(EX + V(-2.6, y + 0.2, 1.7), (t - t0) / 0.5, 0.7)
        y += h
    if slip > 0.02:
        fx.emit(EX + V(2.9 + 1.2 * slip, 1.3, 1.2) + (_r[:3, :24].T - 0.5) * 1.6, 0.25 + 0.5 * _r[3, :24], 0.5 * sin(pi * slip), 1, _r[4, :24])


_tt = np.arange(T_BIRAK - 1, T_FREN + 3, 0.002)
T_GO = T_BIRAK - 0.1
_vv = np.array([9.0 * ease(T_GO, T_GO + 0.45, x) * (1 - ease(T_FREN, T_FREN + 0.32, x)) for x in _tt])
_dd = np.cumsum(_vv) * 0.002
CAR0 = V(EX[0] + 5.0, base, RZ)
FLIP = np.diag([-1.0, 1.0, 1.0])


def car_x(t):
    return float(np.interp(t, _tt, _dd))


def car_pos(t):
    return CAR0 - V(car_x(t), 0, 0)


def roof_y(x):
    """Height of the car's top surface at car coordinate x: roof, windscreen, bonnet."""
    return float(np.interp(x, [-9, 0.8, 1.25, 9], [2.53, 2.53, 1.47, 1.47]))


def car(m, fx, t, part):
    """The car roof: brush a handful every morning, or let a week pile up and brake once."""
    o = car_pos(t)
    dip = 0.085 * ease(T_FREN, T_FREN + 0.14, t) * (1 - ease(T_FREN + 0.35, T_FREN + 0.9, t))
    R = FLIP @ roll(-dip)
    spin = car_x(t) / 0.5

    def L(x, y, z):
        return o + R @ V(x, y, z)

    for x in (-1.45, 1.45):
        for z in (-0.98, 0.98):
            c = o + V(x, 0.5, z)
            m.ball(c, (0.5, 0.5, 0.24), 35, 0, n=16, m=8)
            m.ball(c + V(0, 0, 0.13 * np.sign(z)), (0.24, 0.24, 0.13), 57, n=10, m=6)
            m.box(c + V(0, 0, 0.25 * np.sign(z)), V(0.08, 0.42, 0.03), 35, 0, roll(spin))
    m.box(L(0, 1.0, 0), V(4.6, 0.8, 2.0), 58, 0, R)
    m.ball(L(2.3, 1.0, 0), (0.28, 0.4, 1.0), 58, 0, R, 12, 8)
    m.ball(L(-2.3, 1.0, 0), (0.24, 0.4, 1.0), 58, 0, R, 12, 8)
    m.box(L(2.42, 0.7, 0), V(0.22, 0.2, 2.1), 57, 0, R)
    m.box(L(-2.42, 0.7, 0), V(0.22, 0.2, 2.1), 57, 0, R)
    for z in (-0.65, 0.65):
        m.ball(L(2.5, 1.1, z), (0.1, 0.19, 0.24), 46, 0, R, 10, 6)
    # cabin: pillars, open windows, a roof
    for z in (-0.93, 0.93):
        m.rod(L(1.12, 1.4, z), L(0.72, 2.42, z), 0.07, 58)
        m.rod(L(-1.38, 1.4, z), L(-1.12, 2.42, z), 0.07, 58)
        m.rod(L(-0.25, 1.4, z), L(-0.25, 2.42, z), 0.055, 58)
    m.box(L(-0.2, 2.47, 0), V(2.1, 0.12, 2.0), 58, 0, R)
    m.box(L(-1.27, 1.9, 0), V(0.08, 1.0, 1.8), 35, 0, R @ roll(-0.25))
    if part == 2:  # the driver, seen through the open windows
        lurch = ease(T_FREN, T_FREN + 0.18, t) * (1 - 0.6 * ease(T_FREN + 0.4, T_FREN + 1.0, t))
        seat = L(-0.35, -0.9, 0)
        wheel = L(0.42, 1.72, 0)
        pose(m, t, surucu, seat, -pi / 2, nod=0.12 * lurch, lean=0.22 * lurch,
             feet=[(L(0.5, 0.75, -0.2), None), (L(0.5, 0.75, 0.2), None)],
             hands=[wheel + V(0, 0, 0.26), wheel + V(0, 0, -0.26)], id="surucu",
             expression="surprised" if t > T_FREN + 0.1 else "smile")
        m.ball(wheel, (0.07, 0.3, 0.3), 35, n=12, m=6)
    if part == 1:  # a thin cap of snow that one arm clears
        left = 1 - ease(T_SUPUR, T_SUPUR + 0.75, t)
        if left > 0.02:
            w = 2.0 * left
            m.ball(L(-1.2 + w / 2, 2.6, 0), (w / 2 + 0.04, 0.2, 0.95), 24, 0, R, 16, 9)
        sweep = ease(T_SUPUR, T_SUPUR + 0.75, t)
        if 0.02 < sweep < 1:
            fx.powder(L(0.8 - 2.0 * sweep, 2.7, 0.3), sweep * 0.9, 1.1)
    else:  # seven days of snow, then the first brake
        n = sum(t >= T_HAFTA + (T_BIRAK - T_HAFTA) * j / 6 for j in range(7))
        slide = ease(T_FREN, T_FREN + 0.6, t)
        for j in range(int(n)):
            tj = T_HAFTA + (T_BIRAK - T_HAFTA) * j / 6
            pop = 1 + 0.3 * gesture(t, tj, tj + 0.25)
            for i in range(5):
                x = lerp(-1.05 + 0.42 * i, 0.95 + 0.34 * i + 0.03 * (j - 3), slide)
                off = sat((x - 0.8) / 0.45)
                y = roof_y(x) + (0.1 + 0.17 * j * pop) * (1 - 0.6 * off)
                bump = off * sat((1.5 - x) / 0.25)
                m.ball(L(x, y, 0), (0.33, 0.13, 0.97), 24, (i + j) % 2, R @ roll(-1.0 * bump), 14, 8)
        if 0 < t - T_FREN < 1.1:
            fx.powder(L(1.5, 2.0, 0.3), (t - T_FREN) / 1.1, 1.2)


def brusher(m, t):
    """The driver behind the car, sweeping the roof with one arm, then showing the handful."""
    o = CAR0 + V(0.2, 0, -1.75)
    yaw = -0.25
    sweep = ease(T_SUPUR, T_SUPUR + 0.75, t)
    show = ease(T_AVUC - 0.25, T_AVUC + 0.1, t)
    reach = ease(T_HER4 + 0.1, T_SUPUR, t)
    hand = lerp(o + V(-0.55, 2.0, 0.5), CAR0 + V(-0.75 + 1.9 * sweep, 2.9 + 0.12 * sin(sweep * pi), -0.4), reach)
    hand = lerp(hand, o + V(-0.72, 3.0, 0.6), show)
    h, H = pose(m, t, surucu, o, yaw, turn=0.3 * reach * (1 - show) - 0.2 * show, nod=0.14 * reach * (1 - show),
                hands=[hand, None], id="surucu", expression="smile" if show > 0.5 else "neutral")
    m.air.breath(h, H, t)
    if show > 0.3:
        m.ball(hand + V(-0.02, 0.17, 0.05), 0.16 * show, 24, n=10, m=7)


# ---- storm -------------------------------------------------------------------
SUNS["tipi"] = ((-0.5, 0.74, 0.3), 0.0, 0.1)
SUNS["aksam"] = ((-0.86, 0.3, -0.22), 0.85, 0.07)
_s = np.random.default_rng(77).random((6, 2600))


def blizzard(m, t, amount):
    n = int(2600 * amount)
    if n < 8:
        return
    eye = m.eye
    a, b, c, d, e, g = _s[:, :n]
    span = 16.0
    pos = np.stack((a, b, c), 1) * span + V(8.5, -3.2, 4.5) * t
    m.air.emit(eye + (pos - eye) % span - span / 2, 0.02 + 0.06 * d**2, 0.55 + 0.4 * e, 0, e)
    k = 70
    sp = V(34, 9, 34)
    pos = np.stack((a[:k], b[:k], c[:k]), 1) * sp + V(6.0, -0.3, 3.0) * t
    m.air.emit(eye + (pos - eye) % sp - sp / 2, 2.0 + 2.6 * d[:k], 0.13 * amount * (0.4 + e[:k]), 2, g[:k])
    # a pale shell around the camera: the far bank and the sky go white
    m.ball(eye, 78.0, 42, n=24, m=14)


# ---- the flight: one unbroken move from the skier to the chimney ---------------
TAU0 = float(np.clip(3.3 - 1.25 * (T_DONUS - T_HAVA), 0.0, 1.2))
_anch = np.array([(T_HAVA, TAU0), (T_DONUS, 3.3), (T_DAG, 4.42), (T_OTELDEN, 6.4), (T_BACA, 7.35), (T_BIRDK, 8.55)])
_fw = PchipInterpolator(_anch[:, 0], _anch[:, 1])
_bw = PchipInterpolator(_anch[:, 1], _anch[:, 0])
_s0 = (_anch[1, 1] - _anch[0, 1]) / (_anch[1, 0] - _anch[0, 0])
_s1 = (_anch[-1, 1] - _anch[-2, 1]) / (_anch[-1, 0] - _anch[-2, 0])


def tau(t):
    """Scene seconds -> the flight's own clock. 'dönüş' lands on the carve, 'baca' on the chimney."""
    if t < _anch[0, 0]:
        return _anch[0, 1] + (t - _anch[0, 0]) * _s0
    if t > _anch[-1, 0]:
        return _anch[-1, 1] + (t - _anch[-1, 0]) * _s1
    return float(_fw(t))


def untau(x):
    if x < _anch[0, 1]:
        return _anch[0, 0] + (x - _anch[0, 1]) / _s0
    if x > _anch[-1, 1]:
        return _anch[-1, 0] + (x - _anch[-1, 1]) / _s1
    return float(_bw(x))


def flight(m, t):
    fx = m.air
    x = tau(t)
    m.uniforms.update(aval=x, front=dag.front(x), normalBlend=0.95 if x > 4.58 else 0.61, glint=(x - 1.23) * 1.6)
    cups = []
    if x < 6.26:
        dag.skier(m, x)
        dag.trail(m, x)
        dag.crack(m, x)
        dag.blocks(m, x, fx)
    elif x < 7.37:
        dag.blocks(m, x, fx)
    if x > 5.34:
        for i, z in enumerate([58.5, 62.5, 66.5, 70.5, 74.5]):
            cups.append(dag.tourist(m, x, z, 6.289, 1 + i % 2))
        for i, z in enumerate([62.5, 66.5, 70.5]):
            dag.tourist(m, x, z, 1.939, 2 - i % 2)
    if x > 7.19:
        growth = ease(7.19, 7.42, x)
        for i in range(24):
            a = i * 2.4
            r = 0.716 / max(abs(cos(a)), abs(sin(a)))
            q = V(9.6 + cos(a) * r, base + 15.32 + 0.079 * cos(i * 13.4), 74 + sin(a) * r)
            m.ball(q, V(0.328, 0.265 + 0.036 * sin(i * 1.99), 0.324) * growth, 24, n=14, m=8)
    cloud = dag.particles(x, cups)
    if cloud is not None:
        fx.emit(cloud[:, :3], *cloud[:, 3:].T)


# ---- every frame ---------------------------------------------------------------
LEFT_SHOTS = ("acilis", "vadi", "teras", "sel", "kosu", "oglum", "tipi", "final", "donus")


def animate(m, t):
    s = m.shot
    fx = m.air
    m.uniforms.update(aval=0.0, front=dag.front(0), whiteout=0.0)
    if s == "ucus":
        flight(m, t)
        return
    for top in pots:
        fx.smoke(top, t + top[0], 1.25)
    if s == "soru":
        dag.skier(m, 1.48)
        return
    if s not in ("kat", "araba1", "araba2"):
        fx.smoke(V(9.6, base + 17.89, 74), t, 1.17)

    storm = 0.0
    if s == "tipi":
        storm = ease(T_SONRA - 0.2, T_SONRA + 1.3, t)
    elif s == "sus":
        storm = 1.0
    if storm > 0:
        m.uniforms.update(whiteout=storm)
        blizzard(m, t, storm)

    # the cannon side ---------------------------------------------------------
    if s in LEFT_SHOTS:
        mz, tie = cannon(m, t)
        fire(m, fx, t, mz)
    if s in ("acilis", "vadi", "sel"):
        fired = t > T_TOP1 + 0.3 if s == "acilis" else False
        h, H = gunner(m, t, topcu, tie, -0.55, "topcu", "smile" if fired else "determined", turn=0.35)
        fx.breath(h, H, t)
    if s == "teras":
        yaw = face(TS + V(2.6, 0, 2.3), TS)
        if t < T_CIKIYOR:
            dist = 3.4 * sat((t - (T_CIKIYOR - 1.74)) / 1.74)
            h, H, _, _ = yuru(m, t, topcu, TS - rot(yaw)[:, 2] * 3.4, yaw, dist, id="topcu", expression="determined")
        else:
            h, H = gunner(m, t, topcu, tie, yaw, "topcu", "smile" if t > T_BUM + 0.35 else "determined", turn=0.15)
        fx.breath(h, H, t)
    if s == "kosu":
        h, H, _, _ = yuru(m, t, muhtar, RUN0, pi, run_s(t), y_of=stair_y, stride=0.93, running=True, id="muhtar",
                          expression="surprised")
        fx.breath(h, H, t)
        for j in range(3):
            fx.powder(RUN0 + V(0, 0.2, -1.0 - j), (t - T_MUHTAR + 0.9 - j * 0.3) / 0.8, 0.8)
    if s == "oglum":
        my = face(MP, TS)
        shout = gesture(t, T_OGLUM - 0.15, T_KARSI + 0.4)
        arm = MP + rot(my) @ V(0.62, 3.25 + 0.28 * sin(t * 15) * shout, 0.55)
        h, H = pose(m, t, muhtar, MP, my, nod=-0.1 * shout + 0.05 * sin(t * 9), lean=0.12,
                    hands=[None, arm] if shout > 0.05 else None, id="muhtar", expression="surprised")
        fx.breath(h, H, t)
        ty = face(TS, MP)
        shrug = gesture(t, T_GOMMEYE - 0.1, T_KARSI + 0.5)
        hands = [TS + rot(ty) @ V(d * 0.8, 2.0 + 0.5 * shrug, 0.35) for d in (-1, 1)]
        h, H = pose(m, t, topcu, TS, ty, turn=0.25, nod=0.05, hands=hands if shrug > 0.05 else None, id="topcu",
                    expression="smile")
        fx.breath(h, H, t + 0.5)
    if s == "tipi":
        yaw = face(TS, CN + V(-3, 0, -6))
        h, H = gunner(m, t, topcu, tie, yaw, "topcu", "determined", turn=0.1)
        fx.breath(h, H, t)
    if s == "final":
        yaw = YAWF
        fired = t > FIRES[3] + 0.2
        h, H = gunner(m, t, muhtar, tie, yaw, "muhtar", "surprised" if fired else "smile", turn=0.1)
        fx.breath(h, H, t)
        o = TD + V(3.4, 0, 1.8)
        ty = face(o, TS)
        h, H = pose(m, t, topcu, o, ty, turn=-0.2, hands=[o + rot(ty) @ V(0.22, 1.9, 0.42), o + rot(ty) @ V(-0.22, 2.0, 0.42)],
                    id="topcu", expression="smile")
        fx.breath(h, H, t + 0.6)
        fx.snow(m.eye, t, count=160, span=14)

    # the quiet side ------------------------------------------------------------
    if s in ("rakip", "sus", "vadi"):
        yaw = -0.85 if s == "rakip" else -0.5
        hush = ease(T_TERSINI - 0.25, T_TERSINI + 0.15, t) if s == "rakip" else 1.0 if s == "sus" else 0.0
        hand = RV + rot(yaw) @ V(0.08, 2.63, 0.64)
        h, H = pose(m, t, rakip, RV, yaw, turn=0.12 * sin(t * 1.2), nod=-0.04,
                    hands=[None, hand] if hush > 0.5 else None, id="rakip",
                    expression="blink" if s == "sus" else "smile")
        fx.breath(h, H, t)
    if s == "sus":
        rise = ease(T_KARSI2 - 0.3, T_HAVA + 0.2, t)
        m.ball(GAUGE + up * (0.3 + 2.2 * rise) * 0.5, (1.5 + 0.6 * rise, (0.3 + 2.2 * rise) * 0.62, 1.4), 24, n=18, m=10)
    if s == "pist":
        yaw = face(RIV2, RW(-3.2, 0, 50))
        o = RIV2
        hands = [o + rot(yaw) @ V(0.22, 1.9, 0.42), o + rot(yaw) @ V(-0.22, 2.0, 0.42)]
        h, H = pose(m, t, rakip, o, yaw, nod=-0.05, hands=hands, id="rakip",
                    expression="blink" if T_DOKUN2 + 0.25 < t < T_DOKUN2 + 0.6 else "smile")
        fx.breath(h, H, t)
    if s == "kopru":
        guests(m, t, T_BUTUN, -50.0, 1)
    if s == "donus":
        guests(m, t, T_ERTESI, -44.0, -1)
        fx.snow(m.eye, t, count=160, span=14)

    # the two explanations ---------------------------------------------------------
    if s == "kat":
        layers(m, fx, t)
    if s == "araba1":
        car(m, fx, t, 1)
        brusher(m, t)
    if s == "araba2":
        car(m, fx, t, 2)


# ---- camera ----------------------------------------------------------------


def K(t, eye, aim, fov, bank=0):
    return (t, tuple(eye), tuple(aim), fov, bank)


C1 = lambda t: car_pos(t)  # noqa: E731
G1 = lambda t: V(-50.0 + V_WALK * (t - T_BUTUN), BRIDGE[1], BRIDGE[2])  # noqa: E731
G2 = lambda t: V(-44.0 - V_WALK * (t - T_ERTESI), BRIDGE[1], BRIDGE[2])  # noqa: E731
_fk = dag.flight()
_fq = [(-0.08, [-3, 3.5, 5], [0, 1.6, 0], 54, 4), (0.44, [-1, 2.52, 3], [0, 2.18, 0], 49, -6),
       (1.12, [-0.57, 2.52, 2.74], [0, 2.16, 0], 48, -5), (1.65, [1.58, 1.78, 5.3], [0, 0.44, 0], 57, -2)]
_qs = (T_KAR - T_BIRDK) / 1.65
YAWF = face(TS, CN + V(-2.5, 0, -6))
HANDF = cord_hand(TS, YAWF, CN + up * 0.98 - AIM * 0.85 + up * 0.3)

shots = [
    Shot("acilis", 0, [
        K(-0.5, CN + V(7.5, 3.6, 13.5), CN + V(-4.0, 3.6, 0), 56),
        K(1.5, CN + V(4.4, 2.2, 9.6), CN + V(0.2, 2.7, 0), 49),
        K(T_TOP1 - 0.35, CN + V(3.0, 1.7, 7.2), CN + V(0.9, 2.7, 0), 44),
        K(T_TOP1 + 0.6, CN + V(2.6, 1.9, 7.6), CN + V(-1.0, 7.0, -14), 52),
        K(T_BAKIN + 0.4, CN + V(2.3, 2.2, 7.9), TG + up * 3, 50),
    ], light="dawn", shadow=((-76, 0, 68), 22), sd=0.3),
    Shot("vadi", T_BAKIN, [
        K(T_BAKIN - 0.5, V(-132, base + 31, 58), V(-84, base + 5, 72), 58),
        K(T_KARSILIKLI + 0.6, V(-106, base + 35, 64), V(-46, base + 0, 80), 56),
        K(T_KAYAKCILAR + 0.3, V(-80, base + 28, 78), V(-10, base + 4, 76), 52),
        K(T_HER3 + 0.5, V(-52, base + 16, 88), V(8, base + 7, 68), 46),
    ], light="dawn", shadow=((-40, 0, 75), 85), sd=0.4),
    Shot("teras", T_HER3, [
        K(T_HER3 - 0.4, CN + V(-3.6, 2.3, -7.6), CN + V(1.6, 2.2, 2.6), 46),
        K(T_BUM - 0.25, CN + V(-2.0, 1.5, -5.0), CN + V(1.0, 2.5, 1.0), 42),
        K(T_BUM + 0.3, CN + V(-2.4, 1.3, -5.8), CN + V(0.8, 2.8, 1.0), 46),
        K(T_SEL + 0.5, CN + V(-2.5, 1.3, -6.0), CN + V(0.8, 2.8, 1.0), 46),
    ], light="dawn", shadow=((-76, 0, 68), 18), sd=0.2),
    Shot("sel", T_SEL, [
        K(T_SEL - 1.0, V(-77, base + 21.5, 104), V(-86, base + 9, 58), 50),
        K(T_SEL + 0.9, V(-80, base + 20, 97), V(-86.4, base + 7.8, 52), 48),
        K(T_MUHTAR - 0.6, V(-82.6, base + 18.8, 91), V(-86.8, base + 6.7, 46), 46),
        K(T_MUHTAR + 1.0, V(-85, base + 17.5, 85), V(-87, base + 5.5, 40), 44),
    ], light="dawn", shadow=((-85, 0, 60), 40), sd=0.35),
    Shot("kosu", T_MUHTAR, [
        K(T_MUHTAR - 0.4, TD + V(SX + 2.2, 3.4, -0.4), run_pos(T_MUHTAR - 0.4) + up * 2.4, 46),
        K(T_OGLUM + 0.3, TD + V(SX + 1.3, 3.0, 0.2), run_pos(T_OGLUM + 0.3) + up * 2.6, 40),
    ], light="dawn", shadow=((-74, 0, 74), 18), sd=0.25),
    Shot("oglum", T_OGLUM, [
        K(T_OGLUM - 0.3, TD + V(-1.6, 3.3, -8.0), lerp(TS, MP, 0.5) + up * 2.5, 50),
        K(T_GOMMEYE + 0.4, TD + V(0.6, 3.0, -5.2), MP + HEAD + V(-0.5, 0, 0), 40),
        K(T_KARSI + 0.3, TD + V(2.6, 3.0, -4.4), MP + HEAD, 36),
    ], light="dawn", shadow=((-74, 0, 70), 16), sd=0.3),
    Shot("rakip", T_KARSI, [
        K(T_KARSI - 0.4, RV + V(-5.5, 2.4, 5.0), RV + HEAD + up * 1.2, 46),
        K(T_TERSINI, RV + V(-4.2, 2.7, 4.0), RV + HEAD, 38),
        K(T_TOPU - 0.2, RV + V(-4.0, 2.7, 3.8), RV + HEAD, 38),
        K(T_TOPU + 0.25, V(1.5, base + 3.0, 91.5), SUS + up * 3.0, 40),
        K(T_ZILI + 0.25, V(5.5, base + 3.2, 91.5), BELL + up * 0.7, 40),
        K(T_KAPI + 0.3, V(9.0, base + 2.8, 90.5), DOOR + up * 2.2, 42),
        K(T_YASAK + 0.1, V(9.2, base + 2.6, 89.3), DOOR + up * 2.1, 38),
        K(T_BUTUN + 0.3, V(9.3, base + 2.6, 88.8), DOOR + up * 2.1, 37),
    ], light="noon", shadow=((2, 0, 80), 24), sd=0.16, fast=((T_TOPU - 0.2, T_KAPI + 0.4),)),
    Shot("kopru", T_BUTUN, [
        K(T_BUTUN - 0.4, G1(T_BUTUN - 0.4) + V(13.0, 5.4, 5.0), G1(T_BUTUN - 0.4) + V(-2, 1.6, 0), 48),
        K(T_ONLARIN + 0.4, G1(T_ONLARIN + 0.4) + V(8.0, 3.4, 3.6), G1(T_ONLARIN + 0.4) + V(-2, 2.0, 0), 42),
    ], light="noon", shadow=((-41, 0, 94), 26), sd=0.3),
    Shot("pist", T_ONLARIN, [
        K(T_ONLARIN - 0.4, RW(1.0, 4.2, -3), RW(0.5, 0.3, 20), 56),
        K(T_PURUZ + 0.9, RW(0.4, 2.3, 13), RW(0.2, 0.2, 34), 54),
        K(T_DOKUN, RW(0.0, 2.0, 30), RW(-1.5, 0.5, 48), 50),
        K(T_CUNKU - 0.3, RW(-1.6, 2.4, 43), RW(-5.5, 1.6, 55), 46),
        K(T_DOKUN2, RW(-3.4, 2.8, 50), RIV2 + HEAD, 40),
        K(T_SONRA + 0.3, RW(-3.8, 2.9, 51.5), RIV2 + HEAD, 36),
    ], light="alpine", shadow=((0, -8, 36), 62), sd=0.3),
    Shot("tipi", T_SONRA, [
        K(T_SONRA - 0.4, CN + V(-9.0, 6.0, -12.0), CN + V(5.0, 0.5, 7.0), 56),
        K(T_TIPI + 0.3, CN + V(-4.2, 2.8, -6.0), TS + HEAD, 46),
        K(T_ATMAYA - 0.05, CN + V(-2.8, 2.0, -4.4), CN + V(0.6, 2.2, 0.4), 42),
        K(T_ATMAYA + 0.3, CN + V(-3.2, 1.8, -5.2), CN + V(0.5, 2.5, 0.4), 46),
        K(T_KARSI2 + 0.3, CN + V(-3.3, 1.8, -5.4), CN + V(0.5, 2.5, 0.4), 46),
    ], light="tipi", shadow=((-76, 0, 68), 18), sd=0.2),
    Shot("sus", T_KARSI2, [
        K(T_KARSI2 - 0.3, RV + V(-3.0, 2.8, 6.0), RV + HEAD + V(0.7, -0.4, 0), 42),
        K(T_HAVA + 0.3, RV + V(-2.2, 2.9, 4.6), RV + HEAD + V(0.3, 0, 0), 36),
    ], light="tipi", shadow=((0, 0, 84), 16), sd=0.3),
    Shot("ucus", T_HAVA, [(untau(k[0]), *k[1:]) for k in _fk],
         sd=0.126, light="alpine", shadow=((0, -8, 36), 62),
         fast=((untau(2.13), untau(3.44)), (untau(4.92), untau(7.35))), rush=((untau(170 / 30), untau(213 / 30)),)),
    Shot("soru", T_BIRDK, [(T_BIRDK + a * _qs, *k) for a, *k in _fq],
         sd=0.121, light="alpine", shadow=((0, 0, 0), 32)),
    Shot("kat", T_KAR, [
        K(T_KAR - 0.4, EX + V(-7.5, 4.2, 9.0), EX + V(0, 1.3, 0), 44),
        K(T_BIRIKIR + 0.4, EX + V(-5.5, 3.2, 8.4), EX + V(0.2, 1.6, 0), 42),
        K(T_ZAYIF + 0.1, EX + V(-4.0, 2.7, 9.2), EX + V(0.5, 1.4, 0.5), 42),
        K(T_ARABA + 0.3, EX + V(-2.6, 2.5, 9.2), EX + V(0.9, 1.3, 0.5), 41),
    ], light="noon", shadow=((112, 0, 104), 14), sd=0.25),
    Shot("araba1", T_ARABA, [
        K(T_ARABA - 0.4, CAR0 + V(-7.5, 3.4, 10.5), CAR0 + V(0, 1.5, 0), 44),
        K(T_HER4, CAR0 + V(-5.0, 3.5, 8.0), CAR0 + V(0.1, 2.2, -0.3), 40),
        K(T_SUPUR + 0.45, CAR0 + V(-2.6, 3.9, 6.4), CAR0 + V(0.2, 2.6, -0.6), 36),
        K(T_AVUC + 0.25, CAR0 + V(-0.6, 3.7, 5.6), CAR0 + V(0.0, 2.8, -1.5), 33),
        K(T_HAFTA + 0.3, CAR0 + V(0.2, 3.7, 5.4), CAR0 + V(0.0, 2.8, -1.5), 32),
    ], light="noon", shadow=((116, 0, 134), 16), sd=0.25),
    Shot("araba2", T_HAFTA, [
        K(T_HAFTA - 0.4, CAR0 + V(-2.5, 4.6, 9.0), CAR0 + V(0.2, 2.6, 0), 42),
        K(T_BIRAK - 0.1, CAR0 + V(-5.5, 3.2, 9.0), CAR0 + V(-0.2, 2.0, 0), 44),
        K(T_FREN - 0.25, C1(T_FREN - 0.25) + V(-7.5, 2.9, 7.5), C1(T_FREN - 0.25) + V(-0.6, 1.8, 0), 44),
        K(T_FREN + 0.4, C1(T_FREN + 0.4) + V(-6.6, 2.8, 6.4), C1(T_FREN + 0.4) + V(-0.9, 1.8, 0), 40),
        K(T_CAMA + 0.2, C1(T_CAMA + 0.2) + V(-6.0, 2.8, 5.4), C1(T_CAMA + 0.2) + V(-1.1, 1.8, 0), 37),
        K(T_ERTESI + 0.3, C1(T_ERTESI) + V(-5.6, 2.8, 5.0), C1(T_ERTESI) + V(-1.1, 1.8, 0), 36),
    ], light="noon", shadow=((112, 0, 134), 18), sd=0.2, fast=((T_BIRAK - 0.2, T_FREN + 0.5),)),
    Shot("donus", T_ERTESI, [
        K(T_ERTESI - 0.4, G2(T_ERTESI - 0.4) + V(-9.0, 3.3, -3.0), G2(T_ERTESI - 0.4) + up * 2.3, 44),
        K(T_TOPUN + 0.4, G2(T_TOPUN + 0.4) + V(-7.0, 3.0, -2.9), G2(T_TOPUN + 0.4) + V(1, 2.3, 0), 40),
    ], light="aksam", shadow=((-48, 0, 94), 26), sd=0.3),
    Shot("final", T_TOPUN, [
        K(T_TOPUN - 0.4, HANDF + V(1.8, -0.1, -3.6), HANDF + V(-0.45, -0.3, 0), 30),
        K(T_CEKIYOR + 0.3, HANDF + V(1.0, 0.0, -3.7), HANDF + V(-0.2, -0.3, 0), 30),
        K(T_MUHTAR2 + 0.3, CN + V(-1.4, 2.7, -4.2), TS + HEAD, 34),
        K(T_PIJAMA2 + 0.1, CN + V(-2.4, 2.5, -5.6), TS + up * 2.1, 44),
        K(FIRES[3] + 0.35, CN + V(-3.2, 2.2, -6.8), CN + V(0.7, 2.5, 0.6), 50),
        K(LENGTH + 0.6, CN + V(-3.5, 2.3, -7.4), CN + V(0.7, 2.7, 0.6), 50),
    ], light="aksam", shadow=((-76, 0, 68), 18), sd=0.2),
]

# ---- sound: quiet cues, all on words -----------------------------------------
cues = [(0.15, "wind")]
cues += [(f, "thump") for f in FIRES]
cues += [(f + 0.85, "pass") for f in FIRES[:2]]
cues += [(T_MUHTAR + 0.31 * j, "step") for j in range(6)]
cues += [(T_ZILI, "chime"), (T_KAPI, "click"), (T_TOPU, "click")]
cues += [(T_BUTUN + 0.43 * j, "step") for j in range(7)]
cues += [(T_SONRA - 0.1, "wind"), (T_SONRA + 0.9, "wind"), (T_SONRA + 0.5, "pass"), (T_KARSI2, "wind"), (T_KARSI2 + 0.8, "wind")]
cues += [(untau(0.22), "chime"), (untau(1.7), "ski"), (untau(3.24), "pass"), (untau(3.724), "crack"), (untau(3.724), "thump"),
         (untau(4.41), "rumble"), (untau(4.81), "thump"), (untau(5.69), "pass"), (untau(6.11), "pass"),
         (untau(7.193), "thump"), (T_BIRDK, "chime")]
cues += [(T_KAR, "click"), (T_KAT1, "click"), (T_KAT2, "click"), (T_BIRIKIR, "click"), (T_ZAYIF + 0.2, "crack")]
cues += [(T_SUPUR, "pass"), (T_FREN, "ski"), (T_FREN + 0.45, "thump")]
cues += [(T_ERTESI + 0.43 * j, "step") for j in range(4)]
cues = sorted(c for c in cues if 0 <= c[0] < LENGTH)

scene = Scene(length=LENGTH, shots=shots, world=world, animate=animate, cast=CAST, cues=cues,
              signs=("•  H U Z U R   O T E L  •", "SUS!", "YASAK"),
              shader=(HERE / "cig.glsl").read_text(encoding="utf-8"))
