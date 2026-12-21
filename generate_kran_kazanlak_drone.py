import math
import random
import struct
import zlib
from pathlib import Path

WIDTH = 3840
HEIGHT = 2160
OUTPUT = Path(__file__).with_name("kran_kazanlak_drone_120m_4k_16x9.png")
rng = random.Random(120)
pixels = bytearray(WIDTH * HEIGHT * 3)


def color(value):
    value = value.lstrip("#")
    return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))


def mix(first, second, amount):
    return tuple(round(a + (b - a) * amount) for a, b in zip(first, second))


def fill_row(y, fill, start=0, end=WIDTH):
    if not 0 <= y < HEIGHT or end <= start:
        return
    start = max(0, start)
    end = min(WIDTH, end)
    offset = (y * WIDTH + start) * 3
    pixels[offset:offset + (end - start) * 3] = bytes(fill) * (end - start)


def rectangle(x0, y0, x1, y1, fill):
    for y in range(max(0, int(y0)), min(HEIGHT, int(y1))):
        fill_row(y, fill, int(x0), int(x1))


def polygon(points, fill):
    min_y = max(0, math.floor(min(point[1] for point in points)))
    max_y = min(HEIGHT - 1, math.ceil(max(point[1] for point in points)))
    for y in range(min_y, max_y + 1):
        scan_y = y + 0.5
        intersections = []
        for index, (x1, y1) in enumerate(points):
            x2, y2 = points[(index + 1) % len(points)]
            if (y1 <= scan_y < y2) or (y2 <= scan_y < y1):
                intersections.append(x1 + (scan_y - y1) * (x2 - x1) / (y2 - y1))
        intersections.sort()
        for index in range(0, len(intersections) - 1, 2):
            fill_row(y, fill, math.ceil(intersections[index]), math.ceil(intersections[index + 1]))


def ellipse(cx, cy, rx, ry, fill):
    for y in range(max(0, int(cy - ry)), min(HEIGHT, int(cy + ry) + 1)):
        dy = (y + 0.5 - cy) / ry
        if abs(dy) <= 1:
            dx = rx * math.sqrt(1 - dy * dy)
            fill_row(y, fill, math.floor(cx - dx), math.ceil(cx + dx))


def line(points, width, fill):
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        dx = x2 - x1
        dy = y2 - y1
        length = math.hypot(dx, dy) or 1
        offset_x = -dy / length * width / 2
        offset_y = dx / length * width / 2
        polygon([
            (x1 + offset_x, y1 + offset_y),
            (x2 + offset_x, y2 + offset_y),
            (x2 - offset_x, y2 - offset_y),
            (x1 - offset_x, y1 - offset_y),
        ], fill)
        ellipse(x1, y1, width / 2, width / 2, fill)
    ellipse(points[-1][0], points[-1][1], width / 2, width / 2, fill)


def ridge(base_y, amplitude, fill):
    points = [(-200, HEIGHT)]
    x = -200
    while x < WIDTH + 200:
        points.append((x, base_y - rng.randint(0, amplitude)))
        x += rng.randint(180, 360)
    points.extend([(WIDTH + 200, base_y), (WIDTH + 200, HEIGHT)])
    polygon(points, fill)


def road_center(y):
    return 2075 + (1625 - 2075) * (y - 900) / (HEIGHT - 900)


def road_half_width(y):
    return 34 + (285 - 34) * (y - 900) / (HEIGHT - 900)


def house(x, y, size, roof, wall):
    shadow = [(x + size * 0.18, y + size * 0.22), (x + size * 1.02, y - size * 0.02),
              (x + size * 1.42, y + size * 0.48), (x + size * 0.55, y + size * 0.78)]
    polygon(shadow, (70, 82, 64))
    polygon([(x + size * 0.35, y + size * 0.55), (x + size * 1.2, y + size * 0.25),
             (x + size * 1.2, y + size * 0.58), (x + size * 0.35, y + size * 0.9)], wall)
    polygon([(x, y), (x + size * 0.8, y - size * 0.25),
             (x + size * 1.2, y + size * 0.25), (x + size * 0.35, y + size * 0.55)], roof)
    line([(x + size * 0.08, y + size * 0.03), (x + size * 0.78, y + size * 0.28)],
         max(2, size * 0.045), mix(roof, (255, 235, 210), 0.28))


def tree(x, y, size):
    ellipse(x + size * 0.25, y + size * 0.35, size * 0.85, size * 0.35, (60, 75, 52))
    ellipse(x, y, size, size * 0.82, (48, 94, 55))
    ellipse(x - size * 0.2, y - size * 0.22, size * 0.62, size * 0.48, (70, 116, 62))


for y in range(940):
    fill_row(y, mix(color("4f8fbd"), color("dce8df"), y / 940))

for radius, fill in [(290, "b9d4df"), (225, "c9dfe5"), (165, "d9e9e8"), (110, "f4edc8")]:
    ellipse(3010, 390, radius, radius, color(fill))

