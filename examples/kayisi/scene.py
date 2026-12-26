"""Don gecesi: iki komşu kayısı bahçesi. Bütün zamanlar words.json'dan okunur,
ses değişince sahneler kendiliğinden yeniden oturur.
Bu dosya Türkçe sürümün (animasyon-motoru) kendi örneğidir, özgün motorda yoktur."""

import json
import re
from math import atan2, cos, pi, sin
from pathlib import Path

import numpy as np

from engine.animation import gesture
from engine.camera import Shot
from engine.characters import CharacterSpec, pose
from engine.characters.presets import baker, guest, mayor
from engine.core import V, ease, lerp, rot, up
from engine.environments import bank, frost, house, lantern, pine, terrain
from engine.scene import Scene

HERE = Path(__file__).parent
WORDS = json.loads((HERE / "words.json").read_text(encoding="utf-8"))


def _n(s):
    return re.sub(r"[^\wçğıöşüâ]", "", s.lower().replace("I", "ı").replace("İ", "i"))


def W(word, k=0, end=False):
    """Start (or end) time of the k-th word that begins with `word`."""
    hits = [w for w in WORDS if _n(w["w"]).startswith(_n(word))]
    return hits[k]["e" if end else "s"]


LENGTH = round(WORDS[-1]["e"] + 0.9, 2)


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
        cur.append(w)
        text = " ".join(x["w"] for x in cur)
        if len(cur) == 3 or len(text) > 15 or w["w"].rstrip('"')[-1:] in ".,?!:":
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


CHUNKS = _chunks()
_fonts = {}


def my_caption(frame, t, words):
    _altyazi(frame, t)
    _etiketler(frame, t)


def _altyazi(frame, t):
    from PIL import Image, ImageDraw

    # the newest chunk that has started; it stays 0.3 s after its last word
    ch = next((c for c in reversed(CHUNKS) if c[0]["s"] - 0.03 <= t), None)
    if ch is None or t >= ch[-1]["e"] + 0.3:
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


