#!/usr/bin/env python3
"""Tạo hình nền TV kiểu macOS: dương lịch, âm lịch (chuẩn Việt Nam, UTC+7), thời tiết Ninh Bình."""
import json, math, os, sys, time, urllib.request
from datetime import datetime, timezone, timedelta
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TZ = 7.0
LAT, LON, PLACE = 20.2506, 105.9745, "Ninh Bình"
W, H = 1920, 1080
OUT = sys.argv[1] if len(sys.argv) > 1 else "public/wallpaper.jpg"

# ---------- Âm lịch (thuật toán Hồ Ngọc Đức) ----------
def jd_from_date(dd, mm, yy):
    a = (14 - mm) // 12; y = yy + 4800 - a; m = mm + 12 * a - 3
    jd = dd + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045
    if jd < 2299161:
        jd = dd + (153 * m + 2) // 5 + 365 * y + y // 4 - 32083
    return jd

def new_moon(k):
    T = k / 1236.85; T2 = T * T; T3 = T2 * T; dr = math.pi / 180
    Jd1 = 2415020.75933 + 29.53058868 * k + 0.0001178 * T2 - 0.000000155 * T3
    Jd1 += 0.00033 * math.sin((166.56 + 132.87 * T - 0.009173 * T2) * dr)
    M = 359.2242 + 29.10535608 * k - 0.0000333 * T2 - 0.00000347 * T3
    Mpr = 306.0253 + 385.81691806 * k + 0.0107306 * T2 + 0.00001236 * T3
    F = 21.2964 + 390.67050646 * k - 0.0016528 * T2 - 0.00000239 * T3
    C1 = (0.1734 - 0.000393 * T) * math.sin(M * dr) + 0.0021 * math.sin(2 * dr * M)
    C1 += -0.4068 * math.sin(Mpr * dr) + 0.0161 * math.sin(dr * 2 * Mpr)
    C1 -= 0.0004 * math.sin(dr * 3 * Mpr)
    C1 += 0.0104 * math.sin(dr * 2 * F) - 0.0051 * math.sin(dr * (M + Mpr))
    C1 -= 0.0074 * math.sin(dr * (M - Mpr)) + 0.0004 * math.sin(dr * (2 * F + M))
    C1 -= 0.0004 * math.sin(dr * (2 * F - M)) + 0.0006 * math.sin(dr * (2 * F + Mpr))
    C1 += 0.0010 * math.sin(dr * (2 * F - Mpr)) + 0.0005 * math.sin(dr * (2 * Mpr + M))
    if T < -11:
        dt = 0.001 + 0.000839 * T + 0.0002261 * T2 - 0.00000845 * T3 - 0.000000081 * T * T3
    else:
        dt = -0.000278 + 0.000265 * T + 0.000262 * T2
    return Jd1 + C1 - dt

def sun_longitude(jdn):
    T = (jdn - 2451545.0) / 36525; T2 = T * T; dr = math.pi / 180
    M = 357.52910 + 35999.05030 * T - 0.0001559 * T2 - 0.00000048 * T * T2
    L0 = 280.46645 + 36000.76983 * T + 0.0003032 * T2
    DL = (1.914600 - 0.004817 * T - 0.000014 * T2) * math.sin(dr * M)
    DL += (0.019993 - 0.000101 * T) * math.sin(dr * 2 * M) + 0.000290 * math.sin(dr * 3 * M)
    L = (L0 + DL) * dr
    L -= math.pi * 2 * int(L / (math.pi * 2))
    return L

def get_sun_lon(day, tz): return int(sun_longitude(day - 0.5 - tz / 24) / math.pi * 6)
def get_new_moon_day(k, tz): return int(new_moon(k) + 0.5 + tz / 24)

def lunar_month11(yy, tz):
    off = jd_from_date(31, 12, yy) - 2415021
    k = int(off / 29.530588853)
    nm = get_new_moon_day(k, tz)
    if get_sun_lon(nm, tz) >= 9:
        nm = get_new_moon_day(k - 1, tz)
    return nm

def leap_month_offset(a11, tz):
    k = int((a11 - 2415021.076998695) / 29.530588853 + 0.5)
    i = 1; arc = get_sun_lon(get_new_moon_day(k + i, tz), tz)
    while True:
        last = arc; i += 1
        arc = get_sun_lon(get_new_moon_day(k + i, tz), tz)
        if not (arc != last and i < 14): break
    return i - 1

def solar_to_lunar(dd, mm, yy, tz=TZ):
    day = jd_from_date(dd, mm, yy)
    k = int((day - 2415021.076998695) / 29.530588853)
    ms = get_new_moon_day(k + 1, tz)
    if ms > day: ms = get_new_moon_day(k, tz)
    a11 = lunar_month11(yy, tz); b11 = a11
    if a11 >= ms:
        ly = yy; a11 = lunar_month11(yy - 1, tz)
    else:
        ly = yy + 1; b11 = lunar_month11(yy + 1, tz)
    ld = day - ms + 1
    diff = int((ms - a11) / 29)
    leap = False; lm = diff + 11
    if b11 - a11 > 365:
        lo = leap_month_offset(a11, tz)
        if diff >= lo:
            lm = diff + 10
            if diff == lo: leap = True
    if lm > 12: lm -= 12
    if lm >= 11 and diff < 4: ly -= 1
    return ld, lm, ly, leap

