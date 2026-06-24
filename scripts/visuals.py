#!/usr/bin/env python3
"""Deterministic math diagrams for worksheet questions."""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


INK = "#172033"
BLUE = "#2463d4"
LIGHT_BLUE = "#eaf2ff"
LIGHT_GRAY = "#eef2f6"
RED = "#d64045"


def _canvas(width=1000, height=560):
    image = Image.new("RGB", (width, height), "white")
    return image, ImageDraw.Draw(image)


def _font(size=34, bold=False):
    candidates = [
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial Unicode.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def _save(image, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, format="PNG", optimize=True)
    return output


def draw_clock(spec, output):
    image, d = _canvas(720, 560)
    cx, cy, radius = 360, 280, 220
    d.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill="white", outline=INK, width=8)
    for minute in range(60):
        angle = math.radians(minute * 6 - 90)
        outer = radius - 8
        inner = radius - (28 if minute % 5 == 0 else 16)
        width = 5 if minute % 5 == 0 else 2
        d.line((cx + inner*math.cos(angle), cy + inner*math.sin(angle),
                cx + outer*math.cos(angle), cy + outer*math.sin(angle)), fill=INK, width=width)
    number_font = _font(30, True)
    for number in range(1, 13):
        angle = math.radians(number * 30 - 90)
        x = cx + (radius - 57) * math.cos(angle)
        y = cy + (radius - 57) * math.sin(angle)
        label = str(number)
        box = d.textbbox((0, 0), label, font=number_font)
        d.text((x-(box[2]-box[0])/2, y-(box[3]-box[1])/2), label, font=number_font, fill=INK)
    hour = spec["hour"] % 12
    minute = spec["minute"]
    minute_angle = math.radians(minute * 6 - 90)
    hour_angle = math.radians((hour * 30 + minute * 0.5) - 90)
    d.line((cx, cy, cx + 150*math.cos(minute_angle), cy + 150*math.sin(minute_angle)), fill=BLUE, width=10)
    d.line((cx, cy, cx + 105*math.cos(hour_angle), cy + 105*math.sin(hour_angle)), fill=INK, width=14)
    d.ellipse((cx-12, cy-12, cx+12, cy+12), fill=RED)
    return _save(image, output)


def draw_fraction_bar(spec, output):
    image, d = _canvas(920, 430)
    numerator, denominator = spec["numerator"], spec["denominator"]
    left, top, right, bottom = 90, 105, 830, 315
    cell = (right-left) / denominator
    for idx in range(denominator):
        x0, x1 = left + idx*cell, left + (idx+1)*cell
        d.rectangle((x0, top, x1, bottom), fill=LIGHT_BLUE if idx < numerator else "white", outline=INK, width=4)
    return _save(image, output)


def draw_ruler(spec, output):
    image, d = _canvas(1000, 430)
    maximum, length = spec.get("maximum", 10), spec["length"]
    left, right, base = 90, 910, 280
    step = (right-left) / maximum
    d.line((left, base, right, base), fill=INK, width=6)
    font = _font(28)
    for value in range(maximum + 1):
        x = left + value*step
        d.line((x, base-70, x, base+8), fill=INK, width=4)
        label = str(value)
        box = d.textbbox((0, 0), label, font=font)
        d.text((x-(box[2]-box[0])/2, base+18), label, font=font, fill=INK)
        if value < maximum:
            for minor in range(1, 10):
                mx = x + minor*step/10
                tick = 42 if minor == 5 else 25
                d.line((mx, base-tick, mx, base), fill=INK, width=2)
    end = left + length*step
    d.line((left, 95, end, 95), fill=BLUE, width=12)
    d.line((left, 75, left, 115), fill=BLUE, width=6)
    d.line((end, 75, end, 115), fill=BLUE, width=6)
    d.text((right+18, base+18), "cm", font=font, fill=INK)
    return _save(image, output)


def draw_measuring_cup(spec, output):
    image, d = _canvas(760, 560)
    maximum, value = spec.get("maximum", 2000), spec["value"]
    left, right, top, bottom = 200, 520, 70, 490
    liquid_top = bottom - (bottom-top) * value / maximum
    d.rectangle((left, liquid_top, right, bottom), fill=LIGHT_BLUE)
    d.line((left, top, left, bottom), fill=INK, width=7)
    d.line((right, top, right, bottom), fill=INK, width=7)
    d.line((left, bottom, right, bottom), fill=INK, width=7)
    font = _font(26)
    step = 250
    for mark in range(0, maximum + 1, step):
        y = bottom - (bottom-top) * mark / maximum
        tick = 65 if mark % 500 == 0 else 38
        d.line((right-tick, y, right, y), fill=INK, width=4)
        if mark and mark % 500 == 0:
            d.text((right+18, y-18), str(mark), font=font, fill=INK)
    d.text((right+105, top-5), "mL", font=font, fill=INK)
    return _save(image, output)


