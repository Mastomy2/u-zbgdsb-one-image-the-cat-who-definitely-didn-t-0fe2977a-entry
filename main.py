#!/usr/bin/env python3
"""One image: an innocent cat beside a sofa it definitely never touched.

Drawn entirely with Pillow at 2x and downscaled, so edges stay clean at
thumbnail size. No text, no panels: the joke is the cat's face versus the
cat-shaped dent, claw tears, stuffing and fur all over the sofa.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

SS = 2
W = H = 1024
OUT = os.environ.get("ENTRY_OUT", "/output/entry.png")

INK = (74, 44, 34)
WALL_TOP = (250, 231, 199)
WALL_BOT = (243, 205, 160)
FLOOR = (176, 116, 72)
FLOOR_D = (150, 94, 56)
RUG = (196, 84, 72)
RUG_D = (168, 64, 56)
SOFA = (35, 116, 116)
SOFA_D = (24, 88, 92)
SOFA_L = (58, 143, 140)
CUSHION = (238, 166, 66)
CAT = (240, 140, 52)
CAT_D = (203, 102, 34)
CAT_L = (252, 176, 92)
CREAM = (255, 238, 214)
PINK = (244, 150, 150)
WHITE = (255, 252, 246)


def canvas():
    img = Image.new("RGBA", (W * SS, H * SS), WALL_TOP + (255,))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(H * SS):
        t = y / (H * SS)
        if y < 700 * SS:
            c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t / 0.68)
                      for i in range(3))
        else:
            c = FLOOR
        d.line([(0, y), (W * SS, y)], fill=c)
    return img, d


def S(v):
    return v * SS


def box(x0, y0, x1, y1):
    return [S(x0), S(y0), S(x1), S(y1)]


def ell(d, b, **kw):
    d.ellipse(box(*b), **kw)


def rrect(d, b, r, **kw):
    d.rounded_rectangle(box(*b), radius=S(r), **kw)


def poly(d, pts, **kw):
    d.polygon([(S(x), S(y)) for x, y in pts], **kw)


def line(d, pts, fill, width, joint="curve"):
    d.line([(S(x), S(y)) for x, y in pts], fill=fill, width=S(width), joint=joint)


def arc(d, b, a0, a1, fill, width):
    d.arc(box(*b), a0, a1, fill=fill, width=S(width))


def room(d):
    # floor planks + skirting
    for i, y in enumerate(range(724, 1024, 52)):
        line(d, [(0, y), (1024, y + 10)], FLOOR_D, 3)
    for x in range(60, 1024, 170):
        line(d, [(x, 706), (x - 46, 1024)], FLOOR_D, 3)
    d.rectangle(box(0, 688, 1024, 708), fill=(232, 196, 152))
    # rug
    ell(d, (70, 796, 972, 1006), fill=RUG)
    ell(d, (112, 820, 930, 982), fill=RUG_D)
    ell(d, (150, 842, 892, 962), fill=RUG)
    # crooked picture (no text): a tiny landscape, knocked askew
    pic = Image.new("RGBA", (S(230), S(180)), (0, 0, 0, 0))
    p = ImageDraw.Draw(pic)
    p.rounded_rectangle([0, 0, S(230), S(180)], radius=S(10), fill=(120, 76, 46))
    p.rectangle([S(16), S(16), S(214), S(164)], fill=(168, 216, 228))
    p.ellipse([S(150), S(30), S(196), S(76)], fill=(252, 205, 84))
    p.polygon([(S(16), S(164)), (S(96), S(76)), (S(160), S(164))], fill=(92, 150, 96))
    p.polygon([(S(96), S(164)), (S(166), S(94)), (S(214), S(164))], fill=(70, 128, 82))
    pic = pic.rotate(-7, expand=True, resample=Image.BICUBIC)
    return pic


def sofa(d):
    # shadow
    ell(d, (372, 806, 986, 884), fill=(120, 66, 44, 120))
    # back
    rrect(d, (408, 322, 962, 648), 56, fill=SOFA, outline=INK, width=S(6))
    rrect(d, (436, 348, 672, 612), 42, fill=SOFA_L)
    rrect(d, (684, 348, 934, 612), 42, fill=SOFA_L)
    # back cushion seams + buttons
    for cx in (554, 809):
        for cy in (440, 530):
            ell(d, (cx - 9, cy - 9, cx + 9, cy + 9), fill=SOFA_D)
    # seat cushions
    rrect(d, (424, 596, 676, 764), 40, fill=SOFA_L, outline=INK, width=S(5))
    rrect(d, (684, 596, 944, 764), 40, fill=SOFA_L, outline=INK, width=S(5))
    # base + legs
    rrect(d, (404, 736, 962, 832), 30, fill=SOFA_D, outline=INK, width=S(5))
    for x in (448, 900):
        poly(d, [(x, 828), (x + 34, 828), (x + 26, 878), (x + 6, 878)],
             fill=(104, 64, 40), outline=INK)
    # arms
    rrect(d, (368, 486, 492, 800), 52, fill=SOFA, outline=INK, width=S(6))
    rrect(d, (884, 486, 992, 800), 52, fill=SOFA, outline=INK, width=S(6))
    ell(d, (368, 462, 492, 548), fill=SOFA_L, outline=INK, width=S(5))
    ell(d, (884, 462, 992, 548), fill=SOFA_L, outline=INK, width=S(5))


def cat_dent(d):
    """The giveaway: a cat-shaped dent pressed into the right seat cushion."""
    layer = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    g = ImageDraw.Draw(layer)
    dark = (14, 62, 66, 215)
    # curled sleeping-cat silhouette: body, head, ears, tail
    g.ellipse(box(698, 614, 926, 744), fill=dark)
    g.ellipse(box(708, 584, 820, 700), fill=dark)
    g.polygon([(S(720), S(606)), (S(724), S(552)), (S(762), S(594))], fill=dark)
    g.polygon([(S(772), S(594)), (S(802), S(556)), (S(806), S(610))], fill=dark)
    g.arc(box(736, 632, 950, 758), 300, 130, fill=dark, width=S(28))
    # pale rim light along the top edge so the dent reads as pressed-in
    g.arc(box(702, 618, 922, 740), 195, 320, fill=(150, 220, 210, 130), width=S(6))
    layer = layer.filter(ImageFilter.GaussianBlur(S(5)))
    return layer


def claw_tears(d):
    """Four white claw slashes down the arm nearest the cat, stuffing out."""
    for i in range(4):
        x = 398 + i * 24
        pts = [(x, 560), (x + 12, 616), (x + 2, 668), (x + 14, 724)]
        line(d, pts, (250, 246, 232), 11)
        line(d, pts, (214, 196, 168), 4)
    # stuffing puffs bursting from the slashes and the seat seam
    rng = random.Random(7)
    for cx, cy, r in [(424, 612, 30), (452, 676, 24), (406, 712, 20),
                      (662, 646, 24), (640, 676, 16)]:
        for _ in range(7):
            ox, oy = rng.uniform(-r, r), rng.uniform(-r * 0.6, r * 0.6)
            rr = rng.uniform(10, 20)
            ell(d, (cx + ox - rr, cy + oy - rr * 0.8, cx + ox + rr, cy + oy + rr * 0.8),
                fill=WHITE, outline=(216, 200, 178), width=S(2))


def fur(d):
    """Orange fur tufts on the sofa, drifting in the air, all over the rug."""
    rng = random.Random(11)
    spots = [(520, 440), (610, 550), (760, 430), (880, 540), (560, 670),
             (470, 780), (640, 870), (520, 930), (930, 700), (452, 392)]
    for cx, cy in spots:
        # one soft tuft: three short curved strands fanning from a point
        for k in (-1, 0, 1):
            x0, y0 = cx + 7 * k, cy
            line(d, [(x0, y0), (x0 + 9 * k, y0 - 13)],
                 CAT_L if k else CAT, 4)


def toppled_cushion(img):
    """A mustard cushion face-down on the rug, paw print in the middle."""
    lay = Image.new("RGBA", (S(300), S(240)), (0, 0, 0, 0))
    g = ImageDraw.Draw(lay)
    g.rounded_rectangle([S(14), S(14), S(286), S(226)], radius=S(48),
                        fill=CUSHION + (255,), outline=INK + (255,), width=S(6))
    g.rounded_rectangle([S(44), S(44), S(256), S(196)], radius=S(36),
                        outline=(196, 124, 40, 255), width=S(5))
    # paw print pressed into it
    paw = (176, 104, 34, 220)
    g.ellipse([S(118), S(112), S(186), S(172)], fill=paw)
    for x, y in [(104, 84), (140, 66), (178, 68), (204, 92)]:
        g.ellipse([S(x), S(y), S(x + 30), S(y + 40)], fill=paw)
    # one claw tear with stuffing
    g.line([(S(56), S(170)), (S(96), S(196)), (S(84), S(214))],
           fill=(250, 246, 232, 255), width=S(10))
    lay = lay.rotate(14, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(lay, (S(618), S(756)))


def cat(d):
    # ground shadow
    ell(d, (86, 842, 396, 916), fill=(120, 66, 44, 110))
    # tail curled around the front: ink under-stroke, orange over it
    arc(d, (84, 700, 402, 904), 10, 170, INK, 50)
    arc(d, (84, 700, 402, 904), 10, 170, CAT, 40)
    # haunches + body, sitting primly upright
    ell(d, (104, 668, 384, 896), fill=CAT, outline=INK, width=S(6))
    ell(d, (138, 520, 352, 880), fill=CAT, outline=INK, width=S(6))
    # cream chest
    ell(d, (182, 560, 312, 838), fill=CREAM)
    # body stripes
    for y in (600, 656, 712):
        arc(d, (140, y - 44, 238, y + 44), 100, 210, CAT_D, 11)
        arc(d, (254, y - 44, 352, y + 44), -30, 80, CAT_D, 11)
    # front legs pressed together, paws neat
    rrect(d, (196, 690, 242, 872), 22, fill=CAT, outline=INK, width=S(5))
    rrect(d, (248, 690, 294, 872), 22, fill=CAT, outline=INK, width=S(5))
    ell(d, (188, 848, 248, 892), fill=CAT_L, outline=INK, width=S(5))
    ell(d, (242, 848, 302, 892), fill=CAT_L, outline=INK, width=S(5))
    for x in (208, 224, 262, 278):
        line(d, [(x, 862), (x, 882)], CAT_D, 4)
    # ears
    poly(d, [(140, 372), (128, 238), (226, 316)], fill=CAT, outline=INK)
    poly(d, [(350, 372), (362, 238), (264, 316)], fill=CAT, outline=INK)
    poly(d, [(156, 346), (150, 272), (204, 318)], fill=PINK)
    poly(d, [(334, 346), (340, 272), (286, 318)], fill=PINK)
    # head
    ell(d, (116, 300, 374, 566), fill=CAT, outline=INK, width=S(6))
    # forehead stripes
    for x in (212, 245, 278):
        line(d, [(x, 318), (x + (x - 245) // 4, 362)], CAT_D, 11)
    # cheeks + muzzle
    ell(d, (156, 440, 334, 556), fill=CREAM)
    ell(d, (138, 452, 196, 500), fill=(248, 170, 140, 160))
    ell(d, (294, 452, 352, 500), fill=(248, 170, 140, 160))
    # huge innocent eyes, pupils slid up and away from the sofa
    for cx in (196, 294):
        ell(d, (cx - 40, 392, cx + 40, 478), fill=WHITE, outline=INK, width=S(5))
        ell(d, (cx - 30, 398, cx + 18, 456), fill=(96, 168, 92))
        ell(d, (cx - 20, 406, cx + 6, 448), fill=(38, 30, 28))
        ell(d, (cx - 16, 410, cx - 2, 428), fill=WHITE)
        ell(d, (cx + 2, 436, cx + 12, 448), fill=WHITE)
    # raised brows: who, me?
    arc(d, (152, 352, 240, 404), 200, 330, CAT_D, 9)
    arc(d, (250, 352, 338, 404), 210, 340, CAT_D, 9)
    # nose + tiny o mouth
    poly(d, [(232, 478), (258, 478), (245, 494)], fill=(232, 110, 120), outline=INK)
    ell(d, (232, 502, 258, 530), fill=(146, 74, 66), outline=INK, width=S(4))
    ell(d, (238, 514, 252, 528), fill=PINK)
    # whiskers
    for dy, tilt in [(-8, -14), (6, 0), (20, 14)]:
        line(d, [(176, 486 + dy), (84, 478 + dy + tilt)], (120, 84, 64), 4)
        line(d, [(314, 486 + dy), (406, 478 + dy + tilt)], (120, 84, 64), 4)
    # a tilted halo, worn with total confidence
    arc(d, (168, 196, 322, 248), 0, 360, (252, 205, 84), 13)
    arc(d, (168, 196, 322, 248), 0, 360, (214, 164, 52), 4)
    # damning details: stuffing stuck to one paw, a feather on the head
    for cx, cy, r in [(292, 856, 17), (308, 842, 12), (276, 842, 11)]:
        ell(d, (cx - r, cy - r * 0.8, cx + r, cy + r * 0.8),
            fill=WHITE, outline=(216, 200, 178), width=S(2))
    for cx, cy, r in [(330, 306, 15), (346, 292, 11), (316, 292, 10)]:
        ell(d, (cx - r, cy - r * 0.8, cx + r, cy + r * 0.8),
            fill=WHITE, outline=(216, 200, 178), width=S(2))


def paw_prints(d):
    """Orange paw prints trailing from the sofa straight to the cat."""
    for cx, cy, s in [(560, 838, 1.0), (492, 878, 0.92), (428, 846, 0.85)]:
        ell(d, (cx - 17 * s, cy - 8 * s, cx + 17 * s, cy + 20 * s),
            fill=(214, 110, 44, 200))
        for dx, dy in [(-22, -16), (-8, -24), (8, -24), (22, -14)]:
            ell(d, (cx + dx * s - 7 * s, cy + dy * s - 9 * s,
                    cx + dx * s + 7 * s, cy + dy * s + 9 * s),
                fill=(214, 110, 44, 200))


def main():
    img, d = canvas()
    pic = room(d)
    img.alpha_composite(pic, (S(636), S(84)))
    sofa(d)
    img.alpha_composite(cat_dent(d))
    d = ImageDraw.Draw(img, "RGBA")
    claw_tears(d)
    fur(d)
    toppled_cushion(img)
    d = ImageDraw.Draw(img, "RGBA")
    paw_prints(d)
    cat(d)
    img = img.resize((W, H), Image.LANCZOS).convert("RGB")
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    img.save(OUT, "PNG", optimize=True)
    print(OUT, img.size, os.path.getsize(OUT))


if __name__ == "__main__":
    main()
