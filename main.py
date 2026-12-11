#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. — the cake heist.

A masked pickle rappels on a spaghetti strand through the fridge's
security lasers to steal the cherry off the last slice of cake, while a
cheese wedge holds the loot sack and a ketchup bottle keeps lookout.
The wall clock says 3:00. Drawn programmatically with PIL at 2x and
downscaled, so every run reproduces the exact same PNG.
"""
import hashlib
import io
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

S = 2  # supersample factor; all coordinates below are in 1024-space
W = H = 1024
INK = (16, 28, 40, 255)  # near-navy outline used everywhere


def sc(v):
    return v * S


def pts(seq):
    return [(x * S, y * S) for x, y in seq]


def box(x0, y0, x1, y1):
    return [x0 * S, y0 * S, x1 * S, y1 * S]


def line(d, seq, fill, width):
    d.line(pts(seq), fill=fill, width=int(width * S), joint="curve")
    for x, y in (seq[0], seq[-1]):
        r = width * S / 2
        d.ellipse([x * S - r, y * S - r, x * S + r, y * S + r], fill=fill)


def ellipse(d, x0, y0, x1, y1, fill=None, outline=None, width=1):
    d.ellipse(box(x0, y0, x1, y1), fill=fill, outline=outline,
              width=int(width * S))


def rrect(d, x0, y0, x1, y1, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box(x0, y0, x1, y1), radius=r * S, fill=fill,
                        outline=outline, width=int(width * S))


def poly(d, seq, fill=None, outline=None, width=1):
    d.polygon(pts(seq), fill=fill)
    if outline:
        line(d, list(seq) + [seq[0]], outline, width)


def glow_layer(size, center, radius, color, peak=110):
    """Soft radial glow as an RGBA layer."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = center[0] * S, center[1] * S
    steps = 28
    for i in range(steps, 0, -1):
        r = radius * S * i / steps
        a = int(peak * (1 - i / steps) ** 1.6)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (a,))
    return layer.filter(ImageFilter.GaussianBlur(18 * S))


def background(img):
    d = ImageDraw.Draw(img, "RGBA")
    # dark kitchen around the fridge
    for y in range(H):
        t = y / H
        d.line([(0, y * S), (W * S, y * S)],
               fill=(int(8 + 10 * t), int(12 + 8 * t), int(28 + 14 * t), 255),
               width=S)
    # fridge cabinet + door frame
    rrect(d, 52, 34, 972, 990, 46, fill=(148, 168, 182, 255), outline=INK, width=7)
    rrect(d, 76, 58, 948, 966, 34, fill=(196, 214, 224, 255), outline=INK, width=5)
    # interior back wall, cool gradient
    for y in range(84, 942):
        t = (y - 84) / 858
        col = (int(38 - 14 * t), int(84 - 26 * t), int(104 - 26 * t), 255)
        d.line([(102 * S, y * S), (922 * S, y * S)], fill=col, width=S)
    # side walls in perspective
    poly(d, [(102, 84), (150, 128), (150, 898), (102, 942)],
         fill=(24, 58, 76, 255), outline=INK, width=4)
    poly(d, [(922, 84), (874, 128), (874, 898), (922, 942)],
         fill=(20, 50, 68, 255), outline=INK, width=4)
    poly(d, [(102, 84), (922, 84), (874, 128), (150, 128)],
         fill=(52, 102, 124, 255), outline=INK, width=4)
    # back-wall vent slots
    for i in range(5):
        x = 430 + i * 42
        rrect(d, x, 150, x + 24, 166, 8, fill=(18, 46, 62, 160))
    # door handle on the right frame
    rrect(d, 932, 330, 958, 620, 13, fill=(226, 238, 244, 255), outline=INK, width=5)
    # crisper drawer at the bottom, greens asleep inside
    rrect(d, 150, 824, 874, 940, 18, fill=(120, 178, 196, 70), outline=(210, 232, 240, 200), width=4)
    line(d, [(420, 848), (604, 848)], (230, 244, 248, 220), 10)
    for cx, cy, r in [(250, 905, 34), (320, 918, 26), (700, 908, 32), (782, 920, 24)]:
        ellipse(d, cx - r, cy - r * 0.7, cx + r, cy + r * 0.7,
                fill=(46, 122, 84, 120))
    # glass shelves (upper split, main full)
    for x0, x1, y in [(150, 372, 322), (652, 874, 322), (150, 874, 772)]:
        poly(d, [(x0, y), (x1, y), (x1 - 14, y + 20), (x0 + 14, y + 20)],
             fill=(168, 216, 232, 110), outline=(225, 243, 248, 210), width=3)
        line(d, [(x0 + 8, y + 3), (x1 - 8, y + 3)], (240, 250, 252, 230), 4)


