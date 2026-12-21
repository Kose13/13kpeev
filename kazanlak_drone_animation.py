import math
import struct
from pathlib import Path

WIDTH = 480
HEIGHT = 270
FPS = 12
DURATION_SECONDS = 6
FRAME_COUNT = FPS * DURATION_SECONDS
HORIZON = 62
CENTER_X = WIDTH / 2
FOCAL = 240.0
ALTITUDE_M = 120.0
SPEED_M_PER_SECOND = 35.0
NEAR_Z = 140.0
FAR_Z = 1500.0
ROAD_HALF_WIDTH_M = 15.0
OUTPUT_PATH = Path(__file__).with_name("kazanlak_drone_120m_16x9.avi")


def rgb(red, green, blue):
    return bytes((blue, green, red))


SKY_TOP = rgb(74, 145, 205)
SKY_BOTTOM = rgb(190, 220, 235)
FAR_MOUNTAINS = rgb(125, 145, 155)
NEAR_MOUNTAINS = rgb(85, 115, 105)
GROUND = rgb(104, 145, 82)
FIELD_A = rgb(116, 157, 88)
FIELD_B = rgb(94, 137, 76)
ROAD_SHOULDER = rgb(170, 170, 160)
ROAD = rgb(105, 108, 110)
LANE = rgb(235, 230, 190)
WALLS = [rgb(210, 190, 160), rgb(190, 205, 210), rgb(215, 215, 205), rgb(180, 155, 135)]
ROOFS = [rgb(145, 75, 60), rgb(100, 105, 115), rgb(125, 85, 70), rgb(90, 100, 105)]
WINDOW = rgb(65, 85, 100)
TEXT_BOX = rgb(25, 40, 55)
WHITE = rgb(245, 245, 245)
YELLOW = rgb(250, 210, 90)
CLOUD = rgb(235, 240, 242)

