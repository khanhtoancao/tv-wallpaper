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
    big, small = mw.font("SemiBold", 46), mw.font("Regular", 30)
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
    le = le_lines(small, (255, 215, 120, 255), soft)
    if le: lines += [("", small, soft)] + le
    return lines

LE_DUONG = {(1, 1): "Tết Dương lịch", (9, 1): "Ngày Học sinh – Sinh viên", (3, 2): "Ngày thành lập Đảng",
    (14, 2): "Lễ Tình nhân", (27, 2): "Ngày Thầy thuốc Việt Nam", (8, 3): "Quốc tế Phụ nữ",
    (26, 3): "Ngày thành lập Đoàn", (30, 4): "Ngày Giải phóng miền Nam", (1, 5): "Quốc tế Lao động",
    (19, 5): "Ngày sinh Bác Hồ", (1, 6): "Quốc tế Thiếu nhi", (28, 6): "Ngày Gia đình Việt Nam",
    (27, 7): "Ngày Thương binh – Liệt sĩ", (19, 8): "Cách mạng tháng Tám", (2, 9): "Quốc khánh",
    (10, 10): "Giải phóng Thủ đô", (13, 10): "Ngày Doanh nhân Việt Nam", (20, 10): "Ngày Phụ nữ Việt Nam",
    (20, 11): "Ngày Nhà giáo Việt Nam", (22, 12): "Ngày Quân đội Nhân dân", (24, 12): "Đêm Giáng sinh",
    (25, 12): "Lễ Giáng sinh"}
LE_AM = {(1, 1): "Tết Nguyên Đán", (2, 1): "Mùng 2 Tết", (3, 1): "Mùng 3 Tết", (15, 1): "Rằm tháng Giêng",
    (3, 3): "Tết Hàn thực", (10, 3): "Giỗ Tổ Hùng Vương", (15, 4): "Lễ Phật đản", (5, 5): "Tết Đoan ngọ",
    (15, 7): "Lễ Vu Lan", (15, 8): "Tết Trung thu", (23, 12): "Ông Công Ông Táo"}

def le_ngay(d):
    """Danh sách ngày lễ của ngày d (date), kèm cờ 'lớn' (không tính mùng 1/rằm thường)."""
    ld, lm, ly, leap = mw.solar_to_lunar(d.day, d.month, d.year)
    out = []
    if (d.day, d.month) in LE_DUONG: out.append(LE_DUONG[(d.day, d.month)])
    if not leap and (ld, lm) in LE_AM: out.append(LE_AM[(ld, lm)])
    if lm == 12 and not leap:
        n = d + timedelta(days=1)
        if mw.solar_to_lunar(n.day, n.month, n.year)[:2] == (1, 1): out.append("Giao thừa")
    lon = list(out)
    if not out and ld == 1: out.append("Mùng 1 âm lịch")
    if not out and ld == 15: out.append("Rằm âm lịch")
    return out, lon

def le_lines(small, gold, soft):
    today = datetime.now(timezone(timedelta(hours=mw.TZ))).date()
    lines = []
    hn, _ = le_ngay(today)
    if hn: lines += [("Hôm nay:", small, gold), (", ".join(hn), small, gold)]
    for k in range(1, 120):
        d = today + timedelta(days=k)
        _, lon = le_ngay(d)
        if lon:
            lines.append(("Sắp tới: " + lon[0], small, soft))
            lines.append((f"{d.day}/{d.month} · còn {k} ngày", small, soft))
            break
    return lines

GIO_HD = ["110100101100", "001101001011", "110011010010", "101100110100", "001011001101", "010010110011"]
KHUNG = ["23–1h", "1–3h", "3–5h", "5–7h", "7–9h", "9–11h", "11–13h", "13–15h", "15–17h", "17–19h", "19–21h", "21–23h"]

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
    im = panel(im, lines, 60, 50)
    im = panel(im, gio, 50, 210, right=True)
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