def clock(d):
    cx, cy, r = 212, 196, 58
    ellipse(d, cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6,
            fill=(214, 58, 64, 255), outline=INK, width=6)
    ellipse(d, cx - r + 8, cy - r + 8, cx + r - 8, cy + r - 8,
            fill=(250, 246, 232, 255), outline=INK, width=4)
    for k in range(12):
        a = math.radians(k * 30)
        r1 = r - 22 if k % 3 == 0 else r - 18
        line(d, [(cx + r1 * math.sin(a), cy - r1 * math.cos(a)),
                 (cx + (r - 13) * math.sin(a), cy - (r - 13) * math.cos(a))],
             INK, 6 if k % 3 == 0 else 3)
    # 3:00 — minute hand up, hour hand right
    line(d, [(cx, cy), (cx, cy - 42)], INK, 8)
    line(d, [(cx, cy), (cx + 34, cy)], (214, 58, 64, 255), 10)
    ellipse(d, cx - 7, cy - 7, cx + 7, cy + 7, fill=INK)


def bulb(img):
    d = ImageDraw.Draw(img, "RGBA")
    line(d, [(824, 128), (824, 92)], INK, 7)
    # fixture
    rrect(d, 786, 128, 862, 158, 10, fill=(90, 108, 122, 255), outline=INK, width=5)
    ellipse(d, 788, 150, 860, 226, fill=(255, 236, 170, 255), outline=INK, width=6)
    ellipse(d, 806, 164, 838, 198, fill=(255, 252, 224, 255))
    # spotlight cone down to the cake
    cone = Image.new("RGBA", img.size, (0, 0, 0, 0))
    cd = ImageDraw.Draw(cone)
    cd.polygon(pts([(800, 210), (856, 210), (720, 780), (330, 780)]),
               fill=(255, 226, 150, 46))
    img.alpha_composite(cone.filter(ImageFilter.GaussianBlur(10 * S)))


def background_food(d):
    """Muted shelf dressing so the heroes pop: milk, jam, eggs, bottles."""
    mute_ink = (22, 44, 58, 255)
    # milk carton, upper left
    poly(d, [(288, 322), (288, 242), (316, 214), (344, 242), (344, 322)],
         fill=(232, 238, 240, 255), outline=mute_ink, width=5)
    poly(d, [(288, 242), (316, 214), (344, 242), (344, 264), (288, 264)],
         fill=(88, 150, 196, 255), outline=mute_ink, width=4)
    ellipse(d, 304, 278, 328, 302, fill=(88, 150, 196, 255))
    line(d, [(288, 264), (344, 264)], mute_ink, 4)
    line(d, [(316, 214), (316, 242)], mute_ink, 4)
    # egg carton, upper right
    rrect(d, 676, 282, 806, 322, 10, fill=(206, 188, 158, 255), outline=mute_ink, width=5)
    for cx in (706, 742, 778):
        ellipse(d, cx - 17, 248, cx + 17, 292, fill=(250, 244, 228, 255),
                outline=mute_ink, width=4)
    # sauce bottle
    rrect(d, 824, 244, 862, 322, 12, fill=(120, 66, 40, 255), outline=mute_ink, width=5)
    rrect(d, 834, 222, 852, 248, 6, fill=(240, 196, 84, 255), outline=mute_ink, width=4)


def shadow(d, cx, cy, rx, ry=14, alpha=90):
    ellipse(d, cx - rx, cy - ry, cx + rx, cy + ry, fill=(6, 20, 30, alpha))