FONT = {
    " ": ["00000"] * 7,
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "N": ["10001", "11001", "11001", "10101", "10011", "10011", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
}


def blend(first, second, amount):
    return bytes(round(a + (b - a) * amount) for a, b in zip(first, second))


SKY_ROWS = [blend(SKY_TOP, SKY_BOTTOM, y / HORIZON) for y in range(HORIZON)]


def fill_rect(frame, x0, y0, x1, y1, color):
    x0 = max(0, int(x0))
    y0 = max(0, int(y0))
    x1 = min(WIDTH, int(x1))
    y1 = min(HEIGHT, int(y1))
    if x1 <= x0 or y1 <= y0:
        return
    row = color * (x1 - x0)
    for y in range(y0, y1):
        start = (y * WIDTH + x0) * 3
        frame[start:start + len(row)] = row


def fill_polygon(frame, points, color):
    if len(points) < 3:
        return
    min_y = max(0, int(math.floor(min(point[1] for point in points))))
    max_y = min(HEIGHT - 1, int(math.ceil(max(point[1] for point in points))))
    for y in range(min_y, max_y + 1):
        scan_y = y + 0.5
        intersections = []
        for index, (x1, y1) in enumerate(points):
            x2, y2 = points[(index + 1) % len(points)]
            if y1 == y2:
                continue
            if (y1 <= scan_y < y2) or (y2 <= scan_y < y1):
                intersections.append(x1 + (scan_y - y1) * (x2 - x1) / (y2 - y1))
        intersections.sort()
        for index in range(0, len(intersections) - 1, 2):
            fill_rect(frame, intersections[index], y, intersections[index + 1] + 1, y + 1, color)


def draw_text(frame, text, x, y, scale, color):
    for character in text:
        glyph = FONT.get(character, FONT[" "])
        for row, line in enumerate(glyph):
            for column, pixel in enumerate(line):
                if pixel == "1":
                    fill_rect(frame, x + column * scale, y + row * scale, x + (column + 1) * scale, y + (row + 1) * scale, color)
        x += 6 * scale


def project_x(x, z):
    return CENTER_X + FOCAL * x / z


def project_y(z):
    return HORIZON + FOCAL * ALTITUDE_M / z


def wrapped_z(base_z, distance):
    return NEAR_Z + ((base_z - distance - NEAR_Z) % (FAR_Z - NEAR_Z))


def draw_sky(frame, time_seconds):
    for y, color in enumerate(SKY_ROWS):
        fill_rect(frame, 0, y, WIDTH, y + 1, color)
    for index in range(3):
        x = (index * 180 - time_seconds * 7) % (WIDTH + 140) - 70
        y = 14 + index * 11
        fill_rect(frame, x, y, x + 54, y + 7, CLOUD)
        fill_rect(frame, x + 12, y - 5, x + 38, y + 7, CLOUD)


def draw_mountains(frame):
    fill_polygon(frame, [
        (0, HORIZON), (0, 45), (40, 30), (80, 52), (130, 25),
        (180, 50), (240, 35), (300, 55), (360, 28), (420, 50),
        (480, 35), (480, HORIZON),
    ], FAR_MOUNTAINS)
    fill_polygon(frame, [
        (0, HORIZON), (0, 58), (60, 45), (120, 60), (190, 42),
        (250, 58), (320, 45), (390, 60), (480, 48), (480, HORIZON),
    ], NEAR_MOUNTAINS)


def draw_ground(frame, distance):
    fill_rect(frame, 0, HORIZON, WIDTH, HEIGHT, GROUND)
    for index in range(20):
        z = NEAR_Z + index * 80 - (distance % 80)
        if z <= NEAR_Z or z >= FAR_Z:
            continue
        near_y = project_y(z)
        far_y = project_y(z + 80)
        fill_rect(frame, 0, far_y, WIDTH, near_y, FIELD_A if index % 2 else FIELD_B)


def draw_road(frame, distance):
    for half_width, color in ((ROAD_HALF_WIDTH_M + 3, ROAD_SHOULDER), (ROAD_HALF_WIDTH_M, ROAD)):
        fill_polygon(frame, [
            (project_x(-half_width, FAR_Z), project_y(FAR_Z)),
            (project_x(half_width, FAR_Z), project_y(FAR_Z)),
            (project_x(half_width, NEAR_Z), project_y(NEAR_Z)),
            (project_x(-half_width, NEAR_Z), project_y(NEAR_Z)),
        ], color)
    for index in range(20):
        z = NEAR_Z + index * 70 - (distance % 70)
        if z <= NEAR_Z or z >= FAR_Z:
            continue
        near_y = project_y(z)
        far_y = project_y(z + 4)
        half_dash = max(0.5, FOCAL * 0.35 / z)
        fill_rect(frame, CENTER_X - half_dash, far_y, CENTER_X + half_dash, near_y, LANE)


def building_specs():
    specs = []
    for side in (-1, 1):
        for index in range(20):
            specs.append({
                "base_z": NEAR_Z + 70 + index * 72,
                "x": side * (30 + (index % 3) * 10),
                "width": 9 + (index % 4) * 2,
                "height": 8 + ((index * 7 + (side + 1) * 3) % 15),
                "wall": WALLS[(index + (side + 1)) % len(WALLS)],
                "roof": ROOFS[(index * 2 + (side + 1)) % len(ROOFS)],
            })
        for index in range(12):
            specs.append({
                "base_z": NEAR_Z + 120 + index * 110,
                "x": side * (75 + (index % 3) * 15),
                "width": 12 + (index % 3) * 2,
                "height": 10 + ((index * 5 + (side + 1) * 2) % 18),
                "wall": WALLS[(index + 2 + (side + 1)) % len(WALLS)],
                "roof": ROOFS[(index + 1 + (side + 1)) % len(ROOFS)],
            })
    return specs


BUILDINGS = building_specs()


def draw_buildings(frame, distance):
    visible = []
    for spec in BUILDINGS:
        z = wrapped_z(spec["base_z"], distance)
        visible.append((z, spec))
    visible.sort(key=lambda item: item[0], reverse=True)
    for z, spec in visible:
        base_y = project_y(z)
        top_y = base_y - FOCAL * spec["height"] / z
        center = project_x(spec["x"], z)
        half_width = FOCAL * spec["width"] / (2 * z)
        left = center - half_width
        right = center + half_width
        if right < 0 or left > WIDTH or base_y < HORIZON or top_y > HEIGHT:
            continue
        fill_rect(frame, left, top_y, right, base_y, spec["wall"])
        roof_height = max(1.0, FOCAL * 3 / z)
        fill_polygon(frame, [
            (left - 1, top_y),
            (right + 1, top_y),
            (right, top_y - roof_height),
            (left, top_y - roof_height),
        ], spec["roof"])
        if half_width > 5 and base_y - top_y > 12:
            window_width = max(1, int(FOCAL * 1.2 / z))
            window_height = max(1, int(FOCAL * 1.8 / z))
            fill_rect(frame, center - window_width, top_y + 4, center + window_width, top_y + 4 + window_height, WINDOW)


def draw_overlay(frame):
    fill_rect(frame, 8, 8, 126, 43, TEXT_BOX)
    draw_text(frame, "KAZANLAK", 13, 12, 2, WHITE)
    draw_text(frame, "120M 16:9", 13, 31, 1, YELLOW)


def render_frame(frame_index):
    time_seconds = frame_index / FPS
    distance = time_seconds * SPEED_M_PER_SECOND
    frame = bytearray(WIDTH * HEIGHT * 3)
    draw_sky(frame, time_seconds)
    draw_mountains(frame)
    draw_ground(frame, distance)
    draw_road(frame, distance)
    draw_buildings(frame, distance)
    draw_overlay(frame)
    return frame


def chunk(tag, data):
    padding = b"\0" if len(data) % 2 else b""
    return tag + struct.pack("<I", len(data)) + data + padding


def list_chunk(kind, payload):
    return chunk(b"LIST", kind + payload)


def write_bottom_up(frame, output):
    row_size = WIDTH * 3
    for y in range(HEIGHT - 1, -1, -1):
        start = y * row_size
        output.write(frame[start:start + row_size])


def write_avi(output_path):
    frame_size = WIDTH * HEIGHT * 3
    avih = struct.pack(
        "<IIIIIIIIII4I",
        round(1_000_000 / FPS),
        frame_size * FPS,
        0,
        0x10,
        FRAME_COUNT,
        0,
        1,
        frame_size,
        WIDTH,
        HEIGHT,
        0,
        0,
        0,
        0,
    )
    strh = struct.pack(
        "<4s4sIHHIIIIIIIIhhhh",
        b"vids",
        b"DIB ",
        0,
        0,
        0,
        0,
        1,
        FPS,
        0,
        FRAME_COUNT,
        frame_size,
        0xFFFFFFFF,
        0,
        0,
        0,
        WIDTH,
        HEIGHT,
    )
    strf = struct.pack("<IiiHHIIiiII", 40, WIDTH, HEIGHT, 1, 24, 0, frame_size, 0, 0, 0, 0)
    strl = list_chunk(b"strl", chunk(b"strh", strh) + chunk(b"strf", strf))
    hdrl = list_chunk(b"hdrl", chunk(b"avih", avih) + strl)
    index_entries = []
    with output_path.open("wb") as output:
        output.write(b"RIFF\0\0\0\0AVI ")
        output.write(hdrl)
        output.write(b"LIST")
        movi_size_position = output.tell()
        output.write(b"\0\0\0\0")
        output.write(b"movi")
        offset = 4
        for frame_index in range(FRAME_COUNT):
            frame = render_frame(frame_index)
            output.write(b"00db")
            output.write(struct.pack("<I", frame_size))
            write_bottom_up(frame, output)
            if frame_size % 2:
                output.write(b"\0")
            index_entries.append(struct.pack("<4sIII", b"00db", 0x10, offset, frame_size))
            offset += 8 + frame_size + (frame_size % 2)
        movi_end = output.tell()
        movi_payload_size = movi_end - (movi_size_position + 4)
        output.seek(movi_size_position)
        output.write(struct.pack("<I", movi_payload_size))
        output.seek(movi_end)
        output.write(chunk(b"idx1", b"".join(index_entries)))
        riff_size = output.tell() - 8
        output.seek(4)
        output.write(struct.pack("<I", riff_size))


def main():
    write_avi(OUTPUT_PATH)
    print(f"Създадено: {OUTPUT_PATH.name} ({WIDTH}x{HEIGHT}, {FPS} fps, {DURATION_SECONDS} s)")


if __name__ == "__main__":
    main()
