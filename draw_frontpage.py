#!/usr/bin/env python3
"""Draw an original, deterministic digest; Python/Pillow are build-time only."""

from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
SCALE = 3
SIDE = 1024
PAPER = "#f5f0e5"
INK = "#142733"
MUTED = "#475a63"
RULE = "#c5c6ba"
WHITE = "#fffdf6"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
FONT_FILES = {
    "bold": "DejaVuSans-Bold.ttf",
    "regular": "DejaVuSans.ttf",
    "serif": "DejaVuSerif-Bold.ttf",
}
REGIONS = {
    "NA": ("North America", "#2869a1"),
    "CC": ("C. America / Caribbean", "#477d88"),
    "SA": ("South America", "#a25537"),
    "WE": ("Western Europe", "#6650a0"),
    "EE": ("Eastern Europe", "#a74454"),
    "ME": ("Middle East", "#b65a2b"),
    "NF": ("North Africa", "#9a792a"),
    "AF": ("Sub-Saharan Africa", "#377852"),
    "SI": ("South Asia", "#a33f72"),
    "EA": ("East Asia", "#337e83"),
    "SE": ("Southeast Asia", "#687e28"),
    "OC": ("Oceania", "#326e90"),
    "GL": ("Global", "#566069"),
}
DATE_CHECK = (
    "Date check: 48 stories carried by dated digests of 6 Dec 2026 "
    "(cutoff ~05:30 UTC). Original reports were not opened; first-publication "
    "dates are as the digests report them, not independently verified. "
    "No source links or timestamps invented."
)


@lru_cache(maxsize=128)
def font(size, weight="regular"):
    return ImageFont.truetype(str(FONT_DIR / FONT_FILES[weight]), round(size * SCALE))


class Page:
    """Every glyph goes through text(), with audited, non-clipping bounds."""

    def __init__(self):
        self.image = Image.new("RGB", (SIDE * SCALE, SIDE * SCALE), PAPER)
        self.pen = ImageDraw.Draw(self.image)
        self.audit = []
        self.story_ids = []
        self.scene_names = []
        self.key_codes = []
        self.primitive_count = Counter()

    def rect(self, box, fill, outline=None, width=1):
        self.pen.rectangle(tuple(round(v * SCALE) for v in box), fill=fill,
                           outline=outline, width=max(1, round(width * SCALE)))

    def line(self, points, fill, width=1):
        self.pen.line([(round(x * SCALE), round(y * SCALE)) for x, y in points],
                      fill=fill, width=max(1, round(width * SCALE)), joint="curve")

    def polygon(self, points, fill):
        self.pen.polygon([(round(x * SCALE), round(y * SCALE)) for x, y in points], fill=fill)

    def ellipse(self, box, fill, outline=None, width=1):
        self.pen.ellipse(tuple(round(v * SCALE) for v in box), fill=fill,
                         outline=outline, width=max(1, round(width * SCALE)))

    def text(self, label, content, box, size=10, weight="regular", color=INK,
             lines=1, minimum=None, align="left"):
        assert content and "\ufffd" not in content and "\x00" not in content, label
        x, y, w, h = box
        assert 0 <= x < x + w <= SIDE and 0 <= y < y + h <= SIDE, (label, box)
        minimum = size if minimum is None else minimum
        selected = None
        for quarter in range(round(size * 4), round(minimum * 4) - 1, -1):
            chosen_size = quarter / 4
            face = font(chosen_size, weight)
            wrapped = []
            for paragraph in content.split("\n"):
                current = ""
                for word in paragraph.split():
                    proposed = f"{current} {word}".strip()
                    bounds = face.getbbox(proposed)
                    if bounds[2] - bounds[0] <= w * SCALE:
                        current = proposed
                    else:
                        if current:
                            wrapped.append(current)
                        current = word
                if current:
                    wrapped.append(current)
            bounds = [face.getbbox(part) for part in wrapped]
            step = round(chosen_size * SCALE * 1.18)
            height = max((i * step + b[3] - b[1] for i, b in enumerate(bounds)), default=0)
            widths = [b[2] - b[0] for b in bounds]
            if len(wrapped) <= lines and max(widths, default=0) <= w * SCALE and height <= h * SCALE:
                selected = (chosen_size, face, wrapped, bounds, step, widths)
                break
        assert selected, f"Text cannot fit: {label}: {content!r} in {box}"
        chosen_size, face, wrapped, bounds, step, widths = selected
        ink_boxes = []
        for i, (part, b, width) in enumerate(zip(wrapped, bounds, widths)):
            px = round(x * SCALE)
            if align == "right":
                px = round((x + w) * SCALE) - width
            elif align == "center":
                px = round((x + w / 2) * SCALE - width / 2)
            py = round(y * SCALE) + i * step
            self.pen.text((px - b[0], py - b[1]), part, font=face, fill=color)
            ink = [px / SCALE, py / SCALE, (px + width) / SCALE, (py + b[3] - b[1]) / SCALE]
            assert x - 0.34 <= ink[0] and ink[2] <= x + w + 0.34, label
            assert y - 0.34 <= ink[1] and ink[3] <= y + h + 0.34, label
            ink_boxes.append(ink)
        self.audit.append({"label": label, "text": content, "box": list(box),
                           "font": FONT_FILES[weight], "font_size": chosen_size,
                           "lines": wrapped, "ink_boxes": ink_boxes, "fits": True})