def cake(img):
    """The prize: last slice on a stand, cherry on top."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    shadow(d, 512, 782, 190, 16, 110)
    # stand
    line(d, [(512, 742), (512, 768)], (214, 230, 238, 255), 12)
    ellipse(d, 452, 758, 572, 782, fill=(214, 230, 238, 255), outline=INK, width=5)
    ellipse(d, 330, 714, 694, 758, fill=(238, 246, 250, 255), outline=INK, width=6)
    ellipse(d, 356, 722, 668, 748, fill=(196, 220, 232, 255))
    # slice body: tip left, tall back edge right
    body = [(362, 716), (648, 716), (648, 548), (430, 612)]
    poly(d, body, fill=(252, 214, 160, 255), outline=INK, width=7)
    # sponge / jam layers following the slope
    for t, col, wdt in [(0.30, (244, 130, 168, 255), 17),
                        (0.58, (255, 248, 236, 255), 15),
                        (0.84, (244, 130, 168, 255), 15)]:
        y_back = 548 + (716 - 548) * t
        y_tip = 612 + (716 - 612) * t
        x_tip = 430 + (362 - 430) * t
        line(d, [(x_tip + 6, y_tip), (642, y_back)], col, wdt)
    # frosting cap with drips down the back edge
    line(d, [(448, 606), (646, 548)], (255, 250, 244, 255), 34)
    for dx, dy, dr in [(486, 600, 14), (536, 588, 17), (586, 574, 14), (626, 564, 16)]:
        ellipse(d, dx - dr, dy - dr, dx + dr, dy + dr + 16,
                fill=(255, 250, 244, 255))
        d.arc(box(dx - dr, dy - dr, dx + dr, dy + dr + 16), start=10, end=170,
              fill=INK, width=int(4 * S))
    line(d, [(448, 592), (646, 534)], INK, 5)
    # sprinkles on the cap
    for x, y, col in [(500, 572, (230, 70, 90)), (548, 560, (70, 160, 220)),
                      (596, 552, (90, 190, 110)), (462, 590, (240, 180, 60))]:
        line(d, [(x, y), (x + 14, y + 6)], col + (255,), 6)
    # the cherry — the loot
    line(d, [(606, 520), (620, 498)], (70, 130, 70, 255), 7)
    ellipse(d, 568, 512, 632, 576, fill=(216, 30, 58, 255), outline=INK, width=7)
    ellipse(d, 582, 524, 604, 546, fill=(255, 190, 200, 230))
    # sparkles
    for cx, cy, r in [(548, 500, 15), (652, 540, 11)]:
        line(d, [(cx - r, cy), (cx + r, cy)], (255, 240, 180, 255), 5)
        line(d, [(cx, cy - r), (cx, cy + r)], (255, 240, 180, 255), 5)
    img.alpha_composite(layer, (int(44 * S), int(14 * S)))


def lasers(img):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    beams = [((150, 500), (736, 772)), ((874, 472), (316, 772)),
             ((150, 758), (874, 566))]
    for a, b in beams:
        line(d, [a, b], (255, 40, 60, 70), 13)
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(4 * S)))
    d = ImageDraw.Draw(img, "RGBA")
    for a, b in beams:
        line(d, [a, b], (255, 64, 80, 235), 4)
        for x, y in (a, b):
            ellipse(d, x - 11, y - 11, x + 11, y + 11,
                    fill=(52, 64, 76, 255), outline=INK, width=4)
            ellipse(d, x - 4, y - 4, x + 4, y + 4, fill=(255, 90, 100, 255))


def pickle(img):
    """Masked pickle rappelling, drawn upright on a layer then tilted."""
    layer = Image.new("RGBA", (int(420 * S), int(560 * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    cx = 210  # layer-local centre x (1024-space units)
    # legs + boots kicking below the body
    line(d, [(cx - 26, 452), (cx - 58, 512)], (52, 140, 70, 255), 26)
    line(d, [(cx + 30, 452), (cx + 66, 500)], (52, 140, 70, 255), 26)
    for bx, by in [(cx - 78, 500), (cx + 52, 488)]:
        rrect(d, bx, by, bx + 56, by + 30, 12, fill=(38, 40, 52, 255),
              outline=INK, width=5)
    # body: fat capsule
    rrect(d, cx - 72, 96, cx + 72, 470, 72, fill=(74, 178, 92, 255),
          outline=INK, width=8)
    rrect(d, cx - 72, 96, cx - 18, 470, 54, fill=(112, 206, 120, 255))
    rrect(d, cx + 34, 120, cx + 72, 446, 38, fill=(48, 140, 70, 255))
    # bumps
    for x, y, r in [(cx - 44, 150, 9), (cx + 30, 196, 8), (cx - 52, 300, 9),
                    (cx + 44, 330, 8), (cx - 30, 396, 9), (cx + 18, 428, 7),
                    (cx - 58, 222, 7)]:
        ellipse(d, x - r, y - r, x + r, y + r, fill=(150, 224, 150, 255),
                outline=(40, 120, 60, 255), width=3)
    # burglar mask across the eyes
    rrect(d, cx - 76, 196, cx + 76, 258, 30, fill=(26, 30, 44, 255),
          outline=INK, width=5)
    for ex in (cx - 34, cx + 34):
        ellipse(d, ex - 21, 206, ex + 21, 248, fill=(255, 255, 255, 255))
        # pupils locked down-right, on the cherry
        ellipse(d, ex + 2, 224, ex + 18, 244, fill=INK)
        ellipse(d, ex + 6, 226, ex + 12, 234, fill=(255, 255, 255, 255))
    # gritted mouth
    rrect(d, cx - 30, 286, cx + 34, 314, 12, fill=(255, 255, 255, 255),
          outline=INK, width=5)
    for i in range(1, 4):
        line(d, [(cx - 30 + i * 16, 288), (cx - 30 + i * 16, 312)], INK, 3)
    line(d, [(cx - 30, 300), (cx + 34, 300)], INK, 3)
    # sweat drops flying off
    for x, y in [(cx - 108, 180), (cx + 104, 150), (cx - 100, 268)]:
        poly(d, [(x, y - 20), (x - 12, y + 10), (x + 12, y + 10)],
             fill=(140, 216, 248, 255), outline=INK, width=4)
        ellipse(d, x - 12, y - 2, x + 12, y + 20, fill=(140, 216, 248, 255),
                outline=INK, width=4)
    # arm up gripping the rope
    line(d, [(cx - 58, 300), (cx - 108, 190), (cx - 96, 96)],
         (52, 140, 70, 255), 26)
    ellipse(d, cx - 122, 66, cx - 70, 118, fill=(38, 40, 52, 255),
            outline=INK, width=5)  # glove on the rope
    # arm reaching down-right for the cherry
    line(d, [(cx + 60, 330), (cx + 124, 402), (cx + 152, 458)],
         (52, 140, 70, 255), 26)
    # open glove, fingers spread
    gx, gy = cx + 160, 472
    ellipse(d, gx - 26, gy - 26, gx + 26, gy + 26, fill=(38, 40, 52, 255),
            outline=INK, width=5)
    for ang in (-50, -15, 20, 55):
        a = math.radians(ang + 90)
        line(d, [(gx, gy), (gx + 40 * math.cos(a), gy + 40 * math.sin(a))],
             (38, 40, 52, 255), 13)
    # harness strap
    line(d, [(cx - 70, 356), (cx + 70, 356)], (120, 78, 44, 255), 16)
    rrect(d, cx - 16, 342, cx + 16, 372, 6, fill=(240, 196, 84, 255),
          outline=INK, width=4)
    tilted = layer.rotate(16, resample=Image.BICUBIC, expand=True)
    tilted = tilted.resize((int(tilted.width * 0.84), int(tilted.height * 0.84)),
                           Image.LANCZOS)
    img.alpha_composite(tilted, (int(252 * S), int(66 * S)))


def rope(d):
    # pulley on the ceiling + spaghetti strand to the pickle's glove
    ellipse(d, 470, 104, 522, 156, fill=(90, 108, 122, 255), outline=INK, width=6)
    ellipse(d, 488, 122, 504, 138, fill=INK)
    sag = [(496, 130), (452, 168), (408, 200), (368, 222)]
    line(d, sag, (246, 214, 140, 255), 9)
    line(d, sag, (196, 156, 84, 255), 3)


def cheese(d):
    """Accomplice cheese wedge holding the loot sack open."""
    shadow(d, 238, 784, 118, 13, 100)
    # bulging loot sack with a rolled rim
    poly(d, [(292, 772), (300, 690), (368, 690), (380, 772)],
         fill=(150, 104, 62, 255), outline=INK, width=6)
    ellipse(d, 288, 700, 384, 782, fill=(150, 104, 62, 255))
    d.arc(box(288, 700, 384, 782), start=0, end=180, fill=INK, width=int(6 * S))
    ellipse(d, 292, 664, 378, 700, fill=(120, 82, 46, 255), outline=INK, width=6)
    ellipse(d, 306, 672, 364, 692, fill=(40, 26, 16, 255))
    ellipse(d, 322, 724, 352, 754, fill=(216, 30, 58, 255), outline=INK, width=4)
    line(d, [(337, 724), (350, 710)], (70, 130, 70, 255), 5)
    # wedge body, tall enough to read at thumbnail size
    poly(d, [(124, 772), (124, 598), (296, 772)],
         fill=(250, 196, 64, 255), outline=INK, width=7)
    for x, y, r in [(170, 706, 19), (216, 742, 14), (152, 752, 11), (196, 668, 10)]:
        ellipse(d, x - r, y - r, x + r, y + r, fill=(232, 158, 44, 255),
                outline=(196, 124, 32, 255), width=4)
    # eyes glancing up at the pickle
    for ex in (160, 200):
        ellipse(d, ex - 17, 636, ex + 17, 674, fill=(255, 255, 255, 255),
                outline=INK, width=4)
        ellipse(d, ex + 2, 638, ex + 15, 656, fill=INK)
    # worried mouth
    d.arc(box(162, 690, 204, 722), start=200, end=340, fill=INK, width=int(5 * S))
    # sweat drop
    poly(d, [(118, 612), (106, 640), (130, 640)], fill=(140, 216, 248, 255),
         outline=INK, width=4)
    ellipse(d, 106, 630, 130, 654, fill=(140, 216, 248, 255), outline=INK, width=4)
    # arm holding the sack rim
    line(d, [(210, 724), (296, 688)], (232, 158, 44, 255), 20)
    ellipse(d, 282, 668, 318, 702, fill=(38, 40, 52, 255), outline=INK, width=5)


def ketchup(d):
    """Lookout ketchup bottle, mask on, waving 'hurry up'."""
    shadow(d, 800, 782, 76, 13, 100)
    # body
    rrect(d, 744, 600, 856, 772, 34, fill=(216, 48, 52, 255), outline=INK, width=7)
    rrect(d, 744, 600, 786, 772, 30, fill=(238, 96, 92, 255))
    # neck + cap
    poly(d, [(772, 600), (782, 552), (818, 552), (828, 600)],
         fill=(216, 48, 52, 255), outline=INK, width=6)
    rrect(d, 776, 520, 824, 556, 9, fill=(250, 246, 232, 255), outline=INK, width=6)
    # label
    rrect(d, 762, 676, 838, 742, 14, fill=(250, 246, 232, 255), outline=INK, width=5)
    ellipse(d, 786, 690, 814, 720, fill=(216, 48, 52, 255))
    line(d, [(800, 690), (812, 678)], (70, 130, 70, 255), 6)
    # mask + eyes darting right (toward the door)
    rrect(d, 740, 606, 860, 652, 22, fill=(26, 30, 44, 255), outline=INK, width=5)
    for ex in (776, 822):
        ellipse(d, ex - 16, 612, ex + 16, 646, fill=(255, 255, 255, 255))
        ellipse(d, ex + 4, 622, ex + 16, 640, fill=INK)
    # arm waving hurry-up
    line(d, [(848, 668), (898, 606)], (196, 36, 44, 255), 22)
    ellipse(d, 880, 574, 924, 618, fill=(38, 40, 52, 255), outline=INK, width=5)
    for ang in (-70, -35, 0):
        a = math.radians(ang)
        line(d, [(902, 584), (902 + 34 * math.sin(a), 584 - 34 * math.cos(a))],
             (38, 40, 52, 255), 11)


def render():
    img = Image.new("RGBA", (W * S, H * S), (10, 14, 30, 255))
    background(img)
    img.alpha_composite(glow_layer(img.size, (824, 190), 430, (255, 220, 140), 120))
    img.alpha_composite(glow_layer(img.size, (512, 620), 360, (255, 210, 150), 60))
    bulb(img)
    d = ImageDraw.Draw(img, "RGBA")
    background_food(d)
    clock(d)
    cheese(d)
    ketchup(d)
    cake(img)
    d = ImageDraw.Draw(img, "RGBA")
    lasers(img)
    d = ImageDraw.Draw(img, "RGBA")
    rope(d)
    pickle(img)
    # vignette to push the eye to the centre
    vig = Image.new("RGBA", img.size, (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.ellipse(box(-260, -260, 1284, 1284), fill=(0, 0, 0, 0))
    ring = Image.new("RGBA", img.size, (4, 8, 20, 150))
    ring.paste(vig, (0, 0), vig)
    mask = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(mask)
    md.ellipse(box(60, 40, 964, 984), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(90 * S))
    img.paste(Image.new("RGBA", img.size, (4, 8, 20, 255)), (0, 0),
              Image.eval(mask, lambda v: 255 - v).point(lambda v: v * 55 // 100))
    return img.convert("RGB").resize((W, H), Image.LANCZOS)


def png_bytes(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def self_test():
    a = png_bytes(render())
    b = png_bytes(render())
    assert a == b, "render is not deterministic"
    img = Image.open(io.BytesIO(a))
    img.verify()
    img = Image.open(io.BytesIO(a))
    assert img.format == "PNG", img.format
    assert img.width <= 1024 and img.height <= 1024, img.size
    assert len(a) <= 1024 * 1024, len(a)
    print("self-test OK: %dx%d, %d bytes, sha256 %s"
          % (img.width, img.height, len(a), hashlib.sha256(a).hexdigest()))


def main():
    if "--self-test" in sys.argv:
        self_test()
        return
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(png_bytes(render()))
    print("wrote", out)


if __name__ == "__main__":
    main()
