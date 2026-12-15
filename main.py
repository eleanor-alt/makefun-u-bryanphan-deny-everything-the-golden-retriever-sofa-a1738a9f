"""Draw an editorial cartoon: a golden retriever denying a burst sofa cushion.

Gate: /output/entry.png must be a whole PNG/JPEG, <= 1 MiB, 1024x1024.
Standard library only, deterministic: pixels are painted into an RGB
buffer and encoded as PNG with zlib/struct.
"""
import math
import os
import struct
import zlib

W = H = 1024

# Palette (limited, punchy)
CREAM = (247, 232, 195)
WALL = (250, 238, 205)
FLOOR = (196, 130, 84)
FLOOR_D = (172, 108, 66)
INK = (31, 42, 42)
TEAL = (42, 127, 127)
TEAL_D = (28, 96, 100)
TEAL_L = (84, 160, 156)
GOLD = (232, 168, 62)
GOLD_D = (201, 122, 36)
GOLD_L = (246, 196, 96)
CREAM_DOG = (255, 243, 214)
WHITE = (255, 255, 255)
FLUFF_SH = (214, 222, 226)
NOSE = (43, 33, 24)
PINK = (238, 138, 150)
RED = (205, 72, 58)

buf = bytearray(W * H * 3)


def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def fill_rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, x0), min(W - 1, x1)
    y0, y1 = max(0, y0), min(H - 1, y1)
    row = bytes(c) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if y < 0 or y >= H:
            continue
        t = (y - cy) / ry if ry else 0
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(max(0.0, 1 - t * t))
        fill_rect(int(cx - dx), y, int(cx + dx), y, c)


def ellipse_outline(cx, cy, rx, ry, c, thick=6):
    steps = max(60, int(2 * math.pi * max(rx, ry)))
    for s in range(steps + 1):
        a = 2 * math.pi * s / steps
        x = cx + rx * math.cos(a)
        y = cy + ry * math.sin(a)
        ellipse(x, y, thick / 2, thick / 2, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def polygon(pts, c):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    for y in range(max(0, min(ys)), min(H - 1, max(ys)) + 1):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            fill_rect(int(nodes[i]), y, int(nodes[i + 1]), y, c)


def line(x1, y1, x2, y2, c, thick=6):
    dist = max(abs(x2 - x1), abs(y2 - y1), 1)
    steps = int(dist * 2) + 1
    for s in range(steps + 1):
        x = x1 + (x2 - x1) * s / steps
        y = y1 + (y2 - y1) * s / steps
        ellipse(x, y, thick / 2, thick / 2, c)


def polyline(pts, c, thick=6):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], c, thick)


def rounded_rect(x0, y0, x1, y1, r, c):
    fill_rect(x0 + r, y0, x1 - r, y1, c)
    fill_rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def fluff(cx, cy, r, seed=0):
    """A puff of cushion stuffing: overlapping white lobes with soft shading."""
    lobes = [(0, 0, 1.0), (-0.55, 0.15, 0.62), (0.55, 0.12, 0.66),
             (-0.25, -0.38, 0.55), (0.28, -0.34, 0.58), (0.0, 0.38, 0.6)]
    for i, (dx, dy, s) in enumerate(lobes):
        rr = r * s
        circle(cx + dx * r, cy + dy * r + rr * 0.16, rr, FLUFF_SH)
    for dx, dy, s in lobes:
        circle(cx + dx * r, cy + dy * r, r * s, WHITE)
    # a couple of ink-ish crease arcs
    line(cx - r * 0.3, cy + r * 0.1, cx - r * 0.05, cy - r * 0.12, FLUFF_SH, 4)
    line(cx + r * 0.18, cy + r * 0.22, cx + r * 0.42, cy + r * 0.02, FLUFF_SH, 4)


# 5x7 pixel font for the speech bubble
FONT = {
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000"] * 7,
}


def draw_text(x, y, text, scale=6, c=INK):
    cx = x
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    fill_rect(cx + gx * scale, y + gy * scale,
                              cx + gx * scale + scale - 1, y + gy * scale + scale - 1, c)
        cx += 6 * scale
    return cx - x


