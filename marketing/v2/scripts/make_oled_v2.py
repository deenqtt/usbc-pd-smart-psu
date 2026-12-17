#!/usr/bin/env python3
"""Generate 5 ultra-crisp 2048x1024 dual-color SSD1306 OLED textures (128x64 pixel matrix)
for the USB-C PD Smart PSU v2 launch film.

Top 16 rows (0..15):   Yellow #FFD424
Bottom 48 rows (16..63): Cyan #40D4FF
Dark OLED matrix bg:   #05070A
Off state:             #040608
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
OUT.mkdir(parents=True, exist_ok=True)

W, H = 128, 64
SCALE = 16
GAP = 2  # 14x14 lit cell + 2px crisp dark matrix gap -> 2048x1024

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
F_SMALL = ImageFont.truetype(str(FONT_DIR / "DejaVuSansMono.ttf"), 9)
F_SMALLB = ImageFont.truetype(str(FONT_DIR / "DejaVuSansMono-Bold.ttf"), 9)
F_MED = ImageFont.truetype(str(FONT_DIR / "DejaVuSansMono-Bold.ttf"), 11)
F_BIG = ImageFont.truetype(str(FONT_DIR / "DejaVuSansMono-Bold.ttf"), 22)

YELLOW = (255, 212, 36)
CYAN = (64, 212, 255)
BG_CELL = (5, 7, 10)
BG_GAP = (2, 3, 5)
OFF_CELL = (4, 6, 8)
OFF_GAP = (3, 4, 6)


def canvas():
    img = Image.new("1", (W, H), 0)
    return img, ImageDraw.Draw(img)


def status_bar(d, left, tag, inverted_tag=True):
    d.text((1, 2), left, font=F_SMALL, fill=1)
    tw = int(d.textlength(tag, font=F_SMALLB))
    x = W - tw - 3
    if inverted_tag:
        d.rectangle([x - 2, 1, W - 1, 13], fill=1)
        d.text((x, 2), tag, font=F_SMALLB, fill=0)
    else:
        d.text((x, 2), tag, font=F_SMALLB, fill=1)
    d.line([0, 15, W - 1, 15], fill=1)


def bottom_hints(d, hints):
    d.line([0, 53, W - 1, 53], fill=1)
    positions = (2, 50, 96)
    for x, t in zip(positions, hints):
        if t:
            d.text((x, 54), t, font=F_SMALL, fill=1)


def screen_boot():
    img, d = canvas()
    status_bar(d, "USB-C PD PSU", "REV B", inverted_tag=False)
    d.text((2, 17), "PD Profiles:", font=F_SMALL, fill=1)
    caps = ["5V", "9V", "12V", "15V", "20V"]
    x = 2
    for v in caps:
        tw = int(d.textlength(v, font=F_SMALLB))
        d.rectangle([x - 1, 28, x + tw + 1, 39], fill=1)
        d.text((x, 29), v, font=F_SMALLB, fill=0)
        x += tw + 5
    d.text((2, 42), "Max 3.0A  60W e-FUSE", font=F_SMALL, fill=1)
    d.line([0, 53, W - 1, 53], fill=1)
    d.text((2, 54), "ESP32-C3  INA226 OK", font=F_SMALL, fill=1)
    return img


def screen_standby():
    img, d = canvas()
    status_bar(d, "SET 12V OCP 1.5A", "OFF", inverted_tag=False)
    d.text((4, 17), "0.00", font=F_BIG, fill=1)
    d.text((62, 26), "V", font=F_MED, fill=1)
    d.text((88, 19), "0.000A", font=F_SMALLB, fill=1)
    d.text((94, 30), "0.00W", font=F_SMALL, fill=1)
    # Empty current progress bar
    d.rectangle([4, 44, 123, 50], outline=1)
    bottom_hints(d, ("VOLT", "OCP", " ON"))
    return img


def screen_on():
    img, d = canvas()
    status_bar(d, "SET 12V OCP 1.5A", " ON ", inverted_tag=True)
    d.text((2, 17), "11.98", font=F_BIG, fill=1)
    d.text((74, 26), "V", font=F_MED, fill=1)
    d.text((88, 19), "0.420A", font=F_SMALLB, fill=1)
    d.text((94, 30), "5.03W", font=F_SMALL, fill=1)
    # ~28% bar (0.420A / 1.500A = 28%)
    d.rectangle([4, 44, 123, 50], outline=1)
    fill_w = int(115 * (0.420 / 1.500))
    d.rectangle([6, 46, 6 + fill_w, 48], fill=1)
    bottom_hints(d, ("VOLT", "OCP", "OFF"))
    return img


def screen_trip():
    img, d = canvas()
    d.rectangle([0, 0, W - 1, 14], fill=1)
    hdr = "!! TRIP OCP 1.5A"
    tw = int(d.textlength(hdr, font=F_SMALLB))
    d.text(((W - tw) // 2, 2), hdr, font=F_SMALLB, fill=0)
    d.text((2, 17), "1.62A", font=F_BIG, fill=1)
    d.text((80, 19), "PEAK", font=F_SMALL, fill=1)
    d.text((80, 30), "0.4 ms", font=F_SMALLB, fill=1)
    d.text((4, 42), "OUTPUT CUT OFF", font=F_SMALLB, fill=1)
    d.line([0, 53, W - 1, 53], fill=1)
    d.text((92, 54), "RESET", font=F_SMALL, fill=1)
    return img


def render_oled_off():
    """Unlit tinted dark OLED glass (#040608) with ultra-subtle micro-matrix."""
    out = Image.new("RGB", (W * SCALE, H * SCALE), OFF_GAP)
    d = ImageDraw.Draw(out)
    for y in range(H):
        y0 = y * SCALE
        y1 = y0 + SCALE - 1 - GAP
        for x in range(W):
            x0 = x * SCALE
            x1 = x0 + SCALE - 1 - GAP
            d.rectangle([x0, y0, x1, y1], fill=OFF_CELL)
    return out


def render_oled_texture(img):
    """Render 1-bit 128x64 bitmap into crisp 2048x1024 RGB emissive OLED matrix."""
    out = Image.new("RGB", (W * SCALE, H * SCALE), BG_GAP)
    d = ImageDraw.Draw(out)
    px = img.load()
    for y in range(H):
        on_col = YELLOW if y < 16 else CYAN
        y0 = y * SCALE
        y1 = y0 + SCALE - 1 - GAP
        for x in range(W):
            x0 = x * SCALE
            x1 = x0 + SCALE - 1 - GAP
            d.rectangle([x0, y0, x1, y1], fill=on_col if px[x, y] else BG_CELL)

    # Very subtle optical bloom around lit OLED sub-pixels, then re-stamp razor-sharp pixels
    glow = out.filter(ImageFilter.GaussianBlur(radius=5))
    out = Image.blend(out, glow, alpha=0.18)
    d2 = ImageDraw.Draw(out)
    for y in range(H):
        on_col = YELLOW if y < 16 else CYAN
        y0 = y * SCALE
        y1 = y0 + SCALE - 1 - GAP
        for x in range(W):
            if px[x, y]:
                x0 = x * SCALE
                x1 = x0 + SCALE - 1 - GAP
                d2.rectangle([x0, y0, x1, y1], fill=on_col)
    return out


def main():
    off_img = render_oled_off()
    off_path = OUT / "oled_off.png"
    off_img.save(off_path)
    print("Saved:", off_path, off_img.size)

    for name, fn in [
        ("oled_boot", screen_boot),
        ("oled_standby", screen_standby),
        ("oled_on", screen_on),
        ("oled_trip", screen_trip),
    ]:
        tex = render_oled_texture(fn())
        path = OUT / f"{name}.png"
        tex.save(path)
        print("Saved:", path, tex.size)


if __name__ == "__main__":
    main()