for cx, cy, rx, ry in [(520, 330, 250, 62), (730, 360, 300, 72), (950, 320, 210, 52),
                       (2460, 250, 230, 55), (2660, 285, 290, 66)]:
    ellipse(cx, cy, rx, ry, color("e7efef"))
    ellipse(cx + rx * 0.15, cy - ry * 0.35, rx * 0.65, ry * 0.75, color("f2f6f3"))

ridge(900, 230, color("82a19a"))
ridge(980, 180, color("688c78"))
rectangle(0, 900, WIDTH, HEIGHT, color("78945c"))
ridge(1040, 110, color("5f8154"))

fields = [
    ([(-100, 960), (1050, 930), (830, 1280), (-100, 1390)], "b7a75e"),
    ([(1050, 930), (1770, 940), (1640, 1240), (830, 1280)], "8fa65b"),
    ([(2130, 940), (2920, 960), (3210, 1270), (2230, 1220)], "c2b56a"),
    ([(2920, 960), (3940, 1010), (3940, 1450), (3210, 1270)], "7f9b55"),
    ([(-100, 1390), (830, 1280), (1110, 1690), (-100, 1850)], "8da657"),
    ([(830, 1280), (1640, 1240), (1850, 1650), (1110, 1690)], "c0a75c"),
    ([(2230, 1220), (3210, 1270), (3370, 1660), (2470, 1600)], "93a85c"),
    ([(3210, 1270), (3940, 1450), (3940, 1900), (3370, 1660)], "b5a45e"),
    ([(-100, 1850), (1110, 1690), (1290, 2160), (-100, 2160)], "c2b56a"),
    ([(1110, 1690), (1850, 1650), (1970, 2160), (1290, 2160)], "7f9b55"),
    ([(2470, 1600), (3370, 1660), (3550, 2160), (2520, 2160)], "8da657"),
    ([(3370, 1660), (3940, 1900), (3940, 2160), (3550, 2160)], "c0a75c"),
]
for points, fill in fields:
    polygon(points, color(fill))
    line(points + [points[0]], 10, mix(color(fill), (60, 75, 45), 0.25))

for y in range(1040, HEIGHT, 150):
    line([(0, y), (WIDTH, y + rng.randint(-35, 35))], 5, (113, 132, 75))

polygon([(1325, HEIGHT), (1925, HEIGHT), (2110, 900), (2040, 900)], color("77766d"))
polygon([(1390, HEIGHT), (1860, HEIGHT), (2098, 900), (2052, 900)], color("8b897e"))
for step in range(12):
    y0 = 940 + step * 105
    y1 = min(HEIGHT, y0 + 58)
    if y0 >= HEIGHT:
        break
    half0 = max(3, road_half_width(y0) * 0.055)
    half1 = max(3, road_half_width(y1) * 0.055)
    polygon([(road_center(y0) - half0, y0), (road_center(y0) + half0, y0),
             (road_center(y1) + half1, y1), (road_center(y1) - half1, y1)], color("e5d9a8"))

line([(1600, 2160), (1260, 1740), (1040, 1390), (940, 1080)], 95, color("77766d"))
line([(1600, 2160), (1260, 1740), (1040, 1390), (940, 1080)], 72, color("969184"))

roof_colors = [color(value) for value in ["a94f38", "b65b3f", "8f4435", "c2704a", "7d4a3c", "b7684a"]]
wall_colors = [color(value) for value in ["d8cdb5", "e2d8c2", "c9bda6", "eee2ca"]]
for _ in range(210):
    y = rng.randint(990, 2070)
    x = rng.randint(80, WIDTH - 180)
    if abs(x - road_center(y)) < road_half_width(y) + 90:
        continue
    size = 18 + (y - 900) / (HEIGHT - 900) * 62 + rng.randint(0, 18)
    house(x, y, size, rng.choice(roof_colors), rng.choice(wall_colors))

for _ in range(65):
    x = rng.randint(1850, 2450)
    y = rng.randint(930, 1080)
    size = rng.randint(14, 30)
    rectangle(x, y - size * 1.8, x + size, y + size * 0.4, rng.choice(wall_colors))
    rectangle(x - 3, y - size * 2.1, x + size + 3, y - size * 1.6, color("7c8380"))

for y in range(1030, HEIGHT, 125):
    for side in (-1, 1):
        x = road_center(y) + side * (road_half_width(y) + 75)
        size = 18 + (y - 900) / (HEIGHT - 900) * 34
        tree(x, y, size)

for _ in range(85):
    x = rng.randint(40, WIDTH - 40)
    y = rng.randint(1150, 2110)
    if abs(x - road_center(y)) < road_half_width(y) + 120:
        continue
    tree(x, y, rng.randint(18, 48))

raw = bytearray()
stride = WIDTH * 3
for y in range(HEIGHT):
    raw.append(0)
    raw.extend(pixels[y * stride:(y + 1) * stride])


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)


png = b"\x89PNG\r\n\x1a\n"
png += chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0))
png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
png += chunk(b"IEND", b"")
OUTPUT.write_bytes(png)
print(OUTPUT)
