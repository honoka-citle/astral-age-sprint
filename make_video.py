#!/usr/bin/env python3
"""Generate video.mp4 for the make.fun bounty
"Astral Age Sprint: One Minute of Star Magic".

Everything is drawn from scratch with Pillow (no external assets):
a deep indigo sky, drifting nebula clouds, twinkling stars, a ringed
planet that rises over a chrome horizon with a perspective grid floor,
and an original cloaked star-mage who raises a glowing staff toward
the climax.  A synthesized New Age pad (ffmpeg sine sources) forms
the soundtrack.

Output: video.mp4, 720x1280 vertical, 12 fps, 48 seconds,
H.264 video + AAC audio.
"""

import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 720, 1280
FPS = 12
DURATION = 48
FRAMES = FPS * DURATION
HORIZON = 980
HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- sky

def build_sky():
    """Vertical indigo -> violet gradient with a warm blush at the horizon."""
    top = np.array([8, 6, 38], dtype=np.float64)
    mid = np.array([46, 16, 92], dtype=np.float64)
    low = np.array([88, 30, 110], dtype=np.float64)
    warm = np.array([255, 110, 170], dtype=np.float64)
    ys = np.linspace(0.0, 1.0, H)[:, None]
    col = np.where(ys < 0.55,
                   top[None, :] + (mid - top)[None, :] * (ys / 0.55),
                   mid[None, :] + (low - mid)[None, :] * ((ys - 0.55) / 0.45))
    glow = np.exp(-((np.linspace(0, H - 1, H) - HORIZON) ** 2) / (2 * 150.0 ** 2))
    col = col + warm[None, :] * glow[:, None] * 0.35
    arr = np.repeat(np.clip(col, 0, 255).astype(np.uint8)[:, None, :], W, axis=1)
    return Image.fromarray(arr, "RGB")


def build_nebula(seed, hues):
    """A wide RGBA layer of soft blurred colour blobs, wider than the
    frame so it can drift sideways during the clip."""
    rng = np.random.default_rng(seed)
    layer = Image.new("RGBA", (1100, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(46):
        cx, cy = rng.uniform(0, 1100), rng.uniform(0, H * 0.95)
        rx, ry = rng.uniform(90, 320), rng.uniform(60, 220)
        colour = hues[rng.integers(0, len(hues))]
        alpha = int(rng.uniform(14, 42))
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry],
                  fill=colour + (alpha,))
    return layer.filter(ImageFilter.GaussianBlur(70))


def build_stars(seed, count=280):
    rng = np.random.default_rng(seed)
    stars = []
    for _ in range(count):
        stars.append((
            float(rng.uniform(0, W)), float(rng.uniform(0, HORIZON - 30)),
            float(rng.uniform(0.7, 2.1)), float(rng.uniform(0, math.tau)),
            float(rng.uniform(0.4, 1.4)), rng.uniform() < 0.08,
        ))
    return stars


# ---------------------------------------------------------------- planet

