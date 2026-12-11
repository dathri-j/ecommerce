"""Generates clean product illustrations with Pillow so the demo store has images without any downloads."""
import io
from PIL import Image, ImageDraw, ImageFont

S = 640
COLORS = {"Black": "#2b2d33", "White": "#f2f2f2", "Blue": "#3b6fd4", "Red": "#d64545", "Grey": "#8a8f98",
          "Green": "#3f9d68", "Navy": "#1f3a6b", "Silver": "#c3c8d0", "Brown": "#8b5e3c", "Pink": "#e58fb1",
          "Yellow": "#e8bf3b", "Orange": "#e8833b", "Purple": "#7a5bd1", "Beige": "#d8c3a5"}
BG = {"Clothing": ("#e8eeff", "#cfd9ff"), "Footwear": ("#ffe9e3", "#ffd0c4"), "Electronics": ("#e4f6ff", "#c3e6fb"),
      "Home & Kitchen": ("#effbe9", "#d6f0c8"), "Accessories": ("#fff5dd", "#ffe6a8"), "Sports": ("#f1e8ff", "#dccaff")}


def _font(size):
    try: return ImageFont.load_default(size=size)
    except TypeError: return ImageFont.load_default()


def _shade(hex_, f):
    h = hex_.lstrip("#"); r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(c * f))) for c in (r, g, b))


def _shape(d, kind, c):
    o = _shade(c, 0.7); hi = _shade(c, 1.15)
    if kind == "tshirt":
        d.polygon([(190,170),(260,130),(300,160),(340,160),(380,130),(450,170),(520,250),(465,285),(430,255),(430,500),(210,500),(210,255),(175,285),(120,250)], fill=c, outline=o, width=6)
        d.arc((290,130,350,190), 0, 180, fill=o, width=6)
    elif kind == "jeans":
        d.polygon([(220,130),(420,130),(450,510),(350,510),(320,260),(290,510),(190,510)], fill=c, outline=o, width=6)
        d.line([(220,170),(420,170)], fill=o, width=5); d.line([(320,170),(320,260)], fill=o, width=4)
    elif kind == "hoodie":
        d.polygon([(200,160),(270,130),(370,130),(440,160),(520,300),(470,330),(440,290),(440,500),(200,500),(200,290),(170,330),(120,300)], fill=c, outline=o, width=6)
        d.ellipse((270,120,370,200), fill=hi, outline=o, width=5); d.rectangle((250,380,390,440), outline=o, width=5)
    elif kind == "shoe":
        d.polygon([(110,380),(170,250),(250,240),(300,300),(420,330),(530,380),(540,440),(110,440)], fill=c, outline=o, width=6)
        d.rectangle((110,440,540,470), fill="#f5f5f5", outline=o, width=5)
        for x in (250,290,330): d.line([(x,270),(x+30,310)], fill="#ffffff", width=6)
    elif kind == "watch":
        d.rounded_rectangle((270,90,370,240), 20, fill=_shade(c,0.6), outline=o, width=5)
        d.rounded_rectangle((270,400,370,550), 20, fill=_shade(c,0.6), outline=o, width=5)
        d.ellipse((205,225,435,415), fill=c, outline=o, width=7); d.ellipse((225,245,415,395), fill="#10131a")
        d.line([(320,320),(320,265)], fill="#fff", width=6); d.line([(320,320),(365,335)], fill="#fff", width=6)
    elif kind == "earbuds":
        for x in (230, 410):
            d.ellipse((x-55,230,x+55,340), fill=c, outline=o, width=6); d.rounded_rectangle((x-18,320,x+18,470), 18, fill=c, outline=o, width=6)
    elif kind == "headphones":
        d.arc((170,110,470,420), 180, 360, fill=o, width=22)
        for x in (160, 480): d.rounded_rectangle((x-45,300,x+45,450), 28, fill=c, outline=o, width=6)
    elif kind == "speaker":
        d.rounded_rectangle((200,170,440,480), 40, fill=c, outline=o, width=6)
        d.ellipse((250,240,390,380), fill=_shade(c,0.6), outline=o, width=5); d.ellipse((290,400,350,440), fill=_shade(c,0.6))
    elif kind == "bottle":
        d.rounded_rectangle((290,110,350,170), 8, fill=o); d.rounded_rectangle((250,160,390,520), 40, fill=c, outline=o, width=6)
        d.rectangle((250,290,390,370), fill=hi)
    elif kind == "mug":
        d.rounded_rectangle((190,200,420,470), 30, fill=c, outline=o, width=6); d.arc((380,250,500,400), 270, 90, fill=o, width=22)
    elif kind == "backpack":
        d.rounded_rectangle((200,150,440,500), 70, fill=c, outline=o, width=6); d.arc((250,90,390,200), 180, 360, fill=o, width=14)
        d.rounded_rectangle((240,340,400,460), 25, fill=hi, outline=o, width=5); d.line([(240,260),(400,260)], fill=o, width=5)
    elif kind == "lamp":
        d.polygon([(230,130),(410,130),(460,300),(180,300)], fill=c, outline=o, width=6)
        d.rectangle((312,300,328,470), fill=o); d.ellipse((240,460,400,500), fill=o)
    elif kind == "ball":
        d.ellipse((160,160,480,480), fill=c, outline=o, width=7); d.arc((160,160,480,480), 60, 120, fill=o, width=5)
        d.line([(160,320),(480,320)], fill=o, width=5); d.arc((220,160,420,480), 270, 90, fill=o, width=5)
    elif kind == "sunglasses":
        for x in (225, 415): d.ellipse((x-95,250,x+95,370), fill=c, outline=o, width=7)
        d.line([(320,300),(320,300)], fill=o, width=8); d.arc((285,265,355,325), 200, 340, fill=o, width=7)
    elif kind == "cap":
        d.pieslice((170,170,470,470), 180, 360, fill=c, outline=o, width=6); d.rounded_rectangle((120,318,520,350), 14, fill=hi, outline=o, width=5)
    else:  # generic box
        d.rounded_rectangle((190,190,450,450), 30, fill=c, outline=o, width=6)


def make_image(kind, color_name, category, label):
    top, bot = BG.get(category, ("#eef", "#dde"))
    img = Image.new("RGB", (S, S)); px = ImageDraw.Draw(img)
    t = [int(top[i:i + 2], 16) for i in (1, 3, 5)]; b = [int(bot[i:i + 2], 16) for i in (1, 3, 5)]
    for y in range(S):
        px.line([(0, y), (S, y)], fill=tuple(int(t[k] + (b[k] - t[k]) * y / S) for k in range(3)))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse((150, 520, 490, 570), fill=(0, 0, 0, 40))
    _shape(d, kind, COLORS.get(color_name, "#6b7bd6"))
    f = _font(30); w = d.textlength(label, font=f)
    d.text(((S - w) / 2, 585), label, fill="#2b2d33", font=f)
    buf = io.BytesIO(); img.save(buf, "WEBP", quality=82); return buf.getvalue()