class Scene:
    """Scene coordinates are 0..100, with bold shapes and no imported art."""

    def __init__(self, page, box, name, sky):
        self.p = page
        self.x, self.y, self.w, self.h = box
        self.name = name
        page.rect((self.x, self.y, self.x + self.w, self.y + self.h), sky)
        page.scene_names.append(name)

    def point(self, x, y):
        assert 0 <= x <= 100 and 0 <= y <= 100, (self.name, x, y)
        return self.x + x * self.w / 100, self.y + y * self.h / 100

    def r(self, x1, y1, x2, y2, color):
        a, b = self.point(x1, y1), self.point(x2, y2)
        self.p.rect((*a, *b), color)
        self.p.primitive_count[self.name] += 1

    def e(self, x1, y1, x2, y2, color):
        a, b = self.point(x1, y1), self.point(x2, y2)
        self.p.ellipse((*a, *b), color)
        self.p.primitive_count[self.name] += 1

    def poly(self, points, color):
        self.p.polygon([self.point(*q) for q in points], color)
        self.p.primitive_count[self.name] += 1

    def l(self, points, color, width=1):
        self.p.line([self.point(*q) for q in points], color, width)
        self.p.primitive_count[self.name] += 1

    def label(self, text, box, size=7, color=WHITE):
        x, y, w, h = box
        px, py = self.point(x, y)
        self.p.text(f"scene.{self.name}.{text}", text, (px, py, w * self.w / 100, h * self.h / 100),
                    size=size, minimum=size - 1, weight="bold", color=color)

    def person(self, x, y, size=1, color=INK):
        self.e(x - 1.3 * size, y - 14 * size, x + 1.3 * size, y - 9 * size, color)
        self.r(x - 1.5 * size, y - 9 * size, x + 1.5 * size, y - 2 * size, color)
        self.l([(x - size, y - 2 * size), (x - 2 * size, y + 5 * size)], color, 1.4)
        self.l([(x + size, y - 2 * size), (x + 2 * size, y + 5 * size)], color, 1.4)

    def smoke(self, x, y, radius=5, color="#5b6568"):
        for dx, dy, multiplier in [(0, 0, 1), (-3, -7, 1.2), (3, -14, 1.5)]:
            r = radius * multiplier
            self.e(x + dx - r, max(0, y + dy - r), x + dx + r, y + dy + r, color)

    def fire(self, x, y, size=1):
        self.poly([(x - 5 * size, y), (x - 7 * size, y - 12 * size),
                   (x - 2 * size, y - 8 * size), (x, y - 28 * size),
                   (x + 4 * size, y - 10 * size), (x + 7 * size, y - 15 * size),
                   (x + 6 * size, y)], "#ed6437")
        self.poly([(x - 3 * size, y), (x, y - 17 * size), (x + 3 * size, y)], "#ffda73")

    def waves(self, start=65, color="#82c5c8"):
        for row in range(start, 98, 11):
            for col in range(4, 91, 18):
                self.l([(col, row), (col + 4, row + 2), (col + 9, row), (col + 13, row + 2)], color, 0.75)