CAN = ["Giáp","Ất","Bính","Đinh","Mậu","Kỷ","Canh","Tân","Nhâm","Quý"]
CHI = ["Tý","Sửu","Dần","Mão","Thìn","Tỵ","Ngọ","Mùi","Thân","Dậu","Tuất","Hợi"]
def can_chi_year(y): return f"{CAN[(y + 6) % 10]} {CHI[(y + 8) % 12]}"
def can_chi_day(jd): return f"{CAN[(jd + 9) % 10]} {CHI[(jd + 1) % 12]}"
THANG = ["Giêng","Hai","Ba","Tư","Năm","Sáu","Bảy","Tám","Chín","Mười","Một","Chạp"]
THU = ["Thứ Hai","Thứ Ba","Thứ Tư","Thứ Năm","Thứ Sáu","Thứ Bảy","Chủ Nhật"]

# ---------- Thời tiết (Open-Meteo, không cần API key) ----------
WMO = {0:"Trời quang",1:"Ít mây",2:"Có mây",3:"Nhiều mây",45:"Sương mù",48:"Sương mù",
       51:"Mưa phùn nhẹ",53:"Mưa phùn",55:"Mưa phùn dày",61:"Mưa nhỏ",63:"Mưa vừa",65:"Mưa to",
       80:"Mưa rào nhẹ",81:"Mưa rào",82:"Mưa rào mạnh",95:"Dông",96:"Dông, mưa đá",99:"Dông, mưa đá"}
def _fetch(url):
    for lan in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "tv-wallpaper/1.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.load(r)
        except Exception as e:
            print("Weather retry", lan + 1, url.split("/")[2], e, file=sys.stderr)
            time.sleep(3)
    return None

def _open_meteo():
    d = _fetch(f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}"
               "&current=temperature_2m,relative_humidity_2m,weather_code"
               "&daily=temperature_2m_max,temperature_2m_min&timezone=Asia%2FBangkok&forecast_days=1")
    if not d: return None
    c = d["current"]
    return {"t": round(c["temperature_2m"]), "h": c["relative_humidity_2m"],
            "desc": WMO.get(c["weather_code"], ""),
            "max": round(d["daily"]["temperature_2m_max"][0]),
            "min": round(d["daily"]["temperature_2m_min"][0])}

def _wttr():
    d = _fetch("https://wttr.in/Ninh%20Binh?format=j1&lang=vi")
    if not d: return None
    c, t = d["current_condition"][0], d["weather"][0]
    desc = (c.get("lang_vi") or c.get("weatherDesc") or [{"value": ""}])[0]["value"].strip()
    return {"t": int(c["temp_C"]), "h": int(c["humidity"]), "desc": desc[:1].upper() + desc[1:],
            "max": int(t["maxtempC"]), "min": int(t["mintempC"])}

def get_weather():
    cache = "weather_cache.json"
    if os.path.exists(cache):
        try:
            return json.load(open(cache))
        except Exception:
            pass
    w = None
    for src in (_open_meteo, _wttr):
        try:
            w = src()
        except Exception as e:
            print("Weather error:", src.__name__, e, file=sys.stderr)
        if w: break
    if w: json.dump(w, open(cache, "w"))
    return w

# ---------- Vẽ ----------
def font(weight, size):
    for p in [f"/usr/share/fonts/opentype/inter/Inter-{weight}.otf",
              f"/usr/share/fonts/truetype/inter/Inter-{weight}.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def background():
    im = Image.new("RGB", (W, H), (40, 30, 90)); d = ImageDraw.Draw(im)
    for x, y, r, c in [(400,300,550,(120,60,200)),(1500,250,500,(240,110,140)),
                       (1100,850,600,(40,90,220)),(200,950,400,(250,160,90))]:
        d.ellipse((x-r, y-r, x+r, y+r), fill=c)
    im = im.resize((W//8, H//8)).filter(ImageFilter.GaussianBlur(20)).resize((W, H), Image.BICUBIC)
    shade = Image.linear_gradient("L").rotate(90).resize((W, H)).point(lambda v: int((255 - v) * 0.45))
    return Image.composite(Image.new("RGB", (W, H)), im, shade)

def main():
    now = datetime.now(timezone(timedelta(hours=TZ)))
    dd, mm, yy = now.day, now.month, now.year
    ld, lm, ly, leap = solar_to_lunar(dd, mm, yy)
    jd = jd_from_date(dd, mm, yy)
    w = get_weather()

    thang = ("nhuận " if leap else "") + THANG[lm - 1]
    lines = [
        (f"{THU[now.weekday()]}, {dd} tháng {mm}, {yy}", font("SemiBold", 34), (255, 255, 255, 255)),
        (f"Âm lịch {ld} tháng {thang} · Ngày {can_chi_day(jd)} · Năm {can_chi_year(ly)}", font("Regular", 24), (255, 255, 255, 215)),
    ]
    if w:
        lines.append((f"{PLACE} {w['t']}°C · {w['desc']} · {w['min']}–{w['max']}° · Ẩm {w['h']}%", font("Regular", 24), (255, 255, 255, 215)))

    im = background().convert("RGBA")
    probe = ImageDraw.Draw(im)
    x0, y0, gap, pad = 70, 40, 10, 22
    widths = [probe.textbbox((0, 0), t, font=f)[2] for t, f, _ in lines]
    heights = [probe.textbbox((0, 0), t, font=f)[3] for t, f, _ in lines]
    box_w = max(widths) + pad * 2
    box_h = sum(heights) + gap * (len(lines) - 1) + pad * 2
    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(panel).rounded_rectangle((x0 - pad, y0 - pad, x0 - pad + box_w, y0 - pad + box_h), 22, fill=(0, 0, 0, 70))
    im = Image.alpha_composite(im, panel)
    d = ImageDraw.Draw(im)
    y = y0
    for (t, f, c), h in zip(lines, heights):
        d.text((x0, y), t, font=f, fill=c)
        y += h + gap

    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    im.convert("RGB").save(OUT, quality=90)
    print("OK:", OUT, now.isoformat(), (ld, lm, ly, leap), w)

if __name__ == "__main__":
    main()
