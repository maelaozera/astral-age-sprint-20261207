#!/usr/bin/env python3
"""make_video.py — pembuat video pilot "Astral Age: One Minute of Star Magic".

Membuat video vertikal 720x1280, 24 fps, 40 detik, 100% prosedural
(PIL + numpy + ffmpeg): langit nebula, geometri chrome, sigil bercahaya,
dan siluet hooded traveller orisinal. Audio synth pad orisinal (numpy).

Jalankan:  python3 make_video.py
Hasil:     video.mp4  (H.264 + AAC) di direktori yang sama.
"""
import math
import os
import random
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 720, 1280
FPS = 24
DUR = 40
NFRAMES = FPS * DUR
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "video.mp4")
AUDIO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio.wav")

# ---------------------------------------------------------------- helpers
def lerp(a, b, t):
    return a + (b - a) * t


def vgrad(w, h, stops):
    """Gradien vertikal dari daftar (posisi 0..1, (r,g,b))."""
    ys = np.linspace(0, 1, h)
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        m = (ys >= p0) & (ys <= p1)
        t = np.clip((ys[m] - p0) / max(p1 - p0, 1e-6), 0, 1)[:, None]
        c0a = np.array(c0, dtype=np.float32)
        c1a = np.array(c1, dtype=np.float32)
        arr[m] = (c0a[None, :] * (1 - t) + c1a[None, :] * t)[:, None, :]
    arr[ys < stops[0][0]] = stops[0][1]
    arr[ys > stops[-1][0]] = stops[-1][1]
    return np.clip(arr, 0, 255).astype(np.uint8)


def nebula_base(seed, stops, n_blobs=46):
    """Langit nebula: gradien + gumpalan warna lembut + bintang."""
    rng = np.random.default_rng(seed)
    base = Image.fromarray(vgrad(W, H, stops), "RGB")
    # gumpalan nebula di resolusi rendah lalu diperbesar (lembut, airbrush)
    lw, lh = 90, 160
    yy, xx = np.mgrid[0:lh, 0:lw]
    acc = np.zeros((lh, lw, 3), dtype=np.float32)
    palette = [(255, 79, 216), (55, 230, 255), (255, 196, 107),
               (138, 92, 255), (255, 120, 160), (90, 255, 200)]
    for _ in range(n_blobs):
        cx, cy = rng.uniform(0, lw), rng.uniform(0, lh)
        r = rng.uniform(8, 30)
        c = palette[int(rng.integers(len(palette)))]
        amp = rng.uniform(0.25, 0.8)
        g = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)) * amp
        for ch in range(3):
            acc[:, :, ch] += g * c[ch]
    neb = Image.fromarray(np.clip(acc * 0.5, 0, 200).astype(np.uint8), "RGB")
    neb = neb.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(8))
    img = Image.blend(base, ImageChops.screen(base, neb), 0.6)
    # bintang
    d = ImageDraw.Draw(img)
    r2 = random.Random(seed + 7)
    for _ in range(420):
        x, y = r2.uniform(0, W), r2.uniform(0, H)
        b = r2.uniform(120, 255)
        s = r2.choice([1, 1, 1, 2])
        d.ellipse([x - s, y - s, x + s, y + s], fill=(int(b), int(b), 255))
    for _ in range(26):  # bintang terang dengan flare silang
        x, y = r2.uniform(40, W - 40), r2.uniform(40, H - 40)
        L = r2.uniform(5, 11)
        d.line([x - L, y, x + L, y], fill=(255, 255, 255), width=1)
        d.line([x, y - L, x, y + L], fill=(255, 255, 255), width=1)
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 255, 255))
    return img


