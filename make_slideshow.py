#!/usr/bin/env python3
"""Video trình chiếu: mỗi ảnh 1 phút, có khung dương lịch, âm lịch, thời tiết ở nền mờ bên trái."""
import glob, os, subprocess, sys, zipfile
from datetime import datetime, timezone, timedelta
from PIL import Image, ImageDraw
import make_wallpaper as mw

PER = 60
OUT = sys.argv[1] if len(sys.argv) > 1 else "public/slideshow.mp4"

def info_lines():
    now = datetime.now(timezone(timedelta(hours=mw.TZ)))
    dd, mm, yy = now.day, now.month, now.year
    ld, lm, ly, leap = mw.solar_to_lunar(dd, mm, yy)
    jd = mw.jd_from_date(dd, mm, yy)
    w = mw.get_weather()
    thang = ("nhuận " if leap else "") + mw.THANG[lm - 1]
    big, small = mw.font("SemiBold", 40), mw.font("Regular", 26)
    white, soft = (255, 255, 255, 255), (255, 255, 255, 225)
    lines = [(mw.THU[now.weekday()], big, white),
             (f"{dd} tháng {mm}, {yy}", big, white),
             ("", small, soft),
             (f"Âm lịch: {ld} tháng {thang}", small, soft),
             (f"Ngày {mw.can_chi_day(jd)} · Năm {mw.can_chi_year(ly)}", small, soft)]
    if w:
        lines += [("", small, soft),
                  (f"{mw.PLACE} {w['t']}°C · {w['desc']}", small, soft),
                  (f"{w['min']}–{w['max']}° · Độ ẩm {w['h']}%", small, soft)]
    return lines

GIO_HD = ["110100101100", "001101001011", "110011010010", "101100110100", "001011001101", "010010110011"]
KHUNG = ["23–1", "1–3", "3–5", "5–7", "7–9", "9–11", "11–13", "13–15", "15–17", "17–19", "19–21", "21–23"]

def gio_lines():
    now = datetime.now(timezone(timedelta(hours=mw.TZ)))
    jd = mw.jd_from_date(now.day, now.month, now.year)
    pat = GIO_HD[((jd + 1) % 12) % 6]
    tot = [f"{mw.CHI[i]} ({KHUNG[i]})" for i in range(12) if pat[i] == "1"]
    xau = [f"{mw.CHI[i]} ({KHUNG[i]})" for i in range(12) if pat[i] == "0"]
    head, small = mw.font("SemiBold", 28), mw.font("Regular", 24)
    green, red, soft = (170, 255, 190, 255), (255, 185, 175, 255), (255, 255, 255, 225)
    return [("Giờ hoàng đạo (tốt)", head, green),
            (" · ".join(tot[:3]), small, soft), (" · ".join(tot[3:]), small, soft),
            ("", small, soft),
            ("Giờ hắc đạo (xấu)", head, red),
            (" · ".join(xau[:3]), small, soft), (" · ".join(xau[3:]), small, soft)]

def panel(im, lines, x0, y0, right=False):
    probe = ImageDraw.Draw(im)
    gap, pad = 8, 26
    hs = [probe.textbbox((0, 0), t or "A", font=f)[3] // (2 if not t else 1) for t, f, _ in lines]
    ws = [probe.textbbox((0, 0), t, font=f)[2] if t else 0 for t, f, _ in lines]
    bw, bh = max(ws) + pad * 2, sum(hs) + gap * (len(lines) - 1) + pad * 2
    if right: x0 = im.width - x0 - bw + pad
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle((x0 - pad, y0 - pad, x0 - pad + bw, y0 - pad + bh), 24, fill=(0, 0, 0, 90))
    im = Image.alpha_composite(im, layer)
    d = ImageDraw.Draw(im); y = y0
    for (t, f, c), h in zip(lines, hs):
        if t: d.text((x0, y), t, font=f, fill=c)
        y += h + gap
    return im

def stamp(path, lines, gio, out):
    im = Image.open(path).convert("RGB").resize((1920, 1080)).convert("RGBA")
    im = panel(im, lines, 70, 50)
    im = panel(im, gio, 70, 130, right=True)
    im.convert("RGB").save(out, quality=90)

def main():
    for z in glob.glob("photos/*.zip"):
        zipfile.ZipFile(z).extractall("photos")
    photos = sorted(glob.glob("photos/*.jpg"))
    if not photos: sys.exit("Khong co anh trong thu muc photos/")
    lines = info_lines()
    gio = gio_lines()
    os.makedirs("frames", exist_ok=True)
    with open("frames/list.txt", "w") as lst:
        for i, p in enumerate(photos):
            f = f"f_{i:02d}.jpg"; stamp(p, lines, gio, "frames/" + f)
            lst.write(f"file '{f}'\nduration {PER}\n")
        lst.write(f"file '{f}'\n")
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "concat", "-safe", "0", "-i", "frames/list.txt",
                    "-vf", "fps=1,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "20", "-tune", "stillimage", "-g", "60", "-movflags", "+faststart", "-an",
                    "-t", str(PER * len(photos)),
                    os.path.abspath(OUT)], check=True)
    print("OK:", OUT, os.path.getsize(OUT) // 1024, "KB")

if __name__ == "__main__":
    main()