def hormuz(s):
    s.r(0, 58, 100, 100, "#216c84")
    s.poly([(0, 18), (11, 25), (21, 44), (35, 51), (26, 59), (0, 64)], "#c6a983")
    s.poly([(100, 28), (83, 41), (75, 55), (81, 64), (100, 61)], "#c6a983")
    s.waves(68)
    for i in range(12):
        s.e(12 + i * 1.1, 10 + i * 1.1, 19 + i * 1.1, 17 + i * 1.1, "#647984")
    s.poly([(23, 19), (31, 23), (43, 33), (58, 46), (64, 53), (55, 50),
            (39, 40), (29, 32), (20, 29)], "#183b50")
    s.poly([(36, 29), (37, 4), (44, 35)], "#244e62")
    s.poly([(40, 38), (35, 67), (48, 43)], "#244e62")
    s.poly([(25, 25), (21, 8), (32, 27)], "#244e62")
    s.poly([(46, 36), (53, 42), (52, 45), (45, 40)], "#a0d4dc")
    s.fire(22, 33, 0.65)
    s.l([(31, 31), (52, 46)], "#d3e2d9", 0.7)
    for x, y in ((6, 44), (11, 46), (16, 48), (89, 50), (94, 48)):
        s.l([(x, y), (x + 3, y + 1)], "#e3cfaa", 0.7)
    s.e(67, 23, 75, 35, "#fff6d5")
    s.l([(67, 30), (71, 44), (75, 30)], "#f9e4bc", 0.8)
    s.person(71, 51, 0.47, "#ffb64f")
    s.poly([(56, 80), (82, 80), (78, 91), (61, 91)], "#eee7c9")
    s.r(65, 72, 75, 81, "#102e40")
    s.l([(70, 72), (70, 59)], WHITE, 1.2)
    s.e(68, 59, 72, 63, "#ffb64f")
    s.l([(47, 85), (55, 85)], "#c6f3ed", 1.2)
    s.l([(41, 91), (55, 91)], "#c6f3ed", 1.2)
    s.e(82, 71, 84, 76, "#ffc35b")
    s.l([(78, 82), (83, 77)], "#ffd46b", 1)
    s.label("STRAIT OF HORMUZ", (3, 79, 35, 12), 8)
    s.label("DRONE RESCUE", (60, 93, 35, 7), 6.8)


def mine(s):
    s.poly([(0, 57), (20, 18), (39, 56), (69, 25), (100, 58), (100, 100), (0, 100)], "#a38467")
    s.poly([(15, 66), (29, 57), (45, 66), (34, 74)], "#d9b784")
    for y in (72, 80, 88):
        s.l([(8, y), (35, y + 6), (56, y - 6), (79, y - 3)], "#664f3f", 1)
    for x in (39, 56, 73):
        s.r(x, 56, x + 14, 75, "#e4d5b2")
        s.r(x + 3, 62, x + 6, 69, "#4e5c61")
    s.poly([(22, 47), (45, 18), (53, 48)], "#d2bd75")
    s.poly([(91, 48), (62, 20), (59, 48)], "#d2bd75")
    for x in (23, 91):
        s.l([(x, 37), (x, 85)], "#1c2c36", 2)
        s.r(x - 3, 39, x + 3, 48, "#263d47")
    for x in (27, 32, 87):
        s.person(x, 86, 0.7)
    s.fire(60, 64, 0.8)
    s.smoke(60, 37, 4)
    s.l([(6, 92), (95, 92)], "#201f22", 1.2)


def tunnel(s):
    s.r(0, 0, 100, 100, "#a9ada5")
    s.e(7, 2, 95, 100, "#555f62")
    s.e(13, 12, 89, 100, "#132a35")
    s.poly([(32, 100), (45, 52), (62, 52), (80, 100)], "#657276")
    s.l([(56, 62), (57, 73)], "#eee6bf", 1.5)
    s.l([(60, 86), (61, 98)], "#eee6bf", 1.5)
    s.r(27, 52, 60, 82, "#f0a65d")
    s.r(59, 64, 73, 83, "#d6d2ba")
    s.r(63, 67, 71, 74, "#173443")
    for x in (33, 56, 68):
        s.e(x - 3, 77, x + 3, 89, "#0a1c27")
    s.smoke(50, 34, 7, "#828078")
    s.smoke(65, 35, 5, "#5c6263")
    s.fire(49, 86, 1.5)
    s.fire(38, 80, 0.65)
    s.l([(0, 94), (22, 94)], "#f5e7aa", 2)
    s.l([(82, 94), (100, 94)], "#f5e7aa", 2)


def prison(s):
    s.r(0, 33, 100, 100, "#bbb8aa")
    s.r(0, 18, 100, 55, "#858f8c")
    for x in range(5, 100, 9):
        s.l([(x, 18), (x, 58)], "#536266", 0.8)
    s.l([(0, 22), (100, 22)], "#d6d8c7", 1)
    s.r(85, 10, 95, 51, "#52656d")
    s.r(82, 5, 98, 16, "#e5d9b5")
    for x in (17, 28, 39, 50):
        s.person(x, 80, 1.3)
        s.l([(x + 1, 69), (x + 15, 66)], INK, 1.8)
    s.person(79, 75, 1.3, "#443d37")
    s.l([(68, 50), (68, 92)], "#77786d", 1.3)
    s.l([(89, 50), (89, 92)], "#77786d", 1.3)