def glow_sprite(size, color, power=2.2):
    """Sprite cahaya radial (RGBA) untuk orb / halo."""
    y, x = np.mgrid[0:size, 0:size]
    dist = np.sqrt((x - size / 2) ** 2 + (y - size / 2) ** 2) / (size / 2)
    a = np.clip(1 - dist, 0, 1) ** power
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = color
    arr[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def sphere_sprite(size):
    """Bola chrome: highlight putih kecil, badan cyan, tepi biru gelap."""
    y, x = np.mgrid[0:size, 0:size]
    dc = np.sqrt((x - size / 2) ** 2 + (y - size / 2) ** 2) / (size / 2)
    v = np.clip(1 - dc, 0, 1)
    v = v * v * (3 - 2 * v)
    dark = np.array([16, 28, 70], dtype=np.float32)
    mid = np.array([110, 200, 255], dtype=np.float32)
    col = dark[None, None, :] * (1 - v[..., None]) + mid[None, None, :] * v[..., None]
    # highlight gaussian kecil di kiri atas
    hx, hy = size * 0.35, size * 0.32
    hi = np.exp(-((x - hx) ** 2 + (y - hy) ** 2) / (2 * (size * 0.16) ** 2))
    col = col * (1 - hi[..., None]) + 255 * hi[..., None]
    alpha = np.clip(1 - dc, 0, 1)
    alpha = np.clip(alpha * 8, 0, 1)
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    arr[..., :3] = np.clip(col, 0, 255).astype(np.uint8)
    arr[..., 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def planet_sprite(size=340):
    """Planet bercincin ungu-teal (sprite RGBA)."""
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = s * 0.36
    cx, cy = s * 0.5, s * 0.46
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(96, 70, 190, 255))
    # pita-pita horizontal
    cols = [(150, 90, 220, 255), (60, 200, 220, 255), (255, 150, 220, 255),
            (40, 60, 140, 255)]
    for i, c in enumerate(cols):
        y0 = cy - r + i * (2 * r / len(cols)) + 6
        d.rectangle([cx - r, y0, cx + r, y0 + 2 * r / len(cols) * 0.45],
                    fill=c)
    # bayangan sabit (digambar sebagai elips gelap, lalu dipotong lingkaran)
    d.ellipse([cx - r * 0.4, cy - r, cx + r * 1.1, cy + r * 1.1],
              fill=(8, 6, 30, 160))
    # potong semua ke dalam lingkaran via mask alpha
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    img.putalpha(mask)
    # cincin
    ring = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ring)
    dr.ellipse([cx - r * 1.7, cy - r * 0.42, cx + r * 1.7, cy + r * 0.42],
               outline=(220, 200, 255, 230), width=7)
    dr.ellipse([cx - r * 1.55, cy - r * 0.33, cx + r * 1.55, cy + r * 0.33],
               outline=(140, 220, 255, 160), width=3)
    ring = ring.rotate(-18, resample=Image.BICUBIC, center=(cx, cy))
    img = Image.alpha_composite(img, ring)
    return img


def mist_sprite(w=720, h=300):
    """Kabut bawah: gradien putih-ungu yang memudar ke atas."""
    y = np.linspace(0, 1, h)[:, None]
    a = (y) ** 1.6  # padat di bawah, memudar ke atas
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = (190, 160, 255)
    arr[..., 3] = (a * 130).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def vignette_overlay():
    y, x = np.mgrid[0:H, 0:W]
    dx = (x - W / 2) / (W / 2)
    dy = (y - H / 2) / (H / 2)
    dist = np.sqrt(dx * dx + dy * dy)
    a = np.clip((dist - 0.75) * 220, 0, 110)
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def zoom_crop(base, t, t0, dur, z0, z1, cx=0.5, cy=0.55):
    """Crop perlahan (zoom-in) dari base lalu resize ke ukuran penuh."""
    k = (t - t0) / max(dur, 1e-6)
    z = lerp(z0, z1, min(max(k, 0), 1))
    cw, ch = int(W / z), int(H / z)
    x0 = int(cx * W - cw / 2)
    y0 = int(cy * H - ch / 2)
    x0 = min(max(x0, 0), W - cw)
    y0 = min(max(y0, 0), H - ch)
    return base.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BILINEAR)

