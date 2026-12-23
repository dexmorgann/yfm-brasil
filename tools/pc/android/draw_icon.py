#!/usr/bin/env python3
"""Draws this edition's icon, the launcher's pyramid at dusk with a golden top
(needs Pillow):

    python tools/pc/android/draw_icon.py

make_icon.py makes the Android app's files from it; the pyramid stays in the
middle two thirds, the part every phone shows. That middle is also the Windows
program's icon, src/pc/platform/icon.ico (build_game32.py exe_resources). The
iPhone's (src/pc/platform/ios) show a little more around it: the whole square
is the icon there, less the corners the system rounds."""
import os, random, subprocess, sys, tempfile
from PIL import Image, ImageChops, ImageDraw, ImageFilter

SIDE = 1296
SKY = ((0.0, (10, 9, 34)), (0.30, (44, 31, 84)), (0.52, (128, 62, 92)), (0.66, (236, 134, 70)), (1.0, (236, 134, 70)))
TOP, LEFT, RIGHT, EDGE = (648, 330), (258, 900), (1038, 900), (742, 900)   # the pyramid's corners; EDGE: where its two faces meet


def shade(colours, at):
    for (start, a), (end, b) in zip(colours, colours[1:]):
        if at <= end:
            return tuple(round(x + (y - x) * (at - start) / (end - start)) for x, y in zip(a, b))
    return colours[-1][1]


def between(a, b, at):
    return a[0] + (b[0] - a[0]) * at, a[1] + (b[1] - a[1]) * at


def gradient(colours, top, bottom):
    strip = Image.new("RGB", (1, SIDE))
    for y in range(SIDE):
        strip.putpixel((0, y), shade(colours, min(1, max(0, (y - top) / (bottom - top)))))
    return strip.resize((SIDE, SIDE))


def paste(picture, colours, top, bottom, corners):
    mask = Image.new("L", picture.size, 0)
    ImageDraw.Draw(mask).polygon(corners, fill=255)
    picture.paste(gradient(colours, top, bottom), (0, 0), mask)


def glow(picture, centre, radius, colour, blur):
    light = Image.new("RGB", picture.size)
    ImageDraw.Draw(light).ellipse((centre[0] - radius, centre[1] - radius, centre[0] + radius, centre[1] + radius), fill=colour)
    return ImageChops.screen(picture, light.filter(ImageFilter.GaussianBlur(blur)))


def draw():
    picture = gradient(SKY, 0, SIDE)
    pen, dice = ImageDraw.Draw(picture), random.Random(722)   # the same stars every time
    for _ in range(90):
        x, y, size = dice.uniform(0, SIDE), dice.uniform(0, 600), dice.choice((2, 2, 3, 4))
        pen.ellipse((x - size, y - size, x + size, y + size), fill=(240, 226, 255))
    picture = glow(picture, (648, 900), 330, (150, 74, 34), 120)
    paste(picture, ((0, (70, 38, 52)), (1, (24, 14, 32))), 900, SIDE, ((0, 900), (SIDE, 900), (SIDE, SIDE), (0, SIDE)))
    paste(picture, ((0, (208, 128, 78)), (1, (140, 78, 58))), 330, 900, (TOP, LEFT, EDGE))
    paste(picture, ((0, (66, 38, 74)), (1, (36, 21, 46))), 330, 900, (TOP, EDGE, RIGHT))
    for at in (0.50, 0.64, 0.80):                             # the courses of stone
        ImageDraw.Draw(picture).line((between(TOP, LEFT, at), between(TOP, EDGE, at)), fill=(122, 68, 54), width=5)
        ImageDraw.Draw(picture).line((between(TOP, EDGE, at), between(TOP, RIGHT, at)), fill=(28, 16, 38), width=5)
    left, edge, right = (between(TOP, corner, 0.36) for corner in (LEFT, EDGE, RIGHT))
    picture = glow(picture, (650, 440), 130, (170, 122, 40), 80)
    paste(picture, ((0, (255, 240, 178)), (1, (244, 192, 78))), 330, left[1], (TOP, left, edge))
    paste(picture, ((0, (222, 160, 60)), (1, (164, 104, 34))), 330, left[1], (TOP, edge, right))
    return picture


IPHONE = {"AppIcon60x60@2x.png": 120, "AppIcon60x60@3x.png": 180, "store.png": 512}   # store.png: AltStore's page of the app


def iphone(picture, folder):
    edge = SIDE // 11
    square = picture.crop((edge, edge, SIDE - edge, SIDE - edge))
    os.makedirs(folder, exist_ok=True)
    for name, size in IPHONE.items():
        square.resize((size, size), Image.LANCZOS).save(os.path.join(folder, name), optimize=True)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    picture = draw()
    iphone(picture, os.path.join(here, "..", "..", "..", "src", "pc", "platform", "ios"))
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "icon.png")
        picture.save(path)
        subprocess.run([sys.executable, os.path.join(here, "make_icon.py"), path], check=True)
    middle = Image.open(os.path.join(here, "..", "..", "..", "src/pc/platform/android/res/mipmap-xxxhdpi/icon.png"))
    middle.save(os.path.join(here, "..", "..", "..", "src/pc/platform/icon.ico"), bitmap_format="bmp",
                sizes=[(size, size) for size in (16, 24, 32, 48, 64, 128)])


if __name__ == "__main__":
    main()