def tents(s):
    s.r(0, 54, 100, 100, "#538e9a")
    for x, y in ((6, 51), (37, 42), (66, 56)):
        s.poly([(x, y + 28), (x + 15, y - 7), (x + 30, y + 28)], "#e0caa0")
        s.poly([(x + 15, y - 7), (x + 15, y + 28), (x + 27, y + 28)], "#ae966f")
        s.poly([(x + 10, y + 28), (x + 15, y + 10), (x + 19, y + 28)], "#334d58")
    for x in range(6, 100, 8):
        s.l([(x, 6), (x - 5, 32)], "#bcced0", 0.9)
    s.waves(82, "#a5d0c9")
    s.person(58, 80, 0.9, "#243a47")


def memorial(s):
    s.r(0, 56, 100, 100, "#969f91")
    s.poly([(0, 58), (17, 41), (37, 61), (58, 45), (84, 54), (100, 47), (100, 67)], "#6b7b71")
    for x, y, scale in ((11, 74, 0.7), (28, 83, 0.9), (49, 72, 0.7), (68, 92, 1.1), (88, 76, 0.8)):
        s.l([(x, y - 24 * scale), (x, y + 5 * scale)], "#eee8d5", 2)
        s.l([(x - 5 * scale, y - 16 * scale), (x + 5 * scale, y - 16 * scale)], "#eee8d5", 2)
    s.smoke(77, 36, 5)
    s.r(4, 29, 21, 34, "#4a81a4")
    s.r(4, 34, 21, 39, "#eac35f")
    s.l([(4, 28), (4, 57)], INK, 0.8)


def protest(s):
    for x in range(0, 100, 13):
        s.r(x, 12 + (x % 4) * 5, min(100, x + 10), 64, "#64767c")
        s.r(x + 3, 37, min(100, x + 6), 44, "#c5c5ab")
    s.r(0, 66, 100, 100, "#85867b")
    s.smoke(69, 46, 8, "#bdad91")
    s.smoke(84, 43, 6, "#a19885")
    for x in range(5, 62, 7):
        s.person(x, 83 - x % 3, 0.95, "#263b43")
        s.l([(x, 69), (x + 4, 56)], "#263b43", 1.1)
    s.l([(18, 70), (18, 23)], INK, 1)
    s.r(18, 24, 37, 42, "#eadbc0")
    s.r(18, 24, 37, 28, "#bc4b44")
    s.r(18, 38, 37, 42, "#bc4b44")
    s.poly([(27, 28), (23, 37), (32, 37)], "#47744c")
    for x in (77, 85, 93):
        s.person(x, 85, 1.2, "#16333f")
        s.r(x - 2, 69, x + 3, 87, "#344f5b")


def satellite(s):
    for x, y in ((12, 18), (33, 12), (62, 16), (86, 30), (6, 50), (94, 9)):
        s.e(x, y, x + 0.7, y + 2, WHITE)
    s.e(8, 62, 98, 100, "#4d9eb0")
    s.poly([(25, 73), (42, 65), (54, 72), (63, 69), (79, 87), (56, 93), (44, 80)], "#a3b17f")
    s.r(14, 29, 33, 46, "#3685b1")
    s.r(48, 29, 67, 46, "#3685b1")
    for x in (20, 27, 54, 61):
        s.l([(x, 29), (x, 46)], "#80bbd4", 0.6)
    s.r(35, 30, 46, 46, "#e3d4a2")
    s.l([(40, 30), (43, 17)], "#e6dab8", 1)
    s.l([(47, 40), (80, 53)], "#ffcc6b", 1.3)
    s.poly([(77, 51), (88, 44), (85, 56), (80, 61)], "#f3ede1")
    s.l([(76, 59), (69, 66)], "#f5a657", 1.2)


def fab(s):
    s.r(0, 76, 100, 100, "#ccad82")
    for x in (22, 74):
        s.l([(x, 10), (x, 79)], "#d58b34", 1.7)
        s.l([(x - 18, 16), (min(99, x + 25), 16), (x, 6), (x - 18, 16)], "#c38234", 1.4)
        s.l([(x + 19, 17), (x + 19, 47)], "#4d6067", 0.7)
    s.r(15, 48, 85, 86, "#d7ddd4")
    s.poly([(15, 48), (33, 36), (95, 36), (85, 48)], "#a9b9b9")
    for x in range(23, 82, 12):
        s.r(x, 58, x + 7, 67, "#52838e")
    for x in (52, 60, 68):
        s.r(x, 26, x + 4, 37, "#8a9c9e")
    for x in (9, 92):
        s.person(x, 90, 0.7)
    s.label("TSMC", (29, 74, 31, 19), 9, INK)