# ---------------------------------------------------------------- traveller
def draw_traveller(ov, cx, feet_y, height, t, sway=1.0, staff=True,
                   rim=(150, 120, 255), eyes=True):
    """Siluet hooded traveller berjubah + tongkat berorb. ov = layer RGBA."""
    d = ImageDraw.Draw(ov)
    bob = abs(math.sin(t * 2.2)) * height * 0.012
    fy = feet_y - bob
    h = height
    sw = math.sin(t * 1.7) * 0.02 * h * sway
    # titik-titik jubah (x relatif cx, y relatif fy, ke atas negatif)
    def pts(scale=1.0, dx=0.0, dy=0.0):
        raw = [(0.00, -1.00), (0.07, -0.93), (0.17, -0.78), (0.20, -0.55),
               (0.24, -0.22), (0.26, 0.00), (-0.26, 0.00), (-0.23, -0.25),
               (-0.19, -0.55), (-0.17, -0.78), (-0.07, -0.93)]
        ccx = cx + dx
        ccy = fy - 0.5 * h + dy
        return [(ccx + (px * h + (sw if py > -0.3 else 0)) * scale,
                 ccy + (py + 0.5) * h * scale) for px, py in raw]
    # rim light: poligon sedikit lebih besar di belakang
    d.polygon(pts(1.045, dx=2, dy=1), fill=rim + (255,))
    d.polygon(pts(1.0), fill=(10, 7, 22, 255))
    # bayangan wajah di dalam tudung + mata bercahaya
    hx, hy = cx, fy - 0.88 * h
    d.ellipse([hx - 0.045 * h, hy - 0.05 * h, hx + 0.045 * h, hy + 0.05 * h],
              fill=(4, 3, 10, 255))
    if eyes:
        for ex in (-0.018, 0.018):
            d.ellipse([hx + ex * h - 2.5, hy - 2.5, hx + ex * h + 2.5,
                       hy + 2.5], fill=(140, 240, 255, 255))
    if staff:
        sx0, sy0 = cx + 0.20 * h, fy - 0.52 * h
        sx1, sy1 = cx + 0.30 * h, fy - 1.08 * h
        d.line([sx0, sy0, sx1, sy1], fill=(30, 22, 55, 255), width=7)
        d.line([sx0, sy0, sx1, sy1], fill=(150, 120, 255, 255), width=2)
        for rr, al in ((26, 60), (16, 120), (9, 255)):
            d.ellipse([sx1 - rr, sy1 - rr, sx1 + rr, sy1 + rr],
                      fill=(120, 220, 255, al))
        d.ellipse([sx1 - 5, sy1 - 5, sx1 + 5, sy1 + 5],
                  fill=(255, 255, 255, 255))