def draw():
    # Room
    fill_rect(0, 0, W - 1, H - 1, WALL)
    fill_rect(0, 800, W - 1, H - 1, FLOOR)
    for x in range(0, W, 128):
        line(x, 800, x - 60, H - 1, FLOOR_D, 4)
    line(0, 800, W - 1, 800, FLOOR_D, 6)
    # a simple framed picture, knocked crooked (storytelling)
    polygon([(120, 120), (300, 100), (315, 235), (135, 255)], WHITE)
    polyline([(120, 120), (300, 100), (315, 235), (135, 255), (120, 120)], INK, 7)
    circle(215, 165, 26, GOLD_L)
    polygon([(150, 235), (215, 175), (280, 225)], TEAL_L)

    # Sofa
    rounded_rect(105, 350, 919, 760, 46, TEAL_D)          # outer shell / outline feel
    rounded_rect(120, 362, 904, 748, 40, TEAL)
    rounded_rect(120, 362, 904, 560, 40, TEAL_L)          # back
    # back cushions seams
    line(382, 375, 382, 545, TEAL_D, 7)
    line(642, 375, 642, 545, TEAL_D, 7)
    # arms
    rounded_rect(105, 470, 235, 760, 36, TEAL_D)
    rounded_rect(118, 482, 222, 748, 30, TEAL)
    rounded_rect(789, 470, 919, 760, 36, TEAL_D)
    rounded_rect(802, 482, 906, 748, 30, TEAL)
    # seat cushions: left + right intact
    rounded_rect(235, 585, 395, 725, 22, TEAL_L)
    polyline([(235, 585), (395, 585), (395, 725), (235, 725), (235, 585)], TEAL_D, 5)
    rounded_rect(629, 585, 789, 725, 22, TEAL_L)
    polyline([(629, 585), (789, 585), (789, 725), (629, 725), (629, 585)], TEAL_D, 5)
    # centre cushion: burst open — jagged torn hole
    burst = [(405, 590), (455, 620), (430, 660), (480, 640), (500, 690),
             (545, 645), (575, 685), (595, 630), (620, 600), (560, 585), (470, 580)]
    polygon(burst, (24, 60, 62))
    # torn fabric flaps
    polygon([(405, 590), (455, 620), (415, 640)], TEAL_D)
    polygon([(620, 600), (575, 640), (615, 655)], TEAL_D)
    polygon([(480, 640), (500, 690), (465, 675)], TEAL_D)

    # Fluff eruption behind/around dog
    for cx, cy, r in [(430, 600, 62), (600, 600, 66), (512, 640, 84),
                      (360, 660, 48), (665, 660, 50), (512, 700, 96)]:
        fluff(cx, cy, r)
    # fluff in the air
    for cx, cy, r in [(300, 430, 26), (725, 420, 30), (660, 300, 20),
                      (355, 300, 18), (770, 540, 22), (255, 545, 20)]:
        fluff(cx, cy, r)
    # fluff drift on the floor + paw-print trail
    for cx, cy, r in [(250, 850, 44), (420, 890, 56), (620, 875, 52),
                      (790, 845, 40), (512, 925, 62), (160, 915, 30), (880, 920, 32)]:
        fluff(cx, cy, r)

    # ---- Golden retriever, sitting proudly in the middle of the wreck ----
    # tail curling out to the right, fluff on its tip
    polyline([(620, 720), (720, 740), (790, 700)], GOLD_D, 34)
    polyline([(620, 720), (720, 740), (790, 700)], GOLD, 24)
    # haunches + body
    ellipse(405, 700, 86, 66, GOLD_D)
    ellipse(619, 700, 86, 66, GOLD_D)
    ellipse(512, 640, 128, 150, GOLD)
    ellipse(512, 655, 128, 150, GOLD)
    # chest (cream, proud) — narrower so the gold body reads as a dog, not an egg
    ellipse(512, 640, 54, 88, CREAM_DOG)
    polygon([(478, 560), (546, 560), (530, 610), (512, 585), (494, 610)], CREAM_DOG)
    # red collar with a tag: a retriever, and a flash of editorial colour
    polygon([(452, 505), (572, 505), (580, 532), (444, 532)], RED)
    circle(512, 545, 13, GOLD_L)
    circle(512, 545, 13, GOLD_L)
    ellipse_outline(512, 545, 13, 13, GOLD_D, 3)
    # front legs straight down, paws planted in fluff
    rounded_rect(448, 700, 492, 815, 18, GOLD)
    rounded_rect(532, 700, 576, 815, 18, GOLD)
    line(448, 720, 448, 800, GOLD_D, 5)
    line(576, 720, 576, 800, GOLD_D, 5)
    ellipse(470, 822, 34, 16, CREAM_DOG)
    ellipse(554, 822, 34, 16, CREAM_DOG)
    line(470, 815, 470, 830, GOLD_D, 4)
    line(554, 815, 554, 830, GOLD_D, 4)
    # raised left paw: the "stop — not me" denial gesture
    line(445, 610, 360, 520, GOLD, 40)
    ellipse(345, 500, 42, 50, GOLD)
    ellipse(345, 512, 26, 30, CREAM_DOG)
    for dx, dy in [(-24, -34), (-8, -42), (8, -42), (24, -34)]:
        circle(345 + dx, 500 + dy, 9, CREAM_DOG)
    # body outline accents: side strokes only (a full ring would cross the legs)
    polyline([(398, 560), (388, 650), (405, 730)], GOLD_D, 6)
    polyline([(626, 560), (636, 650), (619, 730)], GOLD_D, 6)
    # torn cushion flaps poking out either side of the dog: the burst stays visible
    polygon([(392, 600), (335, 640), (400, 665), (365, 700), (420, 700)], TEAL_D)
    polygon([(392, 600), (350, 635), (398, 652)], TEAL)
    polygon([(632, 600), (689, 640), (624, 665), (659, 700), (604, 700)], TEAL_D)
    polygon([(632, 600), (674, 635), (626, 652)], TEAL)
    fluff(360, 625, 30)
    fluff(664, 625, 30)
    # a ripped-off cushion corner on the floor, plus a paw-print trail in the fluff
    polygon([(150, 800), (235, 785), (210, 835), (165, 840)], TEAL)
    polyline([(150, 800), (235, 785), (210, 835), (165, 840), (150, 800)], TEAL_D, 5)
    for px, py in [(470, 880), (530, 910), (480, 945), (545, 970)]:
        ellipse(px, py, 13, 10, GOLD_D)
        for dx, dy in [(-14, -12), (-5, -16), (5, -16), (14, -12)]:
            circle(px + dx, py + dy, 5, GOLD_D)

    # ears (long, floppy, darker gold) behind head
    polygon([(425, 300), (375, 330), (380, 470), (430, 505), (455, 420)], GOLD_D)
    polygon([(599, 300), (649, 330), (644, 470), (594, 505), (569, 420)], GOLD_D)
    # head, chin up
    ellipse(512, 385, 118, 108, GOLD)
    ellipse(512, 360, 118, 92, GOLD_L)
    ellipse(512, 390, 112, 100, GOLD)
    # muzzle
    ellipse(512, 455, 64, 46, CREAM_DOG)
    ellipse(512, 432, 30, 20, NOSE)
    line(512, 450, 512, 468, NOSE, 5)
    # smug little smirk: flat on one side, curling up on the other
    polyline([(512, 468), (534, 480), (552, 472), (558, 460)], NOSE, 6)
    line(512, 468, 498, 475, NOSE, 5)
    # eyes: half-lidded, pupils slid sideways (looking away from the evidence)
    ellipse(462, 382, 24, 15, WHITE)
    ellipse(562, 382, 24, 15, WHITE)
    circle(450, 384, 9, NOSE)
    circle(550, 384, 9, NOSE)
    # heavy lids
    polygon([(436, 366), (488, 366), (488, 378), (436, 378)], GOLD_D)
    polygon([(536, 366), (588, 366), (588, 378), (536, 378)], GOLD_D)
    # one brow raised, one flat: defiance
    polyline([(436, 348), (462, 338), (490, 346)], GOLD_D, 8)
    line(536, 352, 588, 352, GOLD_D, 8)
    # fluff hat + a dab of fluff on the nose tip (caught, still denying)
    fluff(512, 272, 40)
    fluff(538, 420, 11)
    # more fluff tucked around the dog
    fluff(400, 770, 46)
    fluff(630, 775, 48)
    fluff(512, 805, 54)

    # Speech bubble: the denial, said out loud (sized so the text fits inside)
    polygon([(600, 300), (660, 245), (635, 315)], WHITE)
    polyline([(600, 300), (660, 245)], INK, 5)
    rounded_rect(625, 95, 990, 250, 34, INK)
    rounded_rect(633, 103, 982, 242, 28, WHITE)
    draw_text(700, 122, "I SAW", scale=6)
    draw_text(672, 178, "NOTHING.", scale=6)


def encode_png():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw.extend(buf[y * W * 3:(y + 1) * W * 3])

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def validate(png: bytes) -> None:
    assert png[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    assert len(png) <= 1_048_576, f"too big: {len(png)} bytes"
    w, h = struct.unpack(">II", png[16:24])
    assert (w, h) == (1024, 1024), f"bad size {w}x{h}"
    assert b"IDAT" in png and png.rstrip().endswith(b"IEND\xaeB`\x82"), "truncated PNG"
    # The gag must be present in the pixels: gold dog, teal sofa, white fluff.
    for colour in (GOLD, TEAL, WHITE, RED):
        assert bytes(colour) in bytes(buf), f"missing palette colour {colour}"


def main() -> None:
    draw()
    png = encode_png()
    validate(png)
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(png)
    print(f"wrote {len(png)} bytes to {out}")


if __name__ == "__main__":
    main()