def marbles(s):
    s.r(0, 62, 100, 100, "#c2a87d")
    for x, color in ((38, "#c86c4c"), (58, "#5383a8"), (78, "#5a986a")):
        s.r(x, 51, x + 15, 89, color)
        s.e(x, 46, x + 15, 59, "#eee0b4")
        s.r(x + 5, 50, x + 11, 53, INK)
    s.person(22, 75, 2.25, "#493c36")
    s.l([(25, 52), (37, 42), (45, 44)], "#493c36", 2.5)
    s.e(44, 40, 47, 47, "#fff5bf")
    s.l([(45.5, 48), (45.5, 50)], "#fff5bf", 1)
    s.person(9, 79, 1.1, "#55644d")
    s.r(76, 9, 95, 13, "#b54d4c")
    s.r(76, 13, 95, 17, "#e5e3ca")
    s.r(76, 17, 95, 21, "#3d7498")
    s.r(76, 21, 95, 25, "#e5e3ca")
    s.r(76, 25, 95, 29, "#4f7c4e")


def chip(s):
    s.r(10, 23, 47, 83, "#387858")
    s.r(16, 32, 41, 73, "#183f38")
    for x in (14, 22, 30, 38, 44):
        s.l([(x, 16), (x, 23)], "#96b782", 1.2)
        s.l([(x, 83), (x, 93)], "#96b782", 1.2)
    for y in (32, 45, 58, 71):
        s.l([(4, y), (10, y)], "#96b782", 1.1)
        s.l([(47, y), (53, y)], "#96b782", 1.1)
    s.r(64, 18, 93, 83, "#e7e2cd")
    for y in (29, 38, 47):
        s.l([(69, y), (87, y)], "#9ea89c", 0.7)
    s.l([(57, 29), (67, 46), (75, 40), (89, 70)], "#d06849", 2.3)
    s.poly([(83, 66), (91, 75), (92, 58)], "#d06849")
    s.label("10-Q", (64, 83, 32, 16), 7, INK)


def plant(s):
    s.r(0, 72, 100, 100, "#566767")
    s.r(13, 51, 86, 85, "#b5b9aa")
    for x, y in ((22, 22), (42, 31), (76, 17)):
        s.r(x, y, x + 7, 65, "#b3b7a6")
        s.r(x, y + 5, x + 7, y + 10, "#ac5c4d")
    for x in range(20, 85, 13):
        s.r(x, 63, x + 6, 72, "#3b535a")
    s.smoke(59, 35, 7, "#49595d")
    s.fire(59, 80, 1.6)
    s.poly([(9, 20), (17, 25), (30, 17), (21, 29), (17, 29), (13, 35)], "#e3e3d2")
    s.l([(4, 30), (13, 28)], "#e5c678", 0.8)
    s.poly([(85, 35), (94, 39), (99, 33), (95, 43), (92, 45)], "#e3e3d2")


def bank(s):
    s.r(0, 80, 100, 100, "#b8b9a5")
    s.poly([(9, 39), (37, 13), (66, 39)], "#d2be91")
    s.r(12, 39, 64, 45, "#ebddba")
    for x in (17, 31, 45, 57):
        s.r(x, 45, x + 5, 78, "#e4d5b0")
    s.r(10, 79, 67, 86, "#e9d9b2")
    s.l([(70, 79), (78, 60), (85, 61), (92, 26)], "#ae4771", 3)
    s.poly([(85, 31), (94, 17), (98, 39)], "#ae4771")
    s.label("RBI", (25, 30, 30, 17), 8, INK)
    s.label("6%", (70, 81, 26, 16), 9, "#70274b")


def shark(s):
    s.r(0, 34, 100, 100, "#337a91")
    s.poly([(0, 35), (20, 31), (44, 35), (67, 30), (100, 36), (100, 43), (0, 43)], "#a7d5ce")
    s.poly([(51, 75), (67, 37), (70, 74), (81, 83)], "#153b4d")
    s.e(18, 50, 34, 91, "#f3cb77")
    s.l([(23, 60), (30, 82)], "#d5754b", 2)
    s.waves(78, "#c1e1d4")
    s.poly([(80, 34), (91, 16), (100, 24), (100, 39)], "#9aa37e")
    s.l([(7, 40), (28, 42), (45, 39)], "#e7eee0", 0.8)