def draw_angle(spec, output):
    image, d = _canvas(860, 500)
    angle = spec["angle"]
    origin = (255, 380)
    length = 430
    end1 = (origin[0] + length, origin[1])
    theta = math.radians(angle)
    end2 = (origin[0] + length*math.cos(theta), origin[1] - length*math.sin(theta))
    d.line((*origin, *end1), fill=INK, width=9)
    d.line((*origin, *end2), fill=INK, width=9)
    arc_box = (origin[0]-105, origin[1]-105, origin[0]+105, origin[1]+105)
    d.arc(arc_box, start=360-angle, end=360, fill=BLUE, width=7)
    d.ellipse((origin[0]-8, origin[1]-8, origin[0]+8, origin[1]+8), fill=RED)
    if spec.get("show_value", False):
        middle = math.radians(angle / 2)
        lx = origin[0] + 135 * math.cos(middle)
        ly = origin[1] - 135 * math.sin(middle) - 20
        d.text((lx, ly), f"{angle}°", font=_font(34, True), fill=BLUE)
    return _save(image, output)


def draw_polygon(spec, output):
    image, d = _canvas(860, 540)
    shape = spec["shape"]
    points = {
        "삼각형": [(430, 70), (160, 450), (700, 450)],
        "정삼각형": [(430, 70), (170, 455), (690, 455)],
        "직사각형": [(160, 125), (700, 125), (700, 420), (160, 420)],
        "정사각형": [(240, 80), (650, 80), (650, 490), (240, 490)],
        "평행사변형": [(260, 100), (710, 100), (610, 440), (160, 440)],
        "사다리꼴": [(300, 100), (610, 100), (735, 440), (150, 440)],
        "오각형": [(430, 55), (720, 250), (610, 480), (250, 480), (140, 250)],
        "육각형": [(270, 70), (590, 70), (750, 270), (590, 470), (270, 470), (110, 270)],
    }.get(shape, [(430, 70), (160, 450), (700, 450)])
    d.polygon(points, fill=LIGHT_BLUE, outline=INK, width=8)
    if spec.get("symmetry"):
        d.line((430, 35, 430, 500), fill=RED, width=5)
        for y in range(35, 500, 24):
            d.line((430, y, 430, min(y+12, 500)), fill="white", width=2)
    return _save(image, output)


def draw_rectangle(spec, output):
    image, d = _canvas(900, 520)
    width, height = spec["width"], spec["height"]
    scale = min(560/max(width, 1), 300/max(height, 1))
    rw, rh = width*scale, height*scale
    left, top = (900-rw)/2, (470-rh)/2
    d.rectangle((left, top, left+rw, top+rh), fill=LIGHT_BLUE, outline=INK, width=8)
    font = _font(31, True)
    d.text((450-55, top+rh+18), f"{width} cm", font=font, fill=INK)
    d.text((left+rw+18, top+rh/2-18), f"{height} cm", font=font, fill=INK)
    return _save(image, output)


def draw_circle(spec, output):
    image, d = _canvas(760, 540)
    cx, cy, radius = 350, 270, 205
    d.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill=LIGHT_BLUE, outline=INK, width=8)
    d.line((cx, cy, cx+radius, cy), fill=BLUE, width=7)
    d.ellipse((cx-7, cy-7, cx+7, cy+7), fill=RED)
    d.text((cx+45, cy-48), f"{spec['radius']} cm", font=_font(32, True), fill=INK)
    return _save(image, output)


def draw_bar_chart(spec, output):
    image, d = _canvas(1000, 580)
    labels, values = spec["labels"], spec["values"]
    left, right, top, bottom = 100, 930, 65, 490
    d.line((left, top, left, bottom), fill=INK, width=6)
    d.line((left, bottom, right, bottom), fill=INK, width=6)
    max_value = max(values)
    slot = (right-left) / len(values)
    font = _font(27)
    for i, (label, value) in enumerate(zip(labels, values)):
        x0 = left + i*slot + slot*0.18
        x1 = left + (i+1)*slot - slot*0.18
        y = bottom - (bottom-top-40) * value/max_value
        d.rectangle((x0, y, x1, bottom), fill=BLUE, outline=INK, width=3)
        d.text((x0+(x1-x0)/2-14, bottom+14), label, font=font, fill=INK)
        d.text((x0+(x1-x0)/2-18, y-38), str(value), font=font, fill=INK)
    return _save(image, output)


