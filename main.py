#!/usr/bin/env python3
"""Draw "Loaf Achieved": a flour-dusted kitchen robot hoisting a lopsided
sourdough loaf, and write it as a 1024x1024 PNG.

Everything is generated here with the Python standard library only:
a small rasteriser (ellipses, rounded rectangles, capsules, arcs) over an
RGB pixel buffer, plus a zlib/struct PNG encoder. No external files, no
PIL, fully deterministic (fixed random seed).

Output: $MAKEFUN_OUTPUT_DIR/entry.png when set, else /output/entry.png,
written atomically (temporary file plus rename), mode 0644.
"""

import math
import os
import random
import struct
import tempfile
import zlib

W = H = 1024
buf = bytearray(W * H * 3)
rng = random.Random(20261214)


# ---------------------------------------------------------------- rasteriser
def blend(x, y, color, alpha):
    if alpha <= 0 or not (0 <= x < W and 0 <= y < H):
        return
    if alpha > 1:
        alpha = 1.0
    i = (y * W + x) * 3
    if alpha >= 1:
        buf[i], buf[i + 1], buf[i + 2] = color
    else:
        inv = 1.0 - alpha
        buf[i] = int(buf[i] * inv + color[0] * alpha)
        buf[i + 1] = int(buf[i + 1] * inv + color[1] * alpha)
        buf[i + 2] = int(buf[i + 2] * inv + color[2] * alpha)


def _scan(x0, y0, x1, y1, sdf, color, alpha=1.0, soft=1.6):
    """Fill where sdf(x, y) <= 0, anti-aliased over `soft` pixels."""
    cr, cg, cb = color
    for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
        base = y * W * 3
        for x in range(max(0, int(x0)), min(W, int(x1) + 1)):
            d = sdf(x + 0.5, y + 0.5)
            if d < soft:
                a = alpha * min(1.0, (soft - d) / (2 * soft) + 0.5)
                i = base + x * 3
                if a >= 1:
                    buf[i], buf[i + 1], buf[i + 2] = cr, cg, cb
                elif a > 0:
                    inv = 1.0 - a
                    buf[i] = int(buf[i] * inv + cr * a)
                    buf[i + 1] = int(buf[i + 1] * inv + cg * a)
                    buf[i + 2] = int(buf[i + 2] * inv + cb * a)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    ex = math.hypot(rx * c, ry * s) + 3  # tight bounding box of the rotation
    ey = math.hypot(rx * s, ry * c) + 3

    def sdf(x, y):
        dx, dy = x - cx, y - cy
        u = (dx * c + dy * s) / rx
        v = (-dx * s + dy * c) / ry
        return (math.hypot(u, v) - 1.0) * min(rx, ry)

    _scan(cx - ex, cy - ey, cx + ex, cy + ey, sdf, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    # Fast span fill (circles are the most-drawn shape: speckles, puffs, glow).
    cr, cg, cb = color
    solid = bytes(color)
    for y in range(max(0, int(cy - r - 1)), min(H, int(cy + r) + 2)):
        dy = y + 0.5 - cy
        if abs(dy) > r + 1:
            continue
        half = math.sqrt(max(0.0, r * r - dy * dy))
        x0 = max(0, int(cx - half - 1))
        x1 = min(W - 1, int(cx + half + 1))
        base = y * W * 3
        if alpha >= 1 and half > 2:
            # Solid interior by slice, anti-aliased rim by pixel.
            ix0, ix1 = int(cx - half + 1), int(cx + half)
            buf[base + ix0 * 3:base + ix1 * 3] = solid * (ix1 - ix0)
            rim = list(range(x0, ix0)) + list(range(ix1, x1 + 1))
        else:
            rim = range(x0, x1 + 1)
        for x in rim:
            d = math.hypot(x + 0.5 - cx, dy) - r
            if d < 1.6:
                a = alpha * min(1.0, (1.6 - d) / 3.2 + 0.5)
                i = base + x * 3
                if a >= 1:
                    buf[i], buf[i + 1], buf[i + 2] = cr, cg, cb
                elif a > 0:
                    inv = 1.0 - a
                    buf[i] = int(buf[i] * inv + cr * a)
                    buf[i + 1] = int(buf[i + 1] * inv + cg * a)
                    buf[i + 2] = int(buf[i + 2] * inv + cb * a)


def rrect(cx, cy, w, h, rad, color, alpha=1.0, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    hw, hh = w / 2 - rad, h / 2 - rad
    ex = abs(w / 2 * c) + abs(h / 2 * s) + 3
    ey = abs(w / 2 * s) + abs(h / 2 * c) + 3

    def sdf(x, y):
        dx, dy = x - cx, y - cy
        u = abs(dx * c + dy * s) - hw
        v = abs(-dx * s + dy * c) - hh
        return math.hypot(max(u, 0), max(v, 0)) + min(max(u, v), 0) - rad

    _scan(cx - ex, cy - ey, cx + ex, cy + ey, sdf, color, alpha)


def capsule(x1, y1, x2, y2, width, color, alpha=1.0):
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy or 1.0
    r = width / 2 + 3

    def sdf(x, y):
        t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length2))
        return math.hypot(x - (x1 + t * dx), y - (y1 + t * dy)) - width / 2

    _scan(min(x1, x2) - r, min(y1, y2) - r, max(x1, x2) + r, max(y1, y2) + r,
          sdf, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0, rot=0.0):
    """Thick elliptical arc; angles in radians, 0 = +x, positive = down."""
    steps = max(24, int(abs(a1 - a0) * max(rx, ry) / 3))
    c, s = math.cos(rot), math.sin(rot)
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        u, v = rx * math.cos(a), ry * math.sin(a)
        p = (cx + u * c - v * s, cy + u * s + v * c)
        if prev:
            capsule(prev[0], prev[1], p[0], p[1], width, color, alpha)
        prev = p