def mi6(s):
    s.r(0, 79, 100, 100, "#4d7c88")
    s.r(13, 42, 81, 78, "#9bab98")
    s.r(25, 29, 69, 77, "#c1c6a9")
    s.r(38, 17, 57, 78, "#92a68f")
    for x in range(18, 80, 9):
        s.r(x, 49, x + 4, 55, "#3b6268")
        s.r(x, 64, x + 4, 70, "#3b6268")
    for x, y in ((76, 12), (88, 25), (95, 47)):
        s.e(x - 2, y - 4, x + 2, y + 4, "#ecc972")
    s.l([(76, 12), (66, 12), (66, 24), (59, 24)], "#efd282", 1)
    s.l([(88, 25), (78, 25), (78, 38), (69, 38)], "#efd282", 1)
    s.l([(95, 47), (88, 47), (88, 63)], "#efd282", 1)
    s.label("MI6", (35, 82, 34, 15), 8)


def convoy(s):
    s.r(0, 68, 100, 100, "#777c77")
    for x in range(0, 100, 17):
        s.r(x, 18, min(100, x + 12), 57, "#b1a68f")
    for x, y in ((17, 71), (52, 77), (77, 66)):
        s.r(x, y - 15, x + 20, y + 3, "#e1dfcc")
        s.poly([(x + 3, y - 15), (x + 6, y - 25), (x + 14, y - 25), (x + 19, y - 15)], "#1c4a60")
        s.e(x + 2, y - 1, x + 7, y + 9, "#1d303b")
        s.e(x + 14, y - 1, x + 19, y + 9, "#1d303b")
    for x in (5, 13, 34, 44, 67, 92):
        s.person(x, 50, 0.95, "#403d38")
        s.l([(x + 1, 38), (x + 4, 28)], "#403d38", 1)
    for x, y in ((26, 31), (45, 47), (73, 31), (85, 43)):
        s.e(x, y, x + 2, y + 4, "#2e3740")
        s.l([(x - 4, y - 7), (x - 1, y - 2)], "#d5c7a5", 0.7)


DRAW_SCENES = {
    "hormuz": (hormuz, "#b8d3d4"), "mine": (mine, "#273d4e"),
    "tunnel": (tunnel, "#939b99"), "prison": (prison, "#d9d7c9"),
    "tents": (tents, "#536976"), "memorial": (memorial, "#b3c1bc"),
    "protest": (protest, "#bac5bf"), "satellite": (satellite, "#122c43"),
    "fab": (fab, "#a7ced2"), "marbles": (marbles, "#e8d9b2"),
    "chip": (chip, "#b9cec0"), "plant": (plant, "#91aaa9"),
    "bank": (bank, "#ccd5c0"), "shark": (shark, "#b6d7d2"),
    "mi6": (mi6, "#294b5b"), "convoy": (convoy, "#d4c4a4"),
}


def story_badge(page, story, x, y):
    color = REGIONS[story["region"]][1]
    page.rect((x, y, x + 43, y + 14), INK)
    page.text(f"story.{story['id']}.id", f"{story['id']:02}", (x + 3, y + 2, 14, 10),
              9, "bold", WHITE)
    page.rect((x + 19, y, x + 43, y + 14), color)
    page.text(f"story.{story['id']}.region", story["region"], (x + 22, y + 3, 18, 9),
              8, "bold", WHITE)
    page.story_ids.append(story["id"])


def lead_panel(page, story, x, y, w, h, hero=False, top=False):
    page.rect((x, y, x + w, y + h), WHITE)
    scene_h = 112 if hero else (96 if top else 47)
    painter, sky = DRAW_SCENES[story["scene"]]
    scene = Scene(page, (x, y, w, scene_h), story["scene"], sky)
    painter(scene)
    story_badge(page, story, x + 5, y + 5)
    tx, tw = x + 6, w - 12
    if hero:
        page.text("story.1.title", story["title"], (tx, y + 117, tw, 26),
                  size=23, minimum=21, weight="bold")
        page.text("story.1.deck", story["deck"], (tx, y + 147, tw, 17),
                  size=12, minimum=11)
        page.text("story.1.source", story["source"], (tx, y + 169, tw, 11),
                  size=8.8, color=MUTED)
    elif top:
        page.text(f"story.{story['id']}.title", story["title"], (tx, y + 102, tw, 39),
                  size=16, minimum=14.5, weight="bold", lines=2)
        page.text(f"story.{story['id']}.deck", story["deck"], (tx, y + 145, tw, 23),
                  size=9.5, minimum=8.5, lines=2)
        page.text(f"story.{story['id']}.source", story["source"], (tx, y + 173, tw, 10),
                  size=8, minimum=7, color=MUTED)
    else:
        page.text(f"story.{story['id']}.title", story["title"], (tx, y + 52, tw, 27),
                  size=12.2, minimum=11.5, weight="bold", lines=2)
        page.text(f"story.{story['id']}.deck", story["deck"], (tx, y + 82, tw, 20),
                  size=8.3, minimum=7.5, lines=2)
        page.text(f"story.{story['id']}.source", story["source"], (tx, y + 105, tw, 10),
                  size=7.4, minimum=7, color=MUTED)
    page.line([(x, y + h), (x + w, y + h)], REGIONS[story["region"]][1], 2)