def _etiketler(frame, t):
    """Two temperature tags over the frozen blossom."""
    from PIL import Image, ImageDraw

    H, Wd = frame.shape[:2]
    size = round(Wd * 0.066)
    if T_SIFIR - 0.6 <= t < T_SABAH:
        k2 = min(1.0, (t - T_SIFIR + 0.6) / 0.15)
        for text, cx, cy, col in (("DIŞARISI -4°C", 0.5, 0.2, (150, 200, 255)), ("BUZUN İÇİ 0°C", 0.5, 0.39, (217, 119, 87))):
            fs = round(size * 0.82)
            g = _yazi(fs)
            tw = g.getlength(text)
            bx = [int(Wd * cx - tw / 2 - fs * 0.4), int(H * cy - fs * 0.75), int(Wd * cx + tw / 2 + fs * 0.4), int(H * cy + fs * 0.75)]
            r2 = frame[bx[1]:bx[3], bx[0]:bx[2]]
            im2 = Image.fromarray(r2[:, :, ::-1]).convert("RGBA")
            o2 = Image.new("RGBA", im2.size, (0, 0, 0, 0))
            d2 = ImageDraw.Draw(o2)
            d2.rounded_rectangle([0, 0, im2.size[0] - 1, im2.size[1] - 1], round(fs * 0.16), fill=(8, 8, 10, int(224 * k2)),
                                 outline=(*col, int(255 * k2)), width=max(1, fs // 16))
            d2.text((im2.size[0] / 2, im2.size[1] / 2 + fs * 0.04), text, font=g, fill=(*col, int(255 * k2)), anchor="mm")
            r2[:] = np.asarray(Image.alpha_composite(im2, o2).convert("RGB"))[:, :, ::-1]


import engine.renderer as _renderer

_renderer.caption = my_caption

# ---- beat times, all taken from the voice --------------------------------
T_BAKIN = W("bakın")
T_CICEK1 = W("çiçeklerde")
T_DON2 = W("nisanda")
T_KOMSU = W("komşusu")
T_OGLUM = W("oğlum")
T_KARSI = W("karşı")
T_AGAC = W("ağaçları")
T_SEFER = W("sefer") - 0.3
T_SOBA = W("sobalar")
T_KOY = W("bütün", 1)
T_GECE = W("gece", 2)
T_EKSI = W("eksi")
T_ADAM2 = W("adam", 1)
T_KAPAT = W("kapatmadı")
T_BUZ = W("buz", 1)
T_CAM = W("cam")
T_SONRA = W("sonra")
T_RUZGAR = W("rüzgar")
T_UCUP = W("uçup")
T_KARARDI = W("karardı")
T_BIRDK = W("dakika") - 0.25
T_SU = W("su", 1)
T_DONAN = W("donan")
T_SOBA2 = W("soba", 2)
T_HORTUM2 = W("hortum", 1)
T_SIFIR = W("sıfır")
T_SABAH = W("sabah", 2)
T_ERIDI = W("eridi")
T_KOMSU2 = W("komşu", 1)
T_HORTUMUN = W("hortumun")

# ---- cast ----------------------------------------------------------------
adam = CharacterSpec("Adam", "knit", "#ffdcb4", "#4f7d3a", "#f3e2b0", hat="#3f6a31",
                     ratio=1.07, band=(1.03, 1.11), expression="determined")
komsu = CharacterSpec("Komsu", "swept", "#ffd0a0", "#7a4a2c", "#e9c98a", hair="#3a2620",
                      ratio=1.06, band=(1.02, 1.10), expression="squint")
sobaci = CharacterSpec("Sobaci", "plain", "#ffe2c4", "#8f2f2a", "#c9352d", hair="#2b1a22",
                       ratio=1.06, band=(1.02, 1.10), expression="smile")
CAST = (adam, komsu, sobaci, guest, baker, mayor)

# ---- layout ----------------------------------------------------------------
FENCE_X = 0.0
HERO = V(-3.6, 0, 7.0)
HTREE = V(-6.9, 0, 8.0)
KOMSU = V(-0.6, 0, 4.5)
RIVAL = V(3.9, 0, 5.4)
STOVES = [V(3.4 + 3.1 * (i % 3), 0, 4.0 - 5.0 * (i // 3)) for i in range(6)]
FIRE = STOVES[1]
CROWD = [(guest, 1.55, 0.7), (baker, -1.5, 0.3), (mayor, 0.2, -1.7)]
LEFT = [HTREE, V(-10.6, 0, 6.2), V(-5.0, 0, 2.6), V(-8.8, 0, 1.6),
        V(-12.8, 0, 2.6), V(-5.6, 0, -3.6), V(-10.2, 0, -4.4), V(-14.0, 0, -3.2)]
RIGHT = [V(5.0, 0, 1.4), V(8.2, 0, 1.6), V(11.4, 0, 1.2), V(5.0, 0, -4.0),
         V(8.2, 0, -4.2), V(11.6, 0, -4.6), V(6.4, 0, -8.5), V(10.0, 0, -9.0)]
REEL = V(-1.7, 0.5, 10.2)
TERMO = V(-0.3, 1.5, 6.0)


def ground(x, z):
    far = np.maximum(-z - 18, 0)
    return 0.012 * far**1.55 * (1 + 0.35 * np.sin(x * 0.11 + 1.3)) + 0.05 * np.sin(x * 0.4) * np.sin(z * 0.35)


def world(m):
    terrain(m, np.linspace(-90, 90, 120), np.linspace(-150, 40, 130), ground)
    rng = np.random.default_rng(11)
    for i in range(46):
        x, z = rng.uniform(-60, 60), rng.uniform(-75, -27)
        pine(m, V(x, float(ground(x, z)) - 0.1, z), rng.uniform(6, 13), i)
    for j in range(17):
        z = 12 - j * 1.6
        m.rod(V(FENCE_X, -0.1, z), V(FENCE_X, 2.0, z), 0.09, 44)
        m.ball(V(FENCE_X, 2.06, z), (0.13, 0.08, 0.13), 24, n=8, m=6)
    for y in (0.85, 1.6):
        m.box(V(FENCE_X, y, -0.8), V(0.08, 0.15, 25.6), 44)
    for i, (x, z, w) in enumerate([(-18, -19, 7), (18.5, -18, 8), (1, -25, 7.4), (-32, -23, 7)]):
        top = house(m, V(x, float(ground(x, z)), z), w=w, h=w * 0.8, c=0.3 + 0.2 * i)
        frost(m, top, 0.3)
    lantern(m, V(FENCE_X, 2.55, 7.2))
    for s in STOVES:
        m.shape(s, [0.02, 0.52, 0.58, 0.58, 0.52, 0.42], [0, 0.03, 0.15, 1.1, 1.24, 1.26], 35, n=18)
        m.rod(s + V(0.3, 1.2, 0), s + V(0.3, 2.5, 0), 0.1, 35, 0, 8)
    m.ball(REEL, (0.16, 0.5, 0.5), 59, n=14, m=9)
    m.rod(REEL - up * 0.6, REEL + up * 0.1, 0.05, 44, 0, 6)
    for x, z in [(-9, 11.4), (10.5, 9), (-14, 9)]:
        bank(m, V(x, 0.02, z), (1.9, 0.45, 1.3))


BRANCH = [(0.0, 0.62), (1.25, 0.5), (2.5, 0.68), (3.75, 0.45), (5.0, 0.58), (0.7, 0.2), (3.2, 0.25), (4.4, 0.85)]


def tree(m, o, seed, state=0.0, dead=0.0, near=True):
    """Apricot tree. state 0..1 = ice cover, dead 0..1 = frost-burnt blossom."""
    rng = np.random.default_rng(seed)
    h = 4.3 + 0.7 * rng.random()
    m.rod(o - up * 0.2, o + up * h * 0.52, 0.17, 22, 0, 8)
    fork = o + up * h * 0.48
    for j, (a, lift) in enumerate(BRANCH):
        a += seed * 0.7
        reach = 2.0 - lift * 0.9
        tip = fork + V(cos(a) * reach, h * (0.2 + lift * 0.5), sin(a) * reach)
        m.rod(fork, tip, 0.06, 22, 0, 6)
        if state > 0.05 and near:
            m.rod(lerp(fork, tip, 0.2), tip, 0.06 + 0.035 * state, 73, 0, 6)
        for q in range(9 if near else 4):
            u = 0.35 + 0.65 * (q + rng.random() * 0.7) / (9 if near else 4)
            p = lerp(fork, tip, u) + V(*(rng.random(3) - 0.5)) * (0.55 if near else 0.7)
            r = (0.13 if near else 0.24) + 0.07 * rng.random()
            lot = rng.random()
            dark = dead > lot * 0.8 + 0.08
            m.ball(p, r * (0.78 if dark else 1), 10 if dark else 30, n=8, m=6)
            if not dark:
                m.ball(p + V(0.04, 0.07, 0.05), r * 0.5, 13, n=6, m=5)
            if state > 0.05 and (near or q == 0):
                if near and lot < state * 0.3:
                    m.ball(p, r * 1.15, 73, n=8, m=6)
                frost(m, p - up * r * 0.5, 0.45 * state * (0.5 + lot))


def hose(m, hand, t, on=1.0, aim=None):
    """Hose from the reel to the hand and a jet of water toward `aim`."""
    mid = lerp(REEL, hand, 0.5)
    pts = [REEL - up * 0.4, V(mid[0], 0.04, mid[2] + 0.5), V(hand[0] + 0.3, 0.04, hand[2] + 0.9), hand - up * 1.0, hand]
    for a, b in zip(pts, pts[1:]):
        m.rod(a, b, 0.05, 59, 0, 6)
        m.ball(b, 0.05, 59, n=6, m=5)
    d = aim - hand
    m.rod(hand, hand + d / np.linalg.norm(d) * 0.4, 0.07, 48, 0, 8)
    if on <= 0:
        return
    u = (np.arange(34) / 34 + t * 1.9) % 1
    p = hand + u[:, None] * d + up * (u * (1 - u))[:, None] * 2.6
    jitter = 0.07 * np.stack((np.sin(u * 40 + t * 9), np.cos(u * 33), np.sin(u * 27 + 1)), 1) * u[:, None]
    for q, v in zip(p + jitter, u):
        m.ball(q, 0.04 + 0.07 * v, 60, 1, n=6, m=4)
    m.air.emit(aim, 0.9, 0.22 * on, 2, 0.3)
    m.air.emit(p[::3], 0.16, 0.14 * on, 2, u[::3])


def fire(m, s, t, level=1.0, wind=0.0):
    f = 0.46 + 0.09 * sin(t * 11 + s[0])
    if level > 0.05:
        m.ball(s + up * 1.34 + V(0.35 * wind, -0.1 * wind, 0), (0.4 + 0.25 * wind, f * level * (1 - 0.45 * wind), 0.4), 52, 1, n=10, m=7)
        m.ball(s + up * 1.26, (0.5, 0.2, 0.5), 72, 0, n=10, m=7)
    a = np.arange(22) / 22
    u = (a + t * 0.45) % 1
    drift = wind * (2.5 + 11 * u) * u
    p = s + V(0.3, 2.5, 0) + np.stack((0.3 * u + 0.08 * np.cos(9 * u + t * 3) + drift, u * 3.4 * (1 - 0.8 * wind), 0.12 * np.sin(8 * u)), 1)
    m.air.emit(p, 0.2 + 0.7 * u, 0.36 * (1 - u), 3, a)


def sparks(m, p, t, n=10, r=0.5):
    a = np.arange(n) / n
    u = (a + t * 0.8) % 1
    q = p + np.stack((r * np.cos(a * 40 + t), u * 1.6, r * np.sin(a * 31)), 1) * u[:, None]
    for x, v in zip(q, u):
        m.ball(x, 0.04 * (1 - v), 52, 1, n=5, m=4)


def embers(m, t, wind):
    """The stoves' heat leaving the orchard: glowing bits streaming downwind."""
    if wind <= 0.02:
        return
    rng = np.random.default_rng(5)
    for st in STOVES[:3]:
        a = rng.random(14)
        u = (a + (t - T_RUZGAR) * 0.9) % 1
        for v, k in zip(u, a):
            p = st + V(0.2 + wind * 13 * v, 1.5 + 1.3 * v + 0.5 * sin(v * 9 + k * 6), 0.7 * sin(k * 20) * v)
            m.ball(p, 0.07 * (1 - v) + 0.02, 52, 1, n=5, m=4)
        m.air.emit(st + V(1.2 * wind, 1.6, 0), 0.9, 0.25 * wind, 2, 0.4)


def face(p, q):
    d = np.asarray(q) - p
    return atan2(d[0], d[2])


def animate(m, t):
    s = m.shot
    ice = ease(T_KAPAT, T_CAM + 1.2, t)  # hero trees ice up
    melt = ease(T_ERIDI, T_ERIDI + 2.0, t)
    ice = ice * (1 - melt)
    dead = ease(T_UCUP + 0.6, T_KARARDI + 0.5, t)
    wind = ease(T_RUZGAR, T_RUZGAR + 0.9, t) * (1 - ease(T_SABAH - 0.5, T_SABAH, t))
    spraying = 1.0 if t < T_SABAH else 0.0

    near_left = s in ("acilis", "buz", "damla", "sabah", "soru", "gece", "tepki", "gulus")
    near_right = s in ("soba", "ruzgar", "vadi")
    for i, o in enumerate(LEFT):
        if s in ("ruzgar",) and i > 3:
            continue
        tree(m, o, i + 1, ice, 0.0, near=near_left and i < 4)
    for i, o in enumerate(RIGHT):
        tree(m, o, i + 21, 0.0, dead, near=near_right and i < 5)

    # the man with the hose ------------------------------------------------
    sway = 0.35 * sin(t * 1.3)
    aim = HTREE + V(0.5 + 1.0 * sin(t * 1.3), 4.0 + 0.6 * sin(t * 0.9), 0.5 * cos(t * 1.1))
    hy = face(HERO, HTREE)
    grip = gesture(t, T_KAPAT - 0.15, T_KAPAT + 0.75)
    hand = HERO + rot(hy) @ V(0.3, 2.05 + 0.06 * sin(t * 3) + 0.14 * grip, 0.7 + 0.1 * grip)
    other = HERO + rot(hy) @ V(-0.22, 1.85, 0.5 + 0.1 * grip)
    morning = t >= T_SABAH
    if not morning:
        expr = "blink" if (t % 3.7) < 0.12 or T_AGAC + 0.9 < t < T_AGAC + 1.2 else "neutral" if T_AGAC < t < T_KARSI else "determined"
        h, H = pose(m, t, adam, HERO, hy, turn=0.18 * sway, nod=-0.12, lean=0.05,
                    hands=[other, hand], id="adam", expression=expr)
        hose(m, hand, t, spraying, aim)
    else:
        look = ease(T_KOMSU2, T_KOMSU2 + 0.8, t)
        h, H = pose(m, t, adam, HERO, lerp(hy, face(HERO, KOMSU), look), nod=-0.05,
                    id="adam", expression="smile")
        hose(m, HERO + rot(hy) @ V(0.7, 0.08, 0.5), t, 0, HERO + rot(hy) @ V(1.7, 0.08, 0.6))
    m.air.breath(h, H, t)

    # the neighbour on the fence ---------------------------------------------
    ky = face(KOMSU, HERO)
    shout = gesture(t, T_OGLUM - 0.2, T_KARSI - 0.3)
    ask = gesture(t, T_HORTUMUN - 0.2, LENGTH + 0.4)
    kexp = "surprised" if (shout > 0.2 or t > T_ERIDI + 0.8) else "squint"
    khand = None
    if shout > 0.05:
        khand = [None, KOMSU + rot(ky) @ V(0.6, 3.3 + 0.25 * sin(t * 14) * shout, 0.5)]
    if ask > 0.05:
        khand = [None, KOMSU + rot(ky) @ V(0.55, 2.5, 0.8 + 0.1 * sin(t * 6))]
    if t >= T_KOMSU2 and s in ("final", "final2"):
        coil = KOMSU + rot(ky) @ V(-0.75, 1.75, 0.55)
        khand = [coil + up * 0.3, khand[1] if khand else None]
        for a in range(12):
            m.ball(coil + rot(ky) @ V(0.26 * cos(a * 0.52), 0.26 * sin(a * 0.52), 0), 0.06, 59, n=6, m=5)
        m.rod(coil - up * 0.26, coil - up * 0.75, 0.05, 59, 0, 6)
    if s in ("acilis", "cit", "sabah", "final", "final2", "buz", "termo"):
        k, K = pose(m, t, komsu, KOMSU, ky, nod=0.06 * sin(t * 2) - 0.1 * shout, lean=0.1,
                    hands=khand, id="komsu", expression=kexp)
        m.air.breath(k, K, t + 0.4)

    # the rival, his stoves and the village ----------------------------------
    burning = 1 - ease(T_UCUP, T_KARARDI, t) * 0.8 if t < T_SABAH else 0.0
    if s in ("soba", "ruzgar", "vadi", "sabah", "final", "final2", "cit"):
        for i, st in enumerate(STOVES):
            fire(m, st, t + i, burning, wind)
            if burning > 0.3 and s in ("soba", "ruzgar"):
                sparks(m, st + up * 1.5, t + i * 0.37, 6)
    if s in ("soba", "ruzgar"):
        ry = 0.55
        proud = gesture(t, T_SOBA, T_KOY + 1)
        rexp = "sad" if dead > 0.4 else "surprised" if wind > 0.3 else "smile"
        r, R = pose(m, t, sobaci, RIVAL, ry - 0.5 * ease(T_UCUP, T_KARARDI, t), nod=-0.08 * proud,
                    hands=[None, RIVAL + rot(ry) @ V(0.55, 2.3 + 0.9 * proud, 0.5)] if proud > 0.05 else None,
                    id="sobaci", expression=rexp)
        m.air.breath(r, R, t + 1.1)
        arrive = ease(T_KOY - 0.9, T_KOY + 0.7, t)
        for j, (who, dx, dz) in enumerate(CROWD):
            spot = FIRE + V(dx, 0, dz)
            start = spot + V(10 + 2 * j, 0, 1.5 + j)
            o = lerp(start, spot, ease(0, 1, arrive))
            y = face(o, FIRE)
            warm = [o + rot(y) @ V(d * 0.32, 2.0 + 0.05 * sin(t * 5 + j + d), 0.7) for d in (-1, 1)]
            c, C = pose(m, t, who, o, y, nod=-0.12 + 0.45 * wind, turn=0.5 * wind, bob=0.05 * abs(sin(t * 6 + j)) * (arrive < 1),
                        hands=warm if arrive >= 1 else None, id=f"koylu{j}",
                        expression="surprised" if wind > 0.4 else None)
            m.air.breath(c, C, t + j)

    # thermometer on the fence post ------------------------------------------
    if s == "termo":
        base = TERMO
        m.box(base + up * 0.9, V(0.62, 2.1, 0.08), 53)
        level = lerp(1.35, 0.42, ease(T_GECE + 0.2, T_EKSI + 0.45, t))
        m.rod(base + V(0, 0.1, 0.07), base + V(0, 1.8, 0.07), 0.06, 13, 0, 8)
        m.rod(base + V(0, 0.1, 0.09), base + V(0, 0.1 + level, 0.09), 0.05, 72, 0, 8)
        m.ball(base + V(0, 0.06, 0.09), 0.13, 72, 0, n=10, m=7)
        for j in range(11):
            m.box(base + V(0.2, 0.3 + 0.14 * j, 0.06), V(0.14 if j % 2 else 0.22, 0.02, 0.03), 35)
        m.box(base + V(0.0, 0.86, 0.06), V(0.56, 0.024, 0.03), 32)

    # the one blossom we explain, on a twig that sticks out of the hero tree -
    if s in ("damla", "sabah"):
        m.rod(HTREE + V(1.0, 4.6, 0.5), TIP + up * 0.2, 0.05, 22, 0, 6)
    if s == "damla":
        m.ball(TIP - V(0, 0, 0.3), 0.56, 73, n=16, m=11)
        m.ball(TIP, 0.3, 30, n=14, m=10)
        m.ball(TIP + V(0.05, 0.08, 0.22), 0.11, 13, n=10, m=7)
        for a in range(5):
            m.ball(TIP + rot(a * 1.257) @ V(0.26, 0.04, 0) + V(0, 0, 0.1), (0.15, 0.12, 0.09), 30, n=9, m=6)
        grow = ease(T_DONAN, T_SIFIR, t)
        for a in range(7):
            frost(m, TIP + rot(a * 0.9) @ V(0.42, -0.42, 0), 0.2 + 0.45 * grow * (0.5 + 0.5 * sin(a * 3)))
        for j in range(9):
            start = T_DONAN - 0.1 + j * (T_SIFIR - T_DONAN) / 9
            if t < start:
                continue
            fall = ease(start, start + 0.45, t)
            land = TIP + V(0.46 * cos(j * 2.4), 0.3 * sin(j * 1.7), 0.32)
            p = land + up * 1.5 * (1 - fall)
            glow = gesture(t, start + 0.4, start + 1.4)
            m.ball(p, 0.06, 73 if fall >= 1 else 60, 1, n=7, m=5)
            if glow > 0.03:
                m.ball(p, 0.05 + 0.1 * glow, 52, 1, n=8, m=6)
                m.air.emit(p, 0.22 + 0.35 * glow, 0.32 * glow, 2, 0.2 + 0.07 * j)
    if s == "ruzgar":
        m.rod(RIGHT[2] + up * 2.3, DEADTIP - up * 0.2, 0.05, 22, 0, 6)
        embers(m, t, wind)
        col = 10 if dead > 0.5 else 30
        m.ball(DEADTIP, 0.4 * (1 - 0.2 * dead), col, n=14, m=10)
        for a in range(5):
            m.ball(DEADTIP + rot(a * 1.257) @ V(0.34, 0.05 - 0.25 * dead, 0) + V(0, 0, 0.12), (0.2, 0.16, 0.12), col, n=9, m=6)
        if dead < 0.5:
            m.ball(DEADTIP + V(0.1, 0.12, 0.3), 0.15, 13, n=10, m=7)

    # morning drips ---------------------------------------------------------
    if morning and s in ("sabah", "final", "gulus"):
        u = (np.arange(14) / 14 + t * 0.9) % 1
        for j, v in enumerate(u):
            o = LEFT[j % 3] + V(1.5 * cos(j * 2.2), 4.2, 1.5 * sin(j * 2.2))
            m.ball(o - up * (4.0 * v * v), 0.05, 60, 1, n=5, m=4)

    if t < T_SABAH:
        m.air.snow(m.eye, t * (1 + 4 * wind), count=260 if wind < 0.5 else 620, span=14)


def K(t, eye, aim, fov, bank=0):
    return (t, tuple(eye), tuple(aim), fov, bank)


HEAD = up * 2.85
HY = rot(face(HERO, HTREE))
HAND = HERO + HY @ V(0.3, 2.1, 0.75)
TIP = HTREE + V(2.9, 3.3, 1.6)
DEADTIP = V(10.2, 3.5, 3.0)
shots = [
    Shot("acilis", 0, [
        K(-0.5, HERO + HY @ V(5.6, 2.6, 2.6), lerp(HERO, HTREE, 0.5) + up * 3.1, 54),
        K(1.4, HERO + HY @ V(4.6, 2.8, 2.2), lerp(HERO, HTREE, 0.4) + up * 3.1, 48),
        K(T_BAKIN, HERO + HY @ V(3.2, 2.9, 1.5), HERO + HEAD * 0.95 + HY @ V(0, 0, 0.4), 38),
        K(T_BAKIN + 1, HERO + HY @ V(3.0, 2.9, 1.5), HERO + HEAD * 0.95 + HY @ V(0, 0, 0.4), 38),
    ], light="dusk", shadow=((-5, 0, 7), 14), sd=0.3),
    Shot("vadi", T_BAKIN, [
        K(T_BAKIN - 0.5, V(1.5, 17, 34), V(0, 2, -4), 50),
        K(T_CICEK1 - 0.6, V(4.6, 9, 15), V(5.6, 3.6, 2), 46),
        K(T_CICEK1 + 0.6, RIGHT[0] + V(3.4, 5.0, 5.6), RIGHT[0] + V(0.3, 3.9, 0.2), 38),
        K(T_DON2 + 0.6, RIGHT[0] + V(1.2, 4.7, 4.6), RIGHT[0] + V(0.3, 4.1, 0.2), 34),
    ], light="dusk", shadow=((0, 0, 2), 24), sd=0.4),
    Shot("gece", T_DON2, [
        K(T_DON2 - 0.4, V(-7.9, 1.3, -8.5), V(-7.6, 3.4, -2.0), 58),
        K(T_DON2 + 1.6, V(-7.6, 1.5, -2.4), V(-6.6, 3.2, 3.0), 56, 3),
        K(T_KOMSU - 1.0, V(-6.9, 1.9, 2.0), V(-4.4, 2.9, 6.2), 50, -2),
        K(T_KOMSU + 0.5, V(-6.3, 2.5, 4.2), HERO + HEAD, 42),
    ], light="dusk", shadow=((-8, 0, 2), 16), sd=0.35, fast=((T_DON2, T_KOMSU),)),
    Shot("cit", T_KOMSU, [
        K(T_KOMSU - 0.4, KOMSU + V(-3.4, 2.9, 5.6), KOMSU + V(0.2, 2.9, 0), 40),
        K(T_OGLUM, KOMSU + V(-1.9, 3.0, 4.2), KOMSU + HEAD, 34),
        K(T_AGAC + 0.5, KOMSU + V(-1.6, 3.0, 3.8), KOMSU + HEAD, 32),
    ], light="dusk", shadow=((-2, 0, 5), 14), sd=0.3),
    Shot("tepki", T_AGAC, [
        K(T_AGAC - 0.4, HERO + HY @ V(3.6, 2.9, 3.4), HERO + HEAD + HY @ V(0, -0.2, 0.3), 42),
        K(T_KARSI + 0.5, HERO + HY @ V(3.0, 2.95, 3.0), HERO + HEAD + HY @ V(0, -0.2, 0.3), 36),
    ], light="dusk", shadow=((-5, 0, 7), 14), sd=0.3),
    Shot("soba", T_KARSI, [
        K(T_KARSI - 0.4, RIVAL + V(-0.8, 3.0, 4.6), RIVAL + HEAD, 36),
        K(T_SOBA - 0.5, RIVAL + V(0.4, 3.0, 3.8), RIVAL + HEAD, 34),
        K(T_SOBA + 0.9, V(11.6, 2.1, 6.4), STOVES[2] + V(-1.0, 1.7, 0), 48, 4),
        K(T_SOBA + 1.5, V(8.9, 2.6, 8.6), FIRE + V(0.2, 2.1, 0), 46),
        K(T_GECE - 0.6, V(6.6, 3.0, 9.6), FIRE + V(0, 2.4, 0), 40),
        K(T_GECE + 0.5, V(6.5, 3.0, 9.4), FIRE + V(0, 2.4, 0), 40),
    ], light="dusk", shadow=((6, 0, 3), 16), sd=0.35),
    Shot("termo", T_GECE, [
        K(T_GECE - 0.4, TERMO + V(-2.2, 1.5, 6.6), TERMO + V(0, 1.0, 0), 30),
        K(T_EKSI + 0.5, TERMO + V(-1.6, 1.1, 5.4), TERMO + V(0, 0.8, 0), 26),
        K(T_ADAM2 + 0.5, TERMO + V(-1.5, 1.1, 5.2), TERMO + V(0, 0.75, 0), 25),
    ], light="night", shadow=((-2, 0, 6), 10), sd=0.3),
    Shot("buz", T_ADAM2, [
        K(T_ADAM2 - 0.4, HERO + HY @ V(3.4, 2.8, 3.2), HERO + HEAD * 0.9, 42),
        K(T_KAPAT + 0.3, HAND + HY @ V(2.2, 0.5, 1.6), HAND + up * 0.25, 30),
        K(T_BUZ - 0.5, HAND + HY @ V(2.0, 0.5, 1.8), HAND + up * 0.3, 30),
        K(T_BUZ + 0.5, HTREE + V(5.0, 4.0, 6.4), HTREE + V(0.3, 3.7, 0.2), 40),
        K(T_CAM + 1.0, HTREE + V(3.2, 4.6, 4.2), HTREE + V(0.8, 4.0, 0.5), 30),
        K(T_SONRA + 0.5, HTREE + V(2.9, 4.6, 3.9), HTREE + V(0.8, 4.0, 0.5), 29),
    ], light="night", shadow=((-5, 0, 7), 14), sd=0.22),
    Shot("ruzgar", T_SONRA, [
        K(T_SONRA - 0.4, FIRE + V(0.5, 2.7, 4.6), FIRE + V(0.3, 2.6, 0), 40),
        K(T_RUZGAR, FIRE + V(0.4, 2.8, 4.6), FIRE + V(0.3, 2.7, 0), 41),
        K(T_RUZGAR + 0.9, FIRE + V(-1.2, 4.9, 4.4), STOVES[2] + V(0, 2.3, 0), 50, -6),
        K(T_UCUP, FIRE + V(0.4, 5.0, 3.6), STOVES[2] + V(1.5, 2.6, 0), 54, -9),
        K(T_UCUP + 1.2, DEADTIP + V(-3.4, 1.6, 3.4), DEADTIP + V(0, 0.1, 0), 42, -3),
        K(T_KARARDI - 0.2, DEADTIP + V(-1.6, 0.6, 3.2), DEADTIP + V(0, 0.1, 0), 33),
        K(T_BIRDK + 0.5, DEADTIP + V(-1.4, 0.6, 3.0), DEADTIP + V(0, 0.1, 0), 31),
    ], light="night", shadow=((8, 0, 2), 18), sd=0.2, fast=((T_RUZGAR, T_UCUP + 1.2),)),
    Shot("soru", T_BIRDK, [
        K(T_BIRDK - 0.4, HERO + HY @ V(6.5, 3.6, 8.5), lerp(HERO, HTREE, 0.55) + up * 3.2, 46),
        K(T_SU, HERO + HY @ V(5.0, 3.5, 7.0), lerp(HERO, HTREE, 0.6) + up * 3.3, 40),
        K(T_DONAN + 0.5, TIP + V(2.8, 0.5, 6.2), TIP + V(0, 0.25, 0), 34),
    ], light="night", shadow=((-5, 0, 7), 14), sd=0.3),
    Shot("damla", T_DONAN, [
        K(T_DONAN - 0.4, TIP + V(3.0, 0.5, 4.8), TIP + V(0, 0.25, 0), 33),
        K(T_SOBA2 + 0.3, TIP + V(1.5, 0.35, 5.0), TIP + V(0, 0.25, 0), 30),
        K(T_HORTUM2, TIP + V(-0.4, 0.3, 5.0), TIP + V(0, 0.25, 0), 30),
        K(T_SABAH + 0.5, TIP + V(-3.0, 0.5, 4.6), TIP + V(0, 0.25, 0), 32),
    ], light="night", shadow=((-5, 0, 7), 10), sd=0.3),
    Shot("sabah", T_SABAH, [
        K(T_SABAH - 0.4, V(-11, 8, 22), V(-7, 3, 5), 46),
        K(T_ERIDI + 0.3, HTREE + V(3.6, 4.6, 4.6), HTREE + V(0.4, 3.9, 0.3), 36),
        K(T_KOMSU2 - 0.2, HTREE + V(3.2, 4.5, 4.0), HTREE + V(0.5, 3.9, 0.3), 32),
        K(T_KOMSU2 + 0.6, HTREE + V(3.2, 4.5, 4.0), HTREE + V(0.5, 3.9, 0.3), 32),
    ], light="dawn", shadow=((-5, 0, 7), 18), sd=0.3),
    Shot("final", T_KOMSU2, [
        K(T_KOMSU2 - 0.4, KOMSU + V(-3.4, 2.9, 5.6), KOMSU + V(0.2, 2.9, 0), 40),
        K(T_SEFER + 0.5, KOMSU + V(-2.2, 3.0, 4.4), KOMSU + HEAD, 34),
    ], light="dawn", shadow=((-2, 0, 5), 14), sd=0.3),
    Shot("gulus", T_SEFER, [
        K(T_SEFER - 0.4, HERO + V(2.2, 2.9, -2.6), HERO + HEAD, 38),
        K(T_HORTUMUN + 0.5, HERO + V(1.6, 2.95, -2.2), HERO + HEAD, 32),
    ], light="dawn", shadow=((-5, 0, 7), 14), sd=0.3),
    Shot("final2", T_HORTUMUN - 0.15, [
        K(T_HORTUMUN - 0.5, KOMSU + V(-1.9, 3.0, 4.2), KOMSU + HEAD, 34),
        K(LENGTH, KOMSU + V(-1.4, 3.0, 3.4), KOMSU + HEAD, 28),
        K(LENGTH + 1, KOMSU + V(-1.4, 3.0, 3.4), KOMSU + HEAD, 28),
    ], light="dawn", shadow=((-2, 0, 5), 14), sd=0.3),
]

cues = (
    [(0.2, "wind"), (T_OGLUM, "thump"), (T_SOBA, "click"), (T_KOY + 0.6, "step"), (T_KOY + 1.0, "step"),
     (T_EKSI, "click"), (T_KAPAT, "click"), (T_BUZ, "crack"), (T_CAM, "chime"),
     (T_RUZGAR, "wind"), (T_RUZGAR + 0.2, "pass"), (T_KARARDI, "thump"),
     (T_SU, "chime"), (T_SOBA2, "chime"), (T_SABAH, "chime"), (T_ERIDI, "crack"), (T_HORTUMUN, "click")]
)

scene = Scene(length=LENGTH, shots=shots, world=world, animate=animate, cast=CAST, cues=cues,
              signs=("KAYISI", "0°C", "-4°C"))