def build_planet_sprite():
    """A ringed planet drawn once at high resolution (disc radius 250,
    canvas 720) and scaled per frame."""
    S = 720
    c = S // 2
    R = 250
    sprite = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(sprite)
    # rings behind the disc
    for i, (rw, col) in enumerate([
            (330, (255, 214, 150, 150)), (306, (140, 240, 255, 120)),
            (282, (255, 160, 220, 110))]):
        d.ellipse([c - rw, c - rw * 0.30, c + rw, c + rw * 0.30],
                  outline=col, width=9)
    # disc with horizontal synthwave bands, shaded in numpy
    yy, xx = np.mgrid[0:S, 0:S]
    dist = np.sqrt((xx - c) ** 2 + (yy - c) ** 2)
    mask = dist <= R
    band_cols = np.array([
        [255, 183, 220], [232, 164, 255], [178, 132, 255],
        [140, 160, 255], [120, 210, 255], [168, 150, 255],
        [238, 170, 235]], dtype=np.float64)
    band = np.clip(((yy - (c - R)) / (2 * R) * len(band_cols)).astype(int),
                   0, len(band_cols) - 1)
    img = band_cols[band]
    shade = 1.05 - 0.5 * ((yy - (c - R)) / (2 * R)) ** 2
    shade = shade * (0.82 + 0.18 * (xx - c) / R)
    img = img * shade[:, :, None]
    alpha = np.where(mask, 255, 0).astype(np.uint8)
    disc = np.dstack([np.clip(img, 0, 255).astype(np.uint8), alpha])
    sprite.alpha_composite(Image.fromarray(disc, "RGBA"))
    # front half of the rings, over the disc
    d = ImageDraw.Draw(sprite)
    for rw, col in [(330, (255, 214, 150, 170)), (306, (140, 240, 255, 140)),
                    (282, (255, 160, 220, 130))]:
        d.arc([c - rw, c - rw * 0.30, c + rw, c + rw * 0.30],
              start=0, end=180, fill=col, width=9)
    return sprite


# ---------------------------------------------------------------- helpers

def screen(base, layer):
    """Screen-blend an RGBA layer onto an RGB image."""
    b = 255 - np.asarray(base).astype(np.int32)
    l = 255 - np.asarray(layer.convert("RGB")).astype(np.int32)
    out = 255 - (b * l // 255)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def glow_layer(cx, cy, radius, colour, peak_alpha):
    """A soft radial glow disc centred at (cx, cy).  The disc is drawn
    well inside its canvas so the blur falls to zero before the edge;
    a disc touching the canvas edge would paste as a visible square."""
    size = int(radius * 2)
    if size <= 0:
        return None, 0, 0
    g = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    inset = size * 0.30
    d.ellipse([inset, inset, size - inset, size - inset],
              fill=colour + (peak_alpha,))
    g = g.filter(ImageFilter.GaussianBlur(radius * 0.40))
    return g, int(cx - radius), int(cy - radius)


def draw_grid_floor(img, t):
    """Perspective grid below the horizon plus a chrome shine band."""
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, HORIZON, W, H], fill=(7, 5, 22, 255))
    vpx, vpy = W // 2, HORIZON
    for gx in range(-1800, 2521, 180):
        bx = vpx + (gx - vpx) * 0.07
        d.line([gx, H, bx, vpy], fill=(0, 210, 255, 90), width=2)
    phase = (t * 0.45) % 1.0
    for k in range(12):
        p = ((k + phase) / 12.0) ** 2.1
        y = HORIZON + (H - HORIZON) * p
        a = int(40 + 160 * p)
        d.line([0, y, W, y], fill=(255, 90, 200, a), width=2)
    # chrome band: stacked bright lines at the horizon
    for i, (off, col) in enumerate([
            (-7, (120, 240, 255, 120)), (-3, (255, 255, 255, 230)),
            (0, (255, 190, 240, 255)), (3, (255, 255, 255, 200)),
            (7, (150, 120, 255, 120))]):
        d.line([0, HORIZON + off, W, HORIZON + off], fill=col, width=2)