def brief_panel(page, story, x, y, w):
    code = story["region"]
    page.text(f"story.{story['id']}.id", f"{story['id']:02}", (x, y + 1, 15, 11), 9.5, "bold")
    page.story_ids.append(story["id"])
    page.rect((x + 17, y, x + 33, y + 10), REGIONS[code][1])
    page.text(f"story.{story['id']}.region", code, (x + 18, y + 2, 14, 7),
              size=6.5, weight="bold", color=WHITE, align="center")
    page.text(f"story.{story['id']}.title", story["title"], (x + 37, y, w - 38, 11),
              size=9.5, minimum=8.5, weight="bold")
    page.text(f"story.{story['id']}.deck_source", f"{story['deck']} • {story['source']}",
              (x + 1, y + 12, w - 2, 9), size=7.2, minimum=6.4, color=MUTED)
    page.line([(x, y + 21.3), (x + w, y + 21.3)], RULE, 0.4)


def map_and_key(page, counts):
    page.rect((14, 889, 1010, 954), "#e7e8dc")
    page.text("map.title", "13 REGIONS · SCHEMATIC WORLD", (22, 894, 274, 11),
              size=9, weight="bold")
    continents = [
        [(30, 916), (44, 907), (83, 908), (101, 916), (89, 929), (70, 928), (60, 937), (49, 926)],
        [(83, 934), (100, 940), (103, 946), (93, 951), (86, 943)],
        [(156, 909), (181, 909), (190, 916), (213, 909), (270, 915), (263, 930), (234, 929), (215, 937), (194, 925), (177, 925)],
        [(164, 927), (186, 928), (194, 941), (182, 950), (171, 945)],
        [(246, 940), (267, 938), (276, 949), (252, 951)],
    ]
    for shape in continents:
        page.polygon(shape, "#b4c1b6")
    anchors = {"NA": (59, 915), "CC": (74, 931), "SA": (92, 940), "WE": (162, 916),
               "EE": (184, 914), "ME": (192, 929), "NF": (165, 929), "AF": (177, 941),
               "SI": (218, 932), "EA": (245, 917), "SE": (239, 936), "OC": (263, 944)}
    for code, (x, y) in anchors.items():
        page.ellipse((x - 2, y - 2, x + 2, y + 2), REGIONS[code][1])
    page.text("map.note", "Coverage dots; totals in key.", (22, 944, 137, 7),
              size=6.5, color=MUTED)
    for i, (code, (name, color)) in enumerate(REGIONS.items()):
        row, col = divmod(i, 7)
        x, y = 312 + col * 98, 899 + row * 26
        page.rect((x, y, x + 21, y + 12), color)
        page.text(f"key.{code}.code", code, (x + 1, y + 2, 19, 9),
                  size=7.8, weight="bold", color=WHITE, align="center")
        page.text(f"key.{code}.count", str(counts[code]), (x + 25, y + 1, 35, 11),
                  size=9.5, weight="bold")
        page.text(f"key.{code}.name", name, (x, y + 14, 94, 11),
                  size=7.5, minimum=6.5)
        page.key_codes.append(code)