def draw_sigil(ov, cx, cy, r, angle, pulse, col=(255, 205, 110)):
    """Lingkaran sihir: cincin ganda + bintang 8 + rune berputar."""
    d = ImageDraw.Draw(ov)
    a = int(150 + 105 * pulse)
    c = col + (a,)
    w1 = max(3, int(r * 0.02))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=w1)
    d.ellipse([cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78],
              outline=col + (int(a * 0.8),), width=max(2, w1 // 2))
    # bintang 8 titik
    star = []
    for k in range(16):
        rr = r * 0.72 if k % 2 == 0 else r * 0.30
        ang = angle + k * math.pi / 8
        star.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(star, outline=col + (int(a * 0.9),), width=3)
    d.ellipse([cx - r * 0.16, cy - r * 0.16, cx + r * 0.16, cy + r * 0.16],
              outline=col + (int(a * 0.9),), width=3)
    # rune: 24 garis pendek di cincin luar, berputar pelan
    for k in range(24):
        ang = -angle * 1.6 + k * math.pi / 12
        x0 = cx + r * 0.86 * math.cos(ang)
        y0 = cy + r * 0.86 * math.sin(ang)
        x1 = cx + r * 0.97 * math.cos(ang)
        y1 = cy + r * 0.97 * math.sin(ang)
        d.line([x0, y0, x1, y1], fill=col + (int(a * 0.85),), width=4)
        if k % 6 == 0:
            d.ellipse([x1 - 6, y1 - 6, x1 + 6, y1 + 6],
                      outline=col + (int(a * 0.9),), width=3)


def draw_chrome_scene(img, ov, t, local):
    """Geometri chrome: bola chrome besar + cincin miring + piramida."""
    d = ImageDraw.Draw(ov)
    cx, cy = W / 2, H * 0.46
    # bola chrome pusat (berdenyut halus)
    s = int(300 + 26 * math.sin(local * 1.4))
    img.paste(SPHERE, (int(cx - s / 2), int(cy - s / 2)), SPHERE)
    # cincin miring berputar (elips berubah tinggi)
    tilt = 0.32 + 0.18 * math.sin(local * 0.9)
    for k, (rw, col, wd) in enumerate(((360, (190, 240, 255, 235), 7),
                                       (300, (255, 120, 220, 200), 5))):
        rh = rw * tilt * (1 if k == 0 else -1)
        d.ellipse([cx - rw, cy - abs(rh), cx + rw, cy + abs(rh)],
                  outline=col, width=wd)
    # bola-bola kecil mengorbit
    for k in range(3):
        ang = local * 0.7 + k * 2.094
        ox = cx + 260 * math.cos(ang)
        oy = cy + 120 * math.sin(ang)
        ss = 74 - k * 12
        img.paste(SPHERE, (int(ox - ss / 2), int(oy - ss / 2)), SPHERE)
    # piramida chrome di bawah
    px, py = W / 2, H * 0.82
    apex = (px + 40 * math.sin(local * 0.5), py - 190)
    d.polygon([(px - 170, py), apex, (px, py)], fill=(60, 40, 130, 255))
    d.polygon([apex, (px + 170, py), (px, py)], fill=(150, 220, 255, 255))
    d.line([apex, (px, py)], fill=(255, 255, 255, 220), width=3)


def draw_ridge(ov, y_base, amp=26, col=(12, 8, 30, 255)):
    """Bukit siluet di bawah frame."""
    d = ImageDraw.Draw(ov)
    pts = [(0, H), (0, y_base)]
    for x in range(0, W + 1, 40):
        pts.append((x, y_base - amp * math.sin(x / 170.0 + 1.2)
                    - amp * 0.4 * math.sin(x / 61.0)))
    pts += [(W, y_base), (W, H)]
    d.polygon(pts, fill=col)


# ---------------------------------------------------------------- aset statis
STOPS_A = [(0.0, (8, 5, 28)), (0.35, (52, 14, 88)), (0.62, (122, 30, 110)),
           (0.85, (40, 30, 90)), (1.0, (10, 38, 58))]
STOPS_B = [(0.0, (6, 8, 34)), (0.4, (30, 20, 96)), (0.65, (140, 40, 130)),
           (0.85, (24, 60, 90)), (1.0, (8, 30, 50))]
BASE_A = nebula_base(11, STOPS_A)
BASE_B = nebula_base(47, STOPS_B)
PLANET = planet_sprite()
SPHERE = sphere_sprite(320)
GLOW_MAG = glow_sprite(420, (255, 90, 220))
GLOW_CYAN = glow_sprite(420, (80, 220, 255))
GLOW_GOLD = glow_sprite(460, (255, 200, 110))
MIST = mist_sprite()
VIGNETTE = vignette_overlay()

SHOTS = [(0, 10), (10, 18), (18, 26), (26, 34), (34, 40)]


def render_frame(t):
    """Satu frame RGB (PIL Image) pada detik t."""
    if t < 10:  # Shot 1: traveller di bawah langit nebula + planet
        img = zoom_crop(BASE_A, t, 0, 10, 1.0, 1.09, cx=0.5, cy=0.52)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        img.paste(PLANET, (430, 90), PLANET)
        # bintang jatuh sesekali
        if 2.0 < t < 3.4:
            k = (t - 2.0) / 1.4
            x0 = int(lerp(120, 480, k))
            y0 = int(lerp(180, 420, k))
            d = ImageDraw.Draw(ov)
            d.line([x0, y0, x0 - 70, y0 - 40], fill=(255, 255, 255, 220),
                   width=3)
            d.ellipse([x0 - 4, y0 - 4, x0 + 4, y0 + 4],
                      fill=(255, 255, 255, 255))
        img.paste(MIST, (0, H - 300), MIST)
        draw_ridge(ov, H * 0.86)
        draw_traveller(ov, W / 2, H * 0.88, 430, t)
        img = Image.alpha_composite(img.convert("RGBA"), ov)
    elif t < 18:  # Shot 2: geometri chrome
        lt = t - 10
        img = zoom_crop(BASE_B, t, 10, 8, 1.06, 1.0, cx=0.5, cy=0.45)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g = GLOW_CYAN.resize((560, 560))
        img.paste(g, (W // 2 - 280, int(H * 0.46) - 280), g)
        draw_chrome_scene(img, ov, t, lt)
        img.paste(MIST, (0, H - 260), MIST)
        img = Image.alpha_composite(img.convert("RGBA"), ov)
    elif t < 26:  # Shot 3: sigil bercahaya, traveller menatap dari bawah
        lt = t - 18
        img = zoom_crop(BASE_A, t, 18, 8, 1.0, 1.07, cx=0.5, cy=0.42)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        pulse = 0.5 + 0.5 * math.sin(lt * 2.4)
        gs = int(620 + 90 * pulse)
        g = GLOW_GOLD.resize((gs, gs))
        img.paste(g, (W // 2 - gs // 2, int(H * 0.40) - gs // 2), g)
        draw_sigil(ov, W / 2, H * 0.40, 250, lt * 0.25, pulse)
        draw_sigil(ov, W / 2, H * 0.40, 175, -lt * 0.4, pulse,
                   col=(90, 230, 255))
        img.paste(MIST, (0, H - 300), MIST)
        draw_ridge(ov, H * 0.88)
        draw_traveller(ov, W / 2, H * 0.90, 300, t, staff=False,
                       rim=(255, 200, 110))
        img = Image.alpha_composite(img.convert("RGBA"), ov)
    elif t < 34:  # Shot 4: traveller berjalan mendekat
        lt = t - 26
        img = zoom_crop(BASE_B, t, 26, 8, 1.12, 1.02, cx=0.5, cy=0.5)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        tx = lerp(W * 0.32, W * 0.62, lt / 8)
        g = GLOW_MAG.resize((500, 500))
        img.paste(g, (int(tx) - 250, int(H * 0.55) - 250), g)
        img.paste(MIST, (0, H - 320), MIST)
        draw_ridge(ov, H * 0.87)
        # traveller berjalan dari kiri ke kanan + jejak cahaya
        dd = ImageDraw.Draw(ov)
        for k in range(1, 6):
            px = tx - k * 46
            py = H * 0.86 - k * 8
            rr = 16 - k * 2
            dd.ellipse([px - rr, py - rr, px + rr, py + rr],
                       fill=(150, 220, 255, int(150 - k * 24)))
        hgt = lerp(330, 470, lt / 8)
        draw_traveller(ov, tx, H * 0.89, hgt, t, sway=1.6)
        img = Image.alpha_composite(img.convert("RGBA"), ov)
    else:  # Shot 5: penutup — traveller kembali, gerhana + bintang
        lt = t - 34
        img = zoom_crop(BASE_A, t, 34, 6, 1.0, 1.12, cx=0.5, cy=0.5)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        # gerhana: cakram gelap + korona bercahaya
        ecx, ecy, er = W // 2, int(H * 0.34), 150
        gs = 560
        g = GLOW_CYAN.resize((gs, gs))
        img.paste(g, (ecx - gs // 2, ecy - gs // 2), g)
        d = ImageDraw.Draw(ov)
        d.ellipse([ecx - er, ecy - er, ecx + er, ecy + er],
                  fill=(6, 5, 16, 255))
        d.ellipse([ecx - er, ecy - er, ecx + er, ecy + er],
                  outline=(170, 230, 255, 255), width=5)
        # sigil samar di belakang traveller
        draw_sigil(ov, W / 2, H * 0.62, 210, lt * 0.2, 0.25,
                   col=(150, 120, 255))
        img.paste(MIST, (0, H - 300), MIST)
        draw_ridge(ov, H * 0.87)
        draw_traveller(ov, W / 2, H * 0.89, 440, t, rim=(140, 230, 255))
        img = Image.alpha_composite(img.convert("RGBA"), ov)
    img = Image.alpha_composite(img, VIGNETTE)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def synth_audio():
    """Pad synth orisinal: 4 chord lambat + shimmer + sparkle (stereo WAV)."""
    sr = 44100
    n = int(sr * DUR)
    t = np.arange(n) / sr
    chords = [  # (mulai detik, [frekuensi Hz])
        (0, [110.00, 130.81, 164.81, 196.00, 246.94]),   # Am9
        (10, [87.31, 174.61, 220.00, 261.63, 329.63]),   # Fmaj7
        (20, [130.81, 164.81, 196.00, 246.94, 329.63]),  # Cmaj7
        (30, [98.00, 123.47, 146.83, 164.81, 246.94]),   # G6
    ]
    mix_l = np.zeros(n)
    mix_r = np.zeros(n)
    for start, freqs in chords:
        seg = int(sr * 12)  # 10 dtk + 2 dtk overlap release
        tt = np.arange(seg) / sr
        env = np.ones(seg)
        a = int(sr * 2.0)
        env[:a] = 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
        env[-int(sr * 3.0):] *= np.linspace(1, 0, int(sr * 3.0)) ** 1.5
        s0 = int(start * sr)
        e0 = min(s0 + seg, n)
        tt = tt[:e0 - s0]
        env = env[:e0 - s0]
        for f in freqs:
            for det, tgt in ((0.9988, mix_l), (1.0012, mix_r)):
                tgt[s0:e0] += (np.sin(2 * np.pi * f * det * tt)
                               * env * 0.11)
                tgt[s0:e0] += (np.sin(2 * np.pi * f * 2 * det * tt)
                               * env * 0.03)  # shimmer oktaf
        # sub bass pelan
        mix_l[s0:e0] += np.sin(2 * np.pi * freqs[0] / 2 * tt) * env * 0.10
        mix_r[s0:e0] += np.sin(2 * np.pi * freqs[0] / 2 * tt) * env * 0.10
    # sparkle: nada-nada tinggi acak (seeded) dengan decay eksponensial
    rng = np.random.default_rng(99)
    penta = [880.0, 1046.5, 1174.7, 1318.5, 1568.0, 1760.0]
    for _ in range(26):
        st = rng.uniform(1, 38)
        f = penta[int(rng.integers(len(penta)))]
        ln = int(sr * rng.uniform(0.8, 2.0))
        tt = np.arange(ln) / sr
        blip = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 2.2) * 0.10
        s0 = int(st * sr)
        e0 = min(s0 + ln, n)
        mix_l[s0:e0] += blip[:e0 - s0]
        mix_r[s0:e0] += blip[:e0 - s0] * 0.9
    # napas lambat + fade in/out keseluruhan
    breath = 0.88 + 0.12 * np.sin(2 * np.pi * t / 8.0)
    mix_l *= breath
    mix_r *= breath
    fi = np.minimum(1, t / 1.5)
    fo = np.minimum(1, (DUR - t) / 2.5)
    mix_l *= fi * fo
    mix_r *= fi * fo
    peak = max(np.max(np.abs(mix_l)), np.max(np.abs(mix_r)), 1e-6)
    mix_l = (mix_l / peak * 0.82 * 32767).astype(np.int16)
    mix_r = (mix_r / peak * 0.82 * 32767).astype(np.int16)
    stereo = np.stack([mix_l, mix_r], axis=1)
    with wave.open(AUDIO, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(stereo.tobytes())
    print("audio:", AUDIO, os.path.getsize(AUDIO), "bytes")


# ---------------------------------------------------------------- main
def main():
    print("render %d frame %dx%d @ %d fps, %d dtk" % (NFRAMES, W, H, FPS, DUR))
    synth_audio()
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
           "-r", str(FPS), "-i", "pipe:0",
           "-i", AUDIO,
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "24",
           "-preset", "medium",
           "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
           "-shortest", OUT]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(NFRAMES):
            t = i / FPS
            frame = render_frame(t)
            proc.stdin.write(frame.tobytes())
            if i % 96 == 0:
                print("frame %d/%d (%.0fs)" % (i, NFRAMES, t), flush=True)
    finally:
        proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        print("ffmpeg gagal, rc=%d" % rc, file=sys.stderr)
        sys.exit(1)
    os.remove(AUDIO)
    print("selesai:", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