def draw_mage(img, t):
    """The cloaked star mage on the rocky outcrop (left foreground).

    Fades in 10-14 s, staff rests low, then the staff rises 36-44 s
    while the orb glow blooms."""
    # rocky outcrop silhouette
    d = ImageDraw.Draw(img, "RGBA")
    rock = [(0, 1010), (60, 962), (120, 928), (185, 918), (250, 940),
            (310, 985), (330, 1060), (300, 1280), (0, 1280)]
    d.polygon(rock, fill=(10, 8, 24, 255))
    d.line([(60, 962), (120, 928), (185, 918), (250, 940)],
           fill=(90, 80, 160, 255), width=3)

    fade = min(max((t - 10.0) / 4.0, 0.0), 1.0)
    if fade <= 0.0:
        return None
    cx, feet = 168, 922
    shoulder = feet - 168
    head_y = shoulder - 34
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    m = ImageDraw.Draw(layer)
    robe = (16, 12, 34, 255)
    trim = (212, 175, 55, 255)
    # flowing cloak sweep to the left, robe body; the sweep sways
    # gently in the star-wind so the silhouette never sits frozen
    sway = int(7 * math.sin(t * 0.8))
    m.polygon([(cx - 96 + sway, feet), (cx - 30, shoulder + 26),
               (cx - 6, feet)], fill=robe)
    m.polygon([(cx - 54, feet), (cx - 14, shoulder), (cx + 20, shoulder),
               (cx + 58, feet)], fill=robe)
    m.line([(cx - 14, shoulder + 4), (cx + 2, feet - 4)], fill=trim, width=3)
    # head and pointed hood
    m.ellipse([cx - 17, head_y - 16, cx + 17, head_y + 18], fill=robe)
    m.polygon([(cx - 26, head_y + 8), (cx + 26, head_y + 8),
               (cx + 4, head_y - 44)], fill=robe)
    m.ellipse([cx - 6, head_y - 2, cx + 9, head_y + 13],
              fill=(255, 214, 170, 255))
    # staff: angle sweeps from low (down-right) to raised (up)
    rise = min(max((t - 36.0) / 8.0, 0.0), 1.0)
    rise = rise * rise * (3 - 2 * rise)  # smoothstep
    phi = math.radians(118 - 96 * rise)  # from vertical-down-ish to up
    hand = (cx + 34, shoulder + 42)
    L = 215
    tip = (hand[0] + L * math.sin(phi), hand[1] - L * math.cos(phi))
    m.line([hand, tip], fill=(30, 22, 48, 255), width=6)
    m.line([hand, tip], fill=trim, width=2)
    # orb core
    pulse = 1.0 + 0.15 * math.sin(2 * math.pi * t / 6.0)
    bloom = 1.0 + 1.6 * min(max((t - 40.0) / 7.0, 0.0), 1.0)
    orb_r = 11 * pulse
    m.ellipse([tip[0] - orb_r, tip[1] - orb_r, tip[0] + orb_r,
               tip[1] + orb_r], fill=(255, 240, 200, 255))
    if fade < 1.0:
        alpha = layer.split()[3].point(lambda a: int(a * fade))
        layer.putalpha(alpha)
    img.alpha_composite(layer)
    glow_r = 46 * pulse * bloom
    return (tip[0], tip[1], glow_r, bloom)


