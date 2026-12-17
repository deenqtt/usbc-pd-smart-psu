#!/usr/bin/env python3
"""Generate crisp, pixel-accurate 1024x512 glowing dual-color SSD1306 OLED textures
for Blender 3D product launch renders (authentic 128x64 layout, yellow rows 0-15, cyan rows 16-63).
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
OUT.mkdir(parents=True, exist_ok=True)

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


def screen_on():
    img, d = canvas()
    status_bar(d, "SET 12V OCP 1.5A", " ON ")
    d.text((4, 18), "11.97", font=F_BIG, fill=1)
    d.text((76, 27), "V", font=F_MED, fill=1)
    d.text((92, 20), "0.853A", font=F_SMALLB, fill=1)
    d.text((92, 31), "10.21W", font=F_SMALL, fill=1)
    d.rectangle([4, 44, 123, 50], outline=1)
    d.rectangle([6, 46, 6 + int(115 * 0.853 / 1.5), 48], fill=1)
    bottom_hints(d, ("VOLT", "OCP", "OFF"))
    return img


def screen_boot():
    img, d = canvas()
    status_bar(d, "USB-C PD PSU", "REV B", inverted_tag=False)
    d.text((2, 18), "PD Profiles:", font=F_SMALL, fill=1)
    caps = ["5V", "9V", "12V", "15V", "20V"]
    x = 2
    for v in caps:
        tw = d.textlength(v, font=F_SMALLB)
        d.rectangle([x - 1, 29, x + tw + 1, 39], fill=1)
        d.text((x, 29), v, font=F_SMALLB, fill=0)
        x += tw + 5
    d.text((2, 42), "Max 3.0A  60W e-FUSE", font=F_SMALL, fill=1)
    bottom_hints(d, ("", "", ""))
    d.text((2, 54), "ESP32-C3  INA226 OK", font=F_SMALL, fill=1)
    return img


def screen_trip():
    img, d = canvas()
    d.rectangle([0, 0, W - 1, 14], fill=1)
    d.text((3, 2), "!! TRIP  OCP 1.5A", font=F_SMALLB, fill=0)
    d.text((4, 18), "1.62A", font=F_BIG, fill=1)
    d.text((80, 20), "PEAK", font=F_SMALL, fill=1)
    d.text((80, 31), "0.4 ms", font=F_SMALL, fill=1)
    d.text((4, 42), "OUTPUT CUT OFF", font=F_SMALLB, fill=1)
    bottom_hints(d, ("", "", "RESET"))
    return img


def render_oled_texture(img, scale=8, gap=1):
    """Render 1-bit 128x64 image into 1024x512 RGB emissive texture with crisp pixel matrix."""
    yellow = (255, 212, 36)
    cyan = (64, 212, 255)
    off = (5, 7, 10)
    out = Image.new("RGB", (W * scale, H * scale), (2, 3, 5))
    d = ImageDraw.Draw(out)
    px = img.load()
    for y in range(H):
        on_col = yellow if y < 16 else cyan
        for x in range(W):
            c = on_col if px[x, y] else off
            d.rectangle(
                [x * scale, y * scale, x * scale + scale - 1 - gap, y * scale + scale - 1 - gap],
                fill=c,
            )
    # Subtle emissive bloom baked slightly into texture so EEVEE emission glows richly
    glow = out.filter(ImageFilter.GaussianBlur(radius=3))
    out = Image.blend(out, glow, alpha=0.22)
    # Re-stamp crisp lit pixels on top for razor sharpness
    d2 = ImageDraw.Draw(out)
    for y in range(H):
        on_col = yellow if y < 16 else cyan
        for x in range(W):
            if px[x, y]:
                d2.rectangle(
                    [x * scale, y * scale, x * scale + scale - 1 - gap, y * scale + scale - 1 - gap],
                    fill=on_col,
                )
    return out


def main():
    for name, fn in [("oled_on", screen_on), ("oled_boot", screen_boot), ("oled_trip", screen_trip)]:
        tex = render_oled_texture(fn())
        path = OUT / f"{name}.png"
        tex.save(path)
        print("Saved:", path, tex.size)


if __name__ == "__main__":
    main()