def draw_solid(spec, output):
    image, d = _canvas(860, 560)
    shape = spec["shape"]
    if shape == "직육면체":
        front = (210, 180, 610, 440)
        offset = (105, -90)
        back = tuple(v + offset[i % 2] for i, v in enumerate(front))
        d.rectangle(back, fill=LIGHT_BLUE, outline=INK, width=6)
        d.rectangle(front, fill=LIGHT_BLUE, outline=INK, width=7)
        for a, b in [((front[0], front[1]), (back[0], back[1])), ((front[2], front[1]), (back[2], back[1])),
                     ((front[2], front[3]), (back[2], back[3])), ((front[0], front[3]), (back[0], back[3]))]:
            d.line((*a, *b), fill=INK, width=6)
        font = _font(27, True)
        if "width" in spec:
            d.text((350, 450), f"{spec['width']} cm", font=font, fill=INK)
            d.text((620, 285), f"{spec['height']} cm", font=font, fill=INK)
            d.text((625, 115), f"{spec['depth']} cm", font=font, fill=INK)
    elif shape == "원기둥":
        d.ellipse((230, 80, 630, 210), fill=LIGHT_BLUE, outline=INK, width=7)
        d.rectangle((230, 145, 630, 430), fill=LIGHT_BLUE)
        d.line((230, 145, 230, 430), fill=INK, width=7)
        d.line((630, 145, 630, 430), fill=INK, width=7)
        d.ellipse((230, 365, 630, 495), fill=LIGHT_BLUE, outline=INK, width=7)
        d.arc((230, 80, 630, 210), 0, 180, fill=INK, width=7)
    elif shape == "원뿔":
        apex = (430, 55)
        d.polygon([apex, (210, 430), (650, 430)], fill=LIGHT_BLUE)
        d.line((*apex, 210, 430), fill=INK, width=7)
        d.line((*apex, 650, 430), fill=INK, width=7)
        d.ellipse((210, 365, 650, 495), fill=LIGHT_BLUE, outline=INK, width=7)
    elif shape == "구":
        d.ellipse((170, 70, 690, 510), fill=LIGHT_BLUE, outline=INK, width=8)
        d.arc((170, 190, 690, 390), 0, 180, fill=BLUE, width=5)
        d.arc((170, 190, 690, 390), 180, 360, fill="#8aa9e8", width=3)
    elif shape == "각뿔":
        apex = (430, 65)
        base = [(190, 390), (520, 480), (700, 330), (370, 275)]
        d.polygon(base, fill=LIGHT_BLUE, outline=INK)
        for point in base:
            d.line((*apex, *point), fill=INK, width=6)
    else:  # 각기둥
        front = [(150, 430), (300, 150), (450, 430)]
        back = [(x+260, y-90) for x, y in front]
        d.polygon(back, fill=LIGHT_BLUE, outline=INK)
        d.polygon(front, fill=LIGHT_BLUE, outline=INK)
        for a, b in zip(front, back):
            d.line((*a, *b), fill=INK, width=6)
    return _save(image, output)


def draw_transform(spec, output):
    image, d = _canvas(940, 480)
    left = [(130, 350), (260, 100), (390, 350)]
    right = [(x+420, y) for x, y in left]
    d.polygon(left, fill=LIGHT_BLUE, outline=INK, width=7)
    d.polygon(right, fill=LIGHT_BLUE, outline=INK, width=7)
    d.line((420, 230, 565, 230), fill=BLUE, width=10)
    d.polygon([(565, 230), (525, 205), (525, 255)], fill=BLUE)
    return _save(image, output)


def draw_blocks(spec, output):
    image, d = _canvas(940, 540)
    cols, rows = spec.get("cols", 3), spec.get("rows", 2)
    size, ox, oy = 100, 250, 155
    dx, dy = 48, 28
    for row in range(rows-1, -1, -1):
        for col in range(cols):
            x = ox + col*size + row*dx
            y = oy + (rows-1-row)*70
            top = [(x, y), (x+size, y), (x+size+dx, y-dy), (x+dx, y-dy)]
            side = [(x+size, y), (x+size+dx, y-dy), (x+size+dx, y+size-dy), (x+size, y+size)]
            front = [(x, y), (x+size, y), (x+size, y+size), (x, y+size)]
            d.polygon(top, fill="#dbe8ff", outline=INK)
            d.polygon(side, fill="#b9cff5", outline=INK)
            d.polygon(front, fill=LIGHT_BLUE, outline=INK)
    return _save(image, output)


RENDERERS = {
    "clock": draw_clock,
    "fraction_bar": draw_fraction_bar,
    "ruler": draw_ruler,
    "measuring_cup": draw_measuring_cup,
    "angle": draw_angle,
    "polygon": draw_polygon,
    "rectangle": draw_rectangle,
    "circle": draw_circle,
    "bar_chart": draw_bar_chart,
    "solid": draw_solid,
    "transform": draw_transform,
    "blocks": draw_blocks,
}


def render_visual(spec, output):
    if not spec:
        return None
    visual_type = spec.get("type")
    if visual_type not in RENDERERS:
        raise ValueError(f"지원하지 않는 시각 자료 유형: {visual_type}")
    return RENDERERS[visual_type](spec, output)