def draw_comet(img, t):
    if not (31.0 <= t <= 37.5):
        return
    p = (t - 31.0) / 6.5
    hx, hy = 780 - 940 * p, 130 + 330 * p
    dx, dy = -940 / 6.5, 330 / 6.5
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for k in range(26):
        back = k * 8
        a = max(0, 200 - k * 9)
        wdt = max(1, 7 - k // 4)
        d.line([hx - ux * back, hy - uy * back,
                hx - ux * (back + 9), hy - uy * (back + 9)],
               fill=(170, 230, 255, a), width=wdt)
    d.ellipse([hx - 9, hy - 9, hx + 9, hy + 9], fill=(255, 255, 255, 255))
    img.alpha_composite(layer)


# ---------------------------------------------------------------- frames

def render_frames(pipe):
    sky = build_sky()
    neb_a = build_nebula(7, [(255, 80, 200), (140, 80, 255), (90, 40, 160)])
    neb_b = build_nebula(21, [(40, 200, 230), (30, 120, 220), (255, 90, 160)])
    stars = build_stars(3)
    planet = build_planet_sprite()

    for f in range(FRAMES):
        t = f / FPS
        img = sky.copy()
        # drifting nebulae (screen blend), cropped from the wide layers
        off_a = int(150 - 90 * (t / DURATION))
        img = screen(img, neb_a.crop((off_a, 0, off_a + W, H)))
        off_b = int(40 + 110 * (t / DURATION))
        img = screen(img, neb_b.crop((off_b, 0, off_b + W, H)))
        img = img.convert("RGBA")

        # twinkling stars
        d = ImageDraw.Draw(img)
        for x, y, r, ph, sp, big in stars:
            a = int(120 + 120 * (0.5 + 0.5 * math.sin(2 * math.pi * sp * t + ph)))
            d.ellipse([x - r, y - r, x + r, y + r],
                      fill=(235, 240, 255, a))
            if big:
                d.line([x - 7, y, x + 7, y], fill=(200, 220, 255, a // 2), width=1)
                d.line([x, y - 7, x, y + 7], fill=(200, 220, 255, a // 2), width=1)

        # planet rises and grows, easing out
        pr = t / DURATION
        ease = 1 - (1 - pr) ** 2
        pcy = 1120 - 660 * ease
        prad = int(120 + 95 * ease)
        sprite = planet.resize((prad * 2, prad * 2), Image.LANCZOS)
        img.alpha_composite(sprite, (int(468 - prad), int(pcy - prad)))

        draw_grid_floor(img, t)
        orb = draw_mage(img, t)
        draw_comet(img, t)

        # orb glow, plus expanding rings at the climax
        if orb is not None:
            ox, oy, gr, bloom = orb
            g, gx, gy = glow_layer(ox, oy, gr, (255, 214, 140), 150)
            if g is not None:
                img.alpha_composite(g, (gx, gy))
            if bloom > 1.05:
                d = ImageDraw.Draw(img)
                for j, lag in enumerate((0.0, 1.4, 2.8)):
                    rr = (t - 40.0 - lag) * 46
                    if 0 < rr < 330:
                        a = int(120 * (1 - rr / 330) * (bloom - 1) / 1.6)
                        d.ellipse([ox - rr, oy - rr, ox + rr, oy + rr],
                                  outline=(255, 226, 170, max(a, 0)), width=3)

        pipe.stdin.write(img.convert("RGB").tobytes())
    pipe.stdin.close()
    pipe.wait()


def encode_video():
    silent = os.path.join(HERE, "_silent.mp4")
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "20",
           "-pix_fmt", "yuv420p", silent]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    render_frames(proc)
    if not os.path.exists(silent):
        raise RuntimeError("frame encoding failed")

    # New Age pad: stacked sines (Cmaj7 + sub), slow tremolo swells,
    # gentle echo, fades at both ends.
    notes = [(65.41, 0.50, 11.0), (130.81, 0.34, 12.0), (196.00, 0.26, 9.0),
             (329.63, 0.20, 13.0), (493.88, 0.12, 10.0)]
    args = ["ffmpeg", "-y", "-i", silent]
    for freq, _vol, _per in notes:
        args += ["-f", "lavfi", "-i", f"sine=frequency={freq}:duration={DURATION}"]
    chains = []
    for i, (_freq, vol, per) in enumerate(notes, start=1):
        chains.append(
            f"[{i}:a]volume='0.55+0.45*sin(2*PI*t/{per})':eval=frame,"
            f"volume={vol}[n{i}]")
    mix = "".join(f"[n{i}]" for i in range(1, len(notes) + 1))
    chains.append(
        f"{mix}amix=inputs={len(notes)}:normalize=0,lowpass=f=1100,"
        "aecho=0.8:0.65:70:0.25,afade=t=in:st=0:d=3,"
        f"afade=t=out:st={DURATION - 4}:d=4,volume=0.9[aout]")
    args += ["-filter_complex", ";".join(chains),
             "-map", "0:v", "-map", "[aout]",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
             "-t", str(DURATION), os.path.join(HERE, "video.mp4")]
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    os.remove(silent)


if __name__ == "__main__":
    encode_video()
    print(os.path.join(HERE, "video.mp4"))
