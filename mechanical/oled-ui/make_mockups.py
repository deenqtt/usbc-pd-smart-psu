#!/usr/bin/env python3
"""Generate pixel-accurate 128x64 SSD1306 UI mockups for the USB-C PD Smart PSU.

Each screen is drawn on a 1-bit 128x64 canvas (exactly what the OLED can show),
then upscaled with an "OLED" look. Two-colour modules (top 16 rows yellow,
rest blue) are the most common cheap 0.96" variant, so the status bar lives in
rows 0-15.

Usage: python3 make_mockups.py   -> writes PNGs next to this script.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
W, H = 128, 64
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
F_SMALL = ImageFont.truetype(str(FONT_DIR / "DejaVuSansMono.ttf"), 9)
F_SMALLB = ImageFont.truetype(str(FONT_DIR / "DejaVuSansMono-Bold.ttf"), 9)
F_MED = ImageFont.truetype(str(FONT_DIR / "DejaVuSansMono-Bold.ttf"), 11)
F_BIG = ImageFont.truetype(str(FONT_DIR / "DejaVuSansMono-Bold.ttf"), 22)


def canvas():
    img = Image.new("1", (W, H), 0)
    return img, ImageDraw.Draw(img)


def status_bar(d, left, tag, inverted_tag=True):
    d.text((0, 2), left, font=F_SMALL, fill=1)
    tw = d.textlength(tag, font=F_SMALLB)
    x = W - tw - 4
    if inverted_tag:
        d.rectangle([x - 2, 1, W - 1, 13], fill=1)
        d.text((x, 2), tag, font=F_SMALLB, fill=0)
    else:
        d.text((x, 2), tag, font=F_SMALLB, fill=1)
    d.line([0, 15, W - 1, 15], fill=1)


def bottom_hints(d, hints):
    d.line([0, 53, W - 1, 53], fill=1)
    for x, t in zip((2, 50, 92), hints):
        d.text((x, 54), t, font=F_SMALL, fill=1)


def screen_boot():
    img, d = canvas()
    status_bar(d, "USB-C PD PSU", "B.1", inverted_tag=False)
    d.text((2, 18), "Charger PD:", font=F_SMALL, fill=1)
    caps = [("5V", 1), ("9V", 1), ("12V", 1), ("15V", 1), ("20V", 0)]
    x = 2
    for v, ok in caps:
        tw = d.textlength(v, font=F_SMALLB)
        if ok:
            d.rectangle([x - 1, 29, x + tw + 1, 39], fill=1)
            d.text((x, 29), v, font=F_SMALLB, fill=0)
        else:
            d.text((x, 29), v, font=F_SMALL, fill=1)
            d.line([x, 34, x + tw, 34], fill=1)
        x += tw + 6
    d.text((2, 42), "Maks 3.0A  -> 12V", font=F_SMALL, fill=1)
    bottom_hints(d, ("", "", ""))
    d.text((2, 54), "Wi-Fi: connecting..", font=F_SMALL, fill=1)
    return img


def screen_standby():
    img, d = canvas()
    status_bar(d, "SET 12V OCP 1.5A", "OFF")
    d.text((4, 18), "12.03", font=F_BIG, fill=1)
    d.text((76, 27), "V", font=F_MED, fill=1)
    d.text((92, 20), "0.000A", font=F_SMALL, fill=1)
    d.text((92, 31), " 0.00W", font=F_SMALL, fill=1)
    d.text((4, 42), "Output mati", font=F_SMALL, fill=1)
    bottom_hints(d, ("VOLT", "OCP", "ON"))
    return img


def screen_on():
    img, d = canvas()
    status_bar(d, "SET 12V OCP 1.5A", " ON ")
    d.text((4, 18), "11.97", font=F_BIG, fill=1)
    d.text((76, 27), "V", font=F_MED, fill=1)
    d.text((92, 20), "0.853A", font=F_SMALLB, fill=1)
    d.text((92, 31), "10.21W", font=F_SMALL, fill=1)
    # current bar vs OCP limit (0.853 / 1.5)
    d.rectangle([4, 44, 123, 50], outline=1)
    d.rectangle([6, 46, 6 + int(115 * 0.853 / 1.5), 48], fill=1)
    bottom_hints(d, ("", "", "OFF"))
    return img


def screen_trip():
    img, d = canvas()
    d.rectangle([0, 0, W - 1, 14], fill=1)
    d.text((3, 2), "!! TRIP  OCP 1.5A", font=F_SMALLB, fill=0)
    d.text((4, 18), "1.62A", font=F_BIG, fill=1)
    d.text((80, 20), "puncak", font=F_SMALL, fill=1)
    d.text((80, 31), "0.4 ms", font=F_SMALL, fill=1)
    d.text((4, 42), "Output DIPUTUS", font=F_SMALLB, fill=1)
    bottom_hints(d, ("", "", "RESET"))
    return img


def screen_set_volt():
    img, d = canvas()
    status_bar(d, "PILIH TEGANGAN", "OFF")
    opts = ["5V", "9V", "12V", "15V", "20V"]
    x = 2
    for v in opts:
        tw = d.textlength(v, font=F_MED)
        if v == "15V":
            d.rectangle([x - 2, 20, x + tw + 1, 34], fill=1)
            d.text((x, 21), v, font=F_MED, fill=0)
        else:
            d.text((x, 21), v, font=F_MED, fill=1)
        x += tw + 5
    d.text((2, 38), "Tahan VOLT = simpan", font=F_SMALL, fill=1)
    bottom_hints(d, ("NEXT", "", "OK"))
    return img


def oled_look(img, scale=5, gap=1):
    """Upscale 1-bit image with a two-colour OLED look (yellow rows 0-15)."""
    yellow, blue, off = (255, 214, 40), (90, 200, 255), (12, 14, 18)
    out = Image.new("RGB", (W * scale, H * scale), (0, 0, 0))
    d = ImageDraw.Draw(out)
    px = img.load()
    for y in range(H):
        on_col = yellow if y < 16 else blue
        for x in range(W):
            c = on_col if px[x, y] else off
            d.rectangle([x * scale, y * scale, x * scale + scale - 1 - gap,
                         y * scale + scale - 1 - gap], fill=c)
    return out


def framed(img_rgb, title):
    pad, cap = 24, 34
    w, h = img_rgb.size
    out = Image.new("RGB", (w + 2 * pad, h + 2 * pad + cap), (28, 30, 36))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle([pad - 10, pad - 10, pad + w + 9, pad + h + 9], 8, fill=(0, 0, 0))
    out.paste(img_rgb, (pad, pad))
    d.text((pad, pad + h + 16), title, font=ImageFont.truetype(
        str(FONT_DIR / "DejaVuSans-Bold.ttf"), 18), fill=(230, 230, 230))
    return out


def main():
    screens = [
        ("1-boot", "1. Boot: kemampuan charger PD", screen_boot()),
        ("2-standby", "2. Standby (output OFF)", screen_standby()),
        ("3-on", "3. Output ON: V / A / W + bar OCP", screen_on()),
        ("4-trip", "4. TRIP: arus melewati batas", screen_trip()),
        ("5-set-volt", "5. Pilih tegangan (tombol VOLT)", screen_set_volt()),
    ]
    tiles = []
    for name, title, img in screens:
        img.save(OUT / f"oled_{name}_128x64.png")           # 1-bit asli
        tiles.append(framed(oled_look(img), title))
    tw, th = tiles[0].size
    cols = 2
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (tw * cols, th * rows), (28, 30, 36))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * tw, (i // cols) * th))
    sheet.save(OUT / "oled_mockups.png")
    print("written:", OUT / "oled_mockups.png")


if __name__ == "__main__":
    main()
