import io, math, os, requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
BASE = os.path.dirname(os.path.abspath(__file__))
PAIR_BG = os.path.join(BASE, "assets", "pair_bg.jpg")

ddef _font(size, bold=True):
    names = (
        "arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ) if bold else (
        "arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    )
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()

def _rounded_square_avatar(url, size, radius):
    try:
        img = Image.open(io.BytesIO(requests.get(url, timeout=15).content)).convert("RGBA")
    except Exception:
        img = Image.new("RGBA", (size, size), (70, 70, 85, 255))
    side = min(img.size)
    img = img.crop(((img.width - side) // 2, (img.height - side) // 2,
                    (img.width + side) // 2, (img.height + side) // 2)).resize((size, size))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    img.putalpha(mask)
    # সাদা premium বর্ডার
    border = size + 16
    out = Image.new("RGBA", (border, border), (0, 0, 0, 0))
    bm = Image.new("L", (border, border), 0)
    ImageDraw.Draw(bm).rounded_rectangle((0, 0, border - 1, border - 1), radius=radius + 8, fill=255)
    out.paste((255, 255, 255, 235), (0, 0), bm)
    out.paste(img, (8, 8), img)
    return out

def _background():
    bg = Image.open(PAIR_BG).convert("RGB")
    scale = max(W / bg.width, H / bg.height)
    bg = bg.resize((int(bg.width * scale), int(bg.height * scale)))
    x, y = (bg.width - W) // 2, (bg.height - H) // 2
    return bg.crop((x, y, x + W, y + H))

def pair_card(boy_url, girl_url, boy_name, girl_name, percent, out_path):
    canvas = _background().convert("RGBA")
    # নিচে ডার্ক গ্রেডিয়েন্ট যাতে লেখা পড়া যায়
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for y in range(H // 2, H):
        a = int(170 * (y - H // 2) / (H // 2))
        sd.line([(0, y), (W, y)], fill=(0, 0, 0, a))
    canvas = Image.alpha_composite(canvas, shade)

    boy = _rounded_square_avatar(boy_url, 300, 60)
    girl = _rounded_square_avatar(girl_url, 300, 60)
    canvas.alpha_composite(boy, (300, 40))
    canvas.alpha_composite(girl, (1290, 120))

    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((760, 60, 1160, 230), radius=40, fill=(20, 10, 30, 190),
                        outline=(255, 120, 170, 255), width=4)
    d.text((960, 110), f"{percent}%", font=_font(92), fill=(255, 255, 255), anchor="mm")
    d.text((960, 200), "LOVE MATCH", font=_font(30, False), fill=(255, 170, 200), anchor="mm")
    d.text((960, 520), "❤", font=_font(120), fill=(255, 70, 120), anchor="mm")
    d.rounded_rectangle((120, 900, 800, 1000), radius=30, fill=(0, 0, 0, 170))
    d.text((460, 950), boy_name[:20], font=_font(56), fill=(190, 225, 255), anchor="mm")
    d.rounded_rectangle((1120, 900, 1800, 1000), radius=30, fill=(0, 0, 0, 170))
    d.text((1460, 950), girl_name[:20], font=_font(56), fill=(255, 200, 225), anchor="mm")
    canvas.convert("RGB").save(out_path, "PNG")
    return out_path

def _ff(size, bold=True):
    return _font(size, bold)

def _dial(d, cx, cy, r, pct, color, value_text, S):
    """Premium tick dial: 72টা tick, pct অনুযায়ী রঙিন হয়।"""
    ticks = 72
    lit = int(ticks * max(0, min(pct, 100)) / 100)
    for i in range(ticks):
        ang = math.radians(-90 + i * 360 / ticks)
        r1, r2 = r - 34 * S, r - 8 * S
        x1, y1 = cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)
        x2, y2 = cx + r2 * math.cos(ang), cy + r2 * math.sin(ang)
        col = color if i < lit else (48, 52, 68)
        d.line([(x1, y1), (x2, y2)], fill=col, width=6 * S)
    d.text((cx, cy), value_text, font=_ff(105 * S), fill=color, anchor="mm")

def ping_card(cpu, temp, mem_pct, mem_used, mem_total, footer, mentions_names, out_path):
    S = 2
    W2, H2 = 1920 * S, 1080 * S
    img = Image.new("RGB", (W2, H2), (19, 21, 33))
    d = ImageDraw.Draw(img)
    d.text((200 * S, 170 * S), "Performance", font=_ff(70 * S), fill=(255, 255, 255))
    d.text((200 * S, 262 * S), "See your device's current performance", font=_ff(36 * S, False), fill=(150, 155, 175))

    cy, r = 560 * S, 230 * S
    cols = [520, 960, 1400]
    red, green, orange = (235, 70, 70), (60, 200, 120), (255, 170, 40)

    # CPU Load
    _dial(d, cols[0] * S, cy, r, cpu, red, f"{cpu:.0f}%", S)
    cpu_status = "High" if cpu >= 80 else "Medium" if cpu >= 40 else "Good"
    # CPU Temp
    if temp is None:
        _dial(d, cols[1] * S, cy, r, 0, green, "N/A", S)
        temp_status = "N/A"
    else:
        _dial(d, cols[1] * S, cy, r, min(temp, 100), green, f"{temp:.1f}°", S)
        temp_status = "Good" if temp < 60 else "Warm" if temp < 80 else "Hot"
    # Memory
    _dial(d, cols[2] * S, cy, r, mem_pct, orange, f"{mem_pct:.0f}%", S)

    labels = [("CPU Load", cpu_status), ("CPU Temp", temp_status),
              ("Memory", f"{mem_used:.1f} GB / {mem_total:.2f} GB")]
    for cx, (name, status) in zip(cols, labels):
        d.text((cx * S, 860 * S), name, font=_ff(40 * S, False), fill=(170, 175, 195), anchor="mm")
        d.text((cx * S, 925 * S), status, font=_ff(38 * S), fill=(255, 255, 255), anchor="mm")

    d.line([(200 * S, 990 * S), (1720 * S, 990 * S)], fill=(45, 48, 65), width=2 * S)
    d.text((200 * S, 1025 * S), footer, font=_ff(30 * S, False), fill=(120, 125, 145))

    img = img.resize((1920, 1080), Image.LANCZOS)
    img.save(out_path, "PNG")
    return out_path