def rect(x0, y0, x1, y1, color, alpha=1.0):
    rrect((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 0.5, color, alpha)


def speckles(cx, cy, rx, ry, n, color=(255, 252, 244), rmax=5, alpha=0.85):
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        d = math.sqrt(rng.uniform(0, 1))
        x, y = cx + rx * d * math.cos(a), cy + ry * d * math.sin(a)
        circle(x, y, rng.uniform(1.2, rmax), color, alpha * rng.uniform(0.4, 1))


def puff(cx, cy, scale, alpha=0.5):
    """A soft flour cloud: overlapping pale circles."""
    for dx, dy, r in ((0, 0, 46), (-42, 10, 32), (42, 8, 34), (-16, -22, 30),
                      (20, -20, 28), (0, 18, 36)):
        circle(cx + dx * scale, cy + dy * scale, r * scale, (255, 250, 238), alpha)
    speckles(cx, cy, 70 * scale, 42 * scale, 26, rmax=3.5, alpha=0.7)


# ------------------------------------------------------------------- palette
CREAM = (255, 246, 226)
TEAL = (94, 178, 168)
TEAL_D = (62, 133, 128)
TEAL_L = (150, 214, 200)
FACE = (38, 52, 66)
AMBER = (255, 196, 84)
APRON = (255, 250, 238)
APRON_SH = (232, 216, 188)
WOOD = (176, 116, 66)
WOOD_D = (140, 86, 46)
CRUST = (201, 128, 58)
CRUST_D = (158, 92, 40)
CRUST_L = (232, 172, 96)
SCORE = (250, 224, 172)
PINK = (244, 150, 140)


# --------------------------------------------------------------------- scene
def background():
    # Warm wall, vertical gradient.
    top, bot = (250, 214, 160), (233, 164, 104)
    for y in range(H):
        t = y / H
        row = bytes(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        buf[y * W * 3:(y + 1) * W * 3] = row * W
    # Faint wall tiles.
    for y in range(96, 800, 96):
        rect(0, y, W, y + 3, (255, 232, 196), 0.35)
    for x in range(64, W, 128):
        rect(x, 0, x + 3, 800, (255, 232, 196), 0.22)
    # Big soft glow behind the robot and loaf (the focal halo).
    for r, a in ((470, 0.16), (390, 0.18), (310, 0.20), (235, 0.20)):
        circle(512, 470, r, (255, 240, 205), a)
    # Arched window, left, with evening light.
    rrect(150, 300, 210, 380, 100, (255, 236, 196), 0.9)
    rrect(150, 300, 186, 356, 90, (255, 205, 140), 0.95)
    circle(112, 215, 34, (255, 244, 205), 0.95)          # low sun
    ellipse(150, 430, 92, 60, (240, 170, 105), 0.55)     # hills
    ellipse(105, 455, 80, 48, (226, 146, 92), 0.55)
    capsule(150, 128, 150, 472, 8, WOOD_D, 0.55)
    capsule(58, 300, 242, 300, 8, WOOD_D, 0.55)
    # Round kitchen clock, top right, clear of the loaf.
    circle(912, 142, 56, WOOD_D)
    circle(912, 142, 47, CREAM)
    capsule(912, 142, 912, 108, 7, FACE)
    capsule(912, 142, 938, 156, 7, FACE)
    circle(912, 142, 7, (214, 96, 80))
    # String lights across the top corners.
    for i in range(9):
        x = 40 + i * 118
        y = 44 + 26 * math.sin(i / 8 * math.pi)
        if 330 < x < 700:
            continue  # keep the loaf's silhouette clean
        capsule(x - 58, y - 14, x, y, 3, (150, 96, 60), 0.7)
        circle(x, y + 12, 17, (255, 214, 130), 0.35)
        circle(x, y + 12, 9, (255, 226, 160), 0.95)


def counter():
    rect(0, 796, W, 852, (196, 138, 84))                 # counter top
    rect(0, 796, W, 806, (222, 170, 112))
    for y in (820, 838):
        rect(0, y, W, y + 3, WOOD_D, 0.35)              # wood grain
    rect(0, 852, W, H, (154, 96, 58))                    # cabinet front
    for x in (170, 512, 854):                            # cabinet doors
        rrect(x, 938, 300, 140, 16, (168, 108, 66))
        circle(x, 884, 9, (120, 72, 40))
    # Checkered towel hanging at the right.
    rrect(884, 912, 96, 128, 10, (250, 244, 228))
    for i in range(4):
        rect(840 + i * 24, 850, 852 + i * 24, 974, (214, 96, 80), 0.55)
        rect(836, 862 + i * 28, 932, 874 + i * 28, (214, 96, 80), 0.55)
    # Flour dusted all over the counter top.
    for cx, rx in ((240, 150), (512, 210), (790, 160)):
        ellipse(cx, 822, rx, 20, (255, 250, 238), 0.5)
    speckles(512, 822, 470, 22, 130, rmax=4, alpha=0.8)


def props():
    # Tipped flour sack, left, spilling a mound.
    ellipse(168, 800, 96, 22, (120, 70, 40), 0.30)       # shadow
    rrect(150, 716, 150, 168, 34, (240, 226, 196), rot=-0.10)
    rrect(150, 716, 150, 168, 34, (0, 0, 0), 0.0)
    ellipse(150, 646, 66, 26, (255, 252, 244))           # flour heaped in the sack
    ellipse(150, 652, 66, 22, (244, 236, 218))
    circle(150, 724, 40, (214, 96, 80))                  # label
    ellipse(150, 720, 24, 15, SCORE)                     # little loaf on the label
    arc(138, 714, 12, 7, math.pi * 1.1, math.pi * 1.9, 4, CRUST_D)
    ellipse(262, 798, 74, 18, (255, 252, 244), 0.9)      # spilled mound
    ellipse(262, 790, 44, 16, (255, 252, 244), 0.95)
    # Mixing bowl with eggs, right.
    ellipse(856, 802, 104, 20, (120, 70, 40), 0.30)
    ellipse(856, 762, 104, 62, (96, 150, 170))
    ellipse(856, 736, 104, 30, (70, 118, 138))
    ellipse(856, 734, 88, 22, (250, 240, 216))           # batter
    for cx, cy in ((818, 724), (856, 714), (894, 724)):
        ellipse(cx, cy, 21, 27, (255, 250, 240))
        ellipse(cx - 6, cy - 9, 7, 10, (255, 255, 255), 0.8)
    # Rolling pin in front, left of the robot's feet.
    capsule(240, 848, 368, 848, 30, (236, 194, 140))
    capsule(208, 848, 246, 848, 16, WOOD_D)
    capsule(362, 848, 400, 848, 16, WOOD_D)
    speckles(304, 842, 70, 12, 26, rmax=3.5)


def loaf_blob(scale, color, alpha=1.0):
    """The lopsided loaf silhouette: a big tilted dome with a sagging lobe
    drooping off the right side, as if about to slide off the board."""
    cx, cy = 548, 190
    parts = ((0, 0, 302, 158, -0.30),        # main dome, leaning
             (218, 78, 138, 118, -0.15),     # sagging lobe, low right
             (-196, 52, 128, 96, -0.30),     # smaller left shoulder
             (96, 108, 170, 84, -0.22))      # belly
    for dx, dy, rx, ry, rot in parts:
        ellipse(cx + dx * scale, cy + dy * scale, rx * scale, ry * scale,
                color, alpha, rot=rot)


def loaf_and_board():
    # Board, tilted the way the loaf leans, clear above the robot's head.
    rrect(536, 350, 700, 38, 19, WOOD, rot=-0.085)
    rrect(536, 341, 700, 15, 7, (206, 152, 96), rot=-0.085)
    circle(202, 379, 16, WOOD_D)                         # board handle hole end
    circle(202, 379, 7, (120, 72, 40))
    # Loaf: dark outline pass, crust, shading, highlight.
    loaf_blob(0.895, CRUST_D)
    loaf_blob(0.86, CRUST)
    ellipse(630, 272, 215, 82, CRUST_D, 0.45, rot=-0.28)  # underside shade
    ellipse(475, 118, 205, 82, CRUST_L, 0.75, rot=-0.30)  # golden top light
    ellipse(430, 94, 115, 46, (246, 196, 122), 0.8, rot=-0.30)
    ellipse(762, 262, 82, 66, CRUST_L, 0.28, rot=-0.2)    # sagging lobe light
    # Scoring slashes: shallow pale cuts following the lean, not smiles.
    for cx, cy, ln in ((402, 142, 104), (518, 112, 118), (630, 114, 104),
                       (722, 164, 82)):
        arc(cx, cy, ln / 2, 10, math.pi * 0.10, math.pi * 0.90, 14, SCORE,
            alpha=0.95, rot=-0.55)
        arc(cx, cy - 3, ln / 2, 10, math.pi * 0.10, math.pi * 0.90, 6,
            (255, 242, 214), alpha=0.9, rot=-0.55)
    # Flour dusting on the crust.
    speckles(520, 140, 270, 95, 150, rmax=5, alpha=0.55)
    speckles(736, 248, 100, 72, 50, rmax=4.5, alpha=0.5)


def robot():
    cx = 512
    # Soft shadow on the counter.
    ellipse(cx, 812, 215, 30, (120, 70, 40), 0.35)
    # Arms first (behind the board), raised high and straining.
    for side in (-1, 1):
        shoulder = (cx + side * 138, 648)
        elbow = (cx + side * 242, 548)
        # Hands grip the board from below, at its ends, clear of the loaf.
        hand = (238, 388) if side < 0 else (830, 352)
        capsule(*shoulder, *elbow, 52, TEAL_D)
        capsule(*elbow, *hand, 46, TEAL)
        circle(*elbow, 31, TEAL_D)
        circle(elbow[0], elbow[1], 13, TEAL_L)
        speckles(elbow[0], elbow[1], 26, 26, 12, rmax=3.5)
    # Feet planted wide on the counter, knees bent with effort.
    for side in (-1, 1):
        capsule(cx + side * 74, 768, cx + side * 104, 800, 44, TEAL_D)
        ellipse(cx + side * 118, 806, 58, 22, TEAL_D)
        ellipse(cx + side * 118, 798, 58, 18, TEAL)
        speckles(cx + side * 118, 798, 50, 14, 14, rmax=3.5)
    # Round body.
    ellipse(cx, 692, 162, 128, TEAL_D)
    ellipse(cx, 684, 162, 128, TEAL)
    ellipse(cx - 58, 616, 84, 52, TEAL_L, 0.55, rot=-0.4)
    # Apron: bib, skirt, pocket, straps, and a floury handprint.
    rrect(cx, 700, 216, 196, 52, APRON_SH)
    rrect(cx, 692, 216, 196, 52, APRON)
    capsule(cx - 62, 606, cx - 92, 652, 20, APRON)       # straps
    capsule(cx + 62, 606, cx + 92, 652, 20, APRON)
    rrect(cx, 742, 104, 74, 20, (238, 222, 192))         # pocket
    rrect(cx, 714, 104, 16, 8, (220, 196, 158))
    ellipse(cx, 742, 30, 19, CRUST_L)                    # pocket loaf emblem
    arc(cx - 8, 736, 14, 8, math.pi * 1.1, math.pi * 1.9, 5, CRUST_D)
    circle(cx - 66, 676, 17, (255, 255, 255), 0.75)      # flour handprint
    for dx, dy in ((-20, -20), (-7, -26), (7, -26), (19, -18)):
        circle(cx - 66 + dx, 676 + dy, 7, (255, 255, 255), 0.75)
    speckles(cx, 700, 100, 92, 110, rmax=4.5, alpha=0.9)
    # Neck and head: a big friendly dome.
    rrect(cx, 584, 84, 44, 18, TEAL_D)
    for side in (-1, 1):                                 # ear knobs
        circle(cx + side * 182, 508, 34, TEAL_D)
        circle(cx + side * 182, 508, 19, AMBER)
        circle(cx + side * 182, 508, 9, (255, 226, 160))
    ellipse(cx, 496, 182, 150, TEAL_D)
    ellipse(cx, 486, 182, 150, TEAL)
    ellipse(cx - 72, 408, 96, 54, TEAL_L, 0.6, rot=-0.45)
    # Face screen.
    rrect(cx, 500, 286, 204, 84, (24, 36, 48))
    rrect(cx, 492, 286, 204, 84, FACE)
    ellipse(cx - 84, 440, 74, 34, (110, 150, 175), 0.35, rot=-0.5)  # glass shine
    # The one big glowing eye, squinting shut with pride: a happy ∩ arc
    # (through the top, so it reads as a squeezed-shut eye, not a smile),
    # layered for glow, with a proud raised brow above it.
    arc(cx, 500, 72, 56, math.pi * 1.06, math.pi * 1.94, 46, AMBER, alpha=0.22)
    arc(cx, 500, 72, 56, math.pi * 1.06, math.pi * 1.94, 30, AMBER, alpha=0.45)
    arc(cx, 500, 72, 56, math.pi * 1.06, math.pi * 1.94, 19, (255, 214, 120))
    arc(cx, 448, 86, 40, math.pi * 1.22, math.pi * 1.78, 12, TEAL_L, alpha=0.9)
    # Blush and a small, determined, pleased mouth.
    ellipse(cx - 104, 540, 34, 20, PINK, 0.75)
    ellipse(cx + 104, 540, 34, 20, PINK, 0.75)
    arc(cx, 528, 34, 30, math.pi * 0.15, math.pi * 0.85, 13, (255, 214, 120))
    # Flour dusted over the whole head, heaviest on top.
    speckles(cx, 392, 150, 58, 130, rmax=5.5, alpha=0.95)
    speckles(cx, 486, 172, 140, 90, rmax=4, alpha=0.7)
    ellipse(cx - 104, 364, 54, 20, (255, 252, 244), 0.55, rot=-0.3)
    ellipse(cx + 116, 376, 46, 18, (255, 252, 244), 0.5, rot=0.3)
    # Hands gripping the board's edge, drawn last so they overlap it.
    for hx, hy in ((238, 388), (830, 352)):
        circle(hx, hy, 34, TEAL_D)
        circle(hx, hy - 4, 31, TEAL)
        for f in (-1, 0, 1):                             # fingers over the board
            capsule(hx + f * 17, hy - 18, hx + f * 19, hy - 40, 15, TEAL)
        speckles(hx, hy, 28, 28, 16, rmax=3.5)


def flour_air():
    puff(196, 520, 0.85, 0.38)
    puff(838, 540, 0.95, 0.36)
    puff(268, 330, 0.55, 0.30)
    puff(884, 300, 0.52, 0.28)
    # Drifting motes catching the light.
    speckles(512, 470, 480, 430, 170, rmax=3, alpha=0.5)
    # Gentle vignette to keep the eye in the middle.
    for r, a in ((760, 0.10), (700, 0.10), (645, 0.10)):
        # ring: draw big soft dark ellipse, then punch the centre back is
        # not possible, so darken only the corners with four soft blobs
        for x, y in ((0, 0), (W, 0), (0, H), (W, H)):
            circle(x, y, r - 430, (110, 58, 30), a)


def render():
    background()
    counter()
    props()
    robot()          # arms and body first...
    loaf_and_board()  # ...loaf over the raised arms...
    # ...then re-grip: hands over the board edge.
    for hx, hy in ((238, 388), (830, 352)):
        circle(hx, hy, 34, TEAL_D)
        circle(hx, hy - 4, 31, TEAL)
        for f in (-1, 0, 1):
            capsule(hx + f * 17, hy - 18, hx + f * 19, hy - 40, 15, TEAL)
        speckles(hx, hy, 28, 28, 16, rmax=3.5)
    flour_air()


# ---------------------------------------------------------------- PNG encoder
def png_bytes():
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)  # 8-bit RGB
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main() -> None:
    render()
    data = png_bytes()
    if len(data) > 1024 * 1024:
        raise ValueError(f"PNG is {len(data)} bytes, over the 1 MiB gate")

    output_dir = (os.environ.get("MAKEFUN_OUTPUT_DIR") or "").strip() or "/output"
    os.makedirs(output_dir, exist_ok=True)
    target = os.path.join(output_dir, "entry.png")

    fd, tmp_path = tempfile.mkstemp(dir=output_dir, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, target)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


if __name__ == "__main__":
    main()