def build():
    stories = json.loads((ROOT / "stories.json").read_text())
    assert [story["id"] for story in stories] == list(range(1, 49))
    assert Counter(story["kind"] for story in stories) == {"lead": 16, "brief": 32}
    assert all(story["first_report_date"] == "2026-12-06" for story in stories)
    assert all(story["headline"] and story["source"] for story in stories)
    counts = Counter(story["region"] for story in stories)
    assert counts == {"NA": 11, "ME": 7, "EE": 6, "WE": 6, "SI": 6, "EA": 2,
                      "OC": 3, "SE": 2, "AF": 1, "SA": 1, "CC": 1, "NF": 1, "GL": 1}
    page = Page()
    page.text("masthead", "THE WORLD IN ONE DAY", (14, 10, 610, 23), 20, "bold")
    page.text("edition", "DIGEST EDITION  /  ~05:30 UTC CUTOFF", (620, 13, 390, 14),
              10.5, "bold", MUTED, align="right")
    page.text("date", "Sunday 6 December 2026", (12, 35, 1000, 48),
              size=45, minimum=43, weight="serif")
    page.text("counts", "48 dated stories · 13 regions · 16 drawn scenes", (14, 87, 630, 16),
              size=14, weight="bold")
    page.text("disclosure.short", "DIGEST CLAIMS · ORIGINALS NOT INDEPENDENTLY VERIFIED",
              (643, 90, 367, 11), size=8.5, minimum=8, weight="bold", color="#9b4f34", align="right")
    page.line([(14, 107), (1010, 107)], INK, 2)
    lead_panel(page, stories[0], 14, 114, 495, 188, hero=True)
    lead_panel(page, stories[1], 515, 114, 244.5, 188, top=True)
    lead_panel(page, stories[2], 765.5, 114, 244.5, 188, top=True)
    for i in range(8):
        row, col = divmod(i, 4)
        lead_panel(page, stories[3 + i], 14 + col * 250.5, 309 + row * 123, 244.5, 117)
    for i in range(5):
        lead_panel(page, stories[11 + i], 14 + i * 200.4, 555, 194.4, 121)
    page.rect((14, 685, 1010, 704), INK)
    page.text("briefs.heading", "32 MORE REPORTS  /  POLITICS · ECONOMY · CLIMATE · CULTURE", (21, 690, 800, 12),
              size=10, weight="bold", color=WHITE)
    for i, story in enumerate(stories[16:]):
        col, row = divmod(i, 8)
        brief_panel(page, story, 14 + col * 250.5, 711 + row * 21.6, 244.5)
    map_and_key(page, counts)
    page.rect((14, 962, 1010, 982), INK)
    page.text("utc.label", "UTC READING SLOTS", (21, 968, 158, 10), 9, "bold", WHITE)
    for i, slot in enumerate(("00", "04", "08", "12", "16", "20")):
        page.text(f"utc.{slot}", slot, (187 + i * 66, 966, 53, 13), 12, "bold", "#f0ce88", align="center")
    page.text("utc.note", "Reading slots only — no event-time claims", (591, 968, 410, 10),
              size=9, color=WHITE, align="right")
    page.text("date_check", DATE_CHECK, (14, 990, 996, 27),
              size=8.7, minimum=8.3, lines=3, color=MUTED)
    assert page.story_ids == list(range(1, 49)), page.story_ids
    assert len(page.scene_names) == 16 and set(page.scene_names) == set(DRAW_SCENES)
    assert page.scene_names[0] == "hormuz"
    assert set(page.key_codes) == set(REGIONS)
    assert Counter(item["label"] for item in page.audit).most_common(1)[0][1] == 1
    for story in stories:
        id_label = f"story.{story['id']}.id"
        assert sum(item["label"] == id_label for item in page.audit) == 1
        assert any(story["source"] in item["text"] for item in page.audit
                   if item["label"].startswith(f"story.{story['id']}."))
    image = page.image.resize((SIDE, SIDE), Image.Resampling.LANCZOS)
    image.save(ROOT / "entry.png", optimize=True, compress_level=9)
    image.resize((300, 300), Image.Resampling.LANCZOS).save(ROOT / "preview-300.png", optimize=True)
    data = (ROOT / "entry.png").read_bytes()
    assert len(data) <= 1048576, len(data)
    with Image.open(ROOT / "entry.png") as decoded:
        assert decoded.format == "PNG" and decoded.size == (1024, 1024)
        decoded.verify()
    with Image.open(ROOT / "entry.png") as decoded:
        decoded.load()
        assert decoded.mode == "RGB"
    result = {
        "format": "news-image-text-audit/1", "render_scale": SCALE,
        "image": {"width": SIDE, "height": SIDE, "bytes": len(data), "sha256": sha256(data).hexdigest()},
        "stories": len(stories), "leads": 16, "briefs": 32, "regions": dict(counts),
        "first_report_dates": sorted({story["first_report_date"] for story in stories}),
        "date_basis": "User-supplied dated digest claims; original reports not opened or independently verified",
        "story_id_occurrences": dict(Counter(page.story_ids)), "region_keys": page.key_codes,
        "scene_order": page.scene_names, "scene_primitive_counts": dict(page.primitive_count),
        "text_box_count": len(page.audit), "overflow_count": 0, "clipping_count": 0,
        "smallest_font_px_at_1024": min(item["font_size"] for item in page.audit),
        "boxes": page.audit,
    }
    (ROOT / "text-audit.json").write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "boxes"}, indent=2))


if __name__ == "__main__":
    build()
