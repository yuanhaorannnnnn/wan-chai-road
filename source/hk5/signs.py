"""Purpose-drawn bilingual street graphics. Fictional shops, no photographs or trademark art."""

from __future__ import annotations
from functools import lru_cache
from dataclasses import dataclass
from PIL import Image, ImageFont, ImageDraw
from math import cos, sin, pi

# one address sequence per lot, from the pedestrian facing each shop.
DIRECTORY = """ 
裕成五金/YUE SHING HARDWARE/hard/6;蓮華茶莊/LOTUS TEA HOUSE/tea/5;永昇書報/WING SING PRESS/store/2
昌盛鮮果/SHING KEE FRUIT/fruit/4;南洋辦館/NAM YEUNG STORE/store/0;源記粉麵/YUEN KEE NOODLES/food/8
新都冰室/NEW CAPITAL CAFE/food/3;華信藥房/WAH SHUN DISPENSARY/rx/0
同益士多/TUNG YICK/store/3;小滿花舍/FULL BLOOM/flower/11
景明中心/KING MING CENTRE/hall/9;耀華銀行/YIU WAH BANK/bank/1;藍山咖啡/BLUE HILL/tea/10
德輔皮鞋/TAK FOO SHOES/optic/2;遠東旅運/FAR EAST TRAVEL/office/7
明興燒臘/MING HING ROAST/food/8
翠竹花店/BAMBOO FLORAL/flower/0
海聯大廈/HARBOUR UNION/hall/10;信昌押行/SHUN CHEONG PAWN/bank/5;百味廚房/PAK MEI KITCHEN/food/1
蘭亭茶室/ORCHID TEA/tea/11;森記水果/SUM KEE FRUIT/fruit/4;宏利雜貨/WANG LEE STORE/store/3
鴻運餅家/HUNG WAN BAKERY/food/1;利發電器/LEE FAT ELECTRIC/hard/7;榮記藥材/WING KEE HERBS/rx/5
安樂樓/ON LOK BUILDING/hall/9;明達洗衣/MING TAT LAUNDRY/laundry/6;華南文具/WAH NAM STATIONERY/store/2
萬豐參茸/MAN FUNG GINSENG/rx/5;春生堂/CHUN SANG TONG/rx/0;和記車房/WO KEE MOTORS/shutter/6
金鳳茶餐廳/GOLDEN PHOENIX/food/3;順景果欄/SHUN KING FRUIT/fruit/4;美華印務/MEI WAH PRINT/office/1
城市眼鏡/CITY OPTICAL/optic/10;嘉年華商場/CARNIVAL PLAZA/hall/7;曙光琴行/MORNING MUSIC/office/9
文信銀行/MAN SHUN BANK/bank/0;北辰藥業/NORTH STAR/rx/2
盛記粥店/SHING KEE CONGEE/food/8;偉業水電/WAI YIP/hard/6
康和大藥房/HONG WO DISPENSARY/rx/1
百利中心/PAK LEE CENTRE/hall/10;華林銀行/WAH LAM BANK/bank/1;日昇窗簾/YAT SING/office/11
華富大廈/WAH FU BUILDING/hall/9;合成攝影/HOP SHING PHOTO/optic/8
雲海酒店/CLOUD HARBOUR HOTEL/hotel/5;天星旅行社/STAR TRAVEL/office/2;清風茶館/BREEZE TEA/tea/0
雙喜辦館/DOUBLE HAPPINESS/store/8;阿娟菜檔/KUEN'S MARKET/fruit/4
南記水電/NAM KEE/hard/6;信記電器/SHUN KEE ELECTRIC/hard/0;立新鎖業/LAP SUN LOCKS/shutter/2
錦華大酒樓/KAM WAH RESTAURANT/food/5;華興洋服/WAH HING TAILOR/office/9
永泰商業大廈/WING TAI COMMERCIAL/hall/1;明記電腦/MING KEE DIGITAL/hard/7
一盅兩件/YAT CHUNG/food/0;新新花藝/SUN SUN FLORIST/flower/11;上海理髮/SHANGHAI BARBER/optic/1
德昌辦館/TAK CHEONG STORE/store/6;青葉藥房/GREEN LEAF/rx/0;華輝洗衣/WAH FAI/laundry/7
長春涼茶/CHEUNG CHUN TEA/tea/3;昌記製衣/CHEONG KEE/shutter/4
新光冰廳/SUN KWONG CAFE/food/1;富榮蔘茸/FOO WING HERBS/rx/8
東亞中心/EASTERN CENTRE/hall/9;昇達銀行/SING TAT BANK/bank/0;俊賢眼鏡/CHUN YIN OPTICAL/optic/2
麗華照相/LAI WAH STUDIO/optic/1;海記鮮果/HOI KEE/fruit/4;德興粥麵/TAK HING/food/3
新華書店/SUN WAH BOOKS/store/0;信成皮具/SHUN SHING/office/5;惠民藥房/WAI MAN/rx/8
蘭苑酒店/ORCHID COURT HOTEL/hotel/9;金匯找換/GOLDEN EXCHANGE/bank/4
雲閣餐廳/CLOUD COURT/food/5;碧海旅行/BLUE SEA TOURS/office/7;三和洋行/SAM WO STORE/store/0
同昌食堂/TUNG CHEONG/food/6;東方珠寶/ORIENT JEWELLERY/optic/5;樂文書局/LOK MAN/store/8
麗晶中心/REGENT CENTRE/hall/10;安順保險/ON SHUN INSURANCE/office/2;太平鐘錶/TAI PING WATCH/optic/6
港島藥業/ISLAND PHARMACY/rx/0;德記燒味/TAK KEE ROAST/food/1;春日花舍/SPRING FLORAL/flower/11
"""
PALETTE = [
    ("125b4d", "f7f5db", "e59f44"),
    ("a01d19", "ffefd4", "efaf44"),
    ("244666", "eeeed2", "f38e4a"),
    ("eddfb5", "9c2b21", "21524a"),
    ("efbf45", "852817", "206f4e"),
    ("702422", "fbce71", "edd5ac"),
    ("e6e3d6", "243f52", "aa2b1c"),
    ("196889", "fefadf", "a4dfd4"),
    ("f0d8b5", "a61e0f", "123a39"),
    ("332c28", "dabb81", "ac7746"),
    ("263c41", "dedbc5", "9e9565"),
    ("667450", "f7e5c7", "d79385"),
]


@dataclass
class Brand:
    name: str
    english: str
    kind: str
    palette: int
    id: int

    def __post_init__(self):
        self.bg, self.fg, self.ac = PALETTE[self.palette]
        self.seed = 71711 + self.id * 701
        self.classic = self.palette in [3, 5, 8, 9, 11] or self.kind in (
            "food",
            "tea",
            "flower",
        )
        self.font = (
            "kai"
            if self.classic and self.id % 3
            else "ming"
            if self.classic
            else "sans"
        )
        self.euro = "roman" if self.classic else "cond"
        self.day = self.id * 3 % 28 + 1
        self.slogan = {
            "food": "早  茶 ・ 午  市 ・ 晚  飯",
            "rx": "中 西 藥 品 ・ 正 貨 保 證",
            "optic": "精 工 細 作",
            "hall": "商 業 大 廈",
            "hard": "水 電 工 程 ‧ 五 金 零 售",
            "store": "批 發 ・ 零 售",
            "laundry": "乾 洗 ・ 濕 洗 ・ 熨 衣",
            "tea": "茗 茶 ・ 茶 具",
            "fruit": "時 令 鮮 果",
            "flower": "鮮 花 ・ 盆 景",
            "office": "服 務 多 年",
            "hotel": "歡 迎 光 臨",
            "bank": "外 幣 兌 換",
            "shutter": "承 接 工 程",
        }[self.kind]


STORES = {}
for i, r in enumerate(DIRECTORY.strip().splitlines()):
    STORES[i] = []
    for j, k in enumerate(r.split(";")):
        name, en, kind, p = k.split("/")
        STORES[i].append(Brand(name, en, kind, int(p), i * 4 + j))


@lru_cache(maxsize=256)
def font(face, size):
    lib = "/usr/share/fonts/truetype/liberation/Liberation"
    noto = "/usr/share/fonts/opentype/noto/Noto"
    f, idx = {
        "roman": (lib + "Serif-Bold.ttf", 0),
        "cond": (lib + "SansNarrow-Bold.ttf", 0),
        "en": (lib + "Sans-Bold.ttf", 0),
        "enr": (lib + "Sans-Regular.ttf", 0),
        "italic": (lib + "Sans-BoldItalic.ttf", 0),
        "ming": (noto + "SerifCJK-Black.ttc", 4),
        "kai": ("/usr/share/fonts/truetype/arphic/ukai.ttc", 1),
        "sans": (noto + "SansCJK-Black.ttc", 4),
        "regular": (noto + "SansCJK-Regular.ttc", 4),
    }[face]
    return ImageFont.truetype(f, int(size), index=idx)


def col(c):
    return "#" + c if isinstance(c, str) and not c.startswith("#") else c


def typeset(im, xywh, words, color, face="sans", stroke=0, line=None, stretch=True):
    x, y, w, h = [round(v) for v in xywh]
    f = font(face, round(max(24, min(152, h * 1.33))))
    bounds = f.getbbox(words, stroke_width=stroke)
    if (bounds[2] - bounds[0]) == 0 or w <= 0 or h <= 0:
        return
    tile = Image.new("RGBA", (bounds[2] - bounds[0] + 2, bounds[3] - bounds[1] + 2))
    ImageDraw.Draw(tile).text(
        (1 - bounds[0], 1 - bounds[1]),
        words,
        font=f,
        fill=col(color),
        stroke_width=stroke,
        stroke_fill=col(line or color),
    )
    if not stretch:
        w0 = w
        w = min(w, round(tile.width * h / tile.height))
        x += round((w0 - w) / 2)
    glyph = tile.resize((w, h), Image.Resampling.LANCZOS)
    im.paste(glyph, (x, y), glyph)


def chinese(im, rect, name, c, font="sans", border=None, vertical=False, shadow=None):
    x, y, w, h = rect
    for i, t in enumerate(name):
        u = w if vertical else w / len(name)
        v = h / len(name) if vertical else h
        xx = x if vertical else x + i * u
        yy = y + i * v if vertical else y
        tgt = (xx + 0.041 * u, yy + 0.042 * v, 0.918 * u, 0.912 * v)
        if shadow:
            typeset(
                im,
                (xx + 0.074 * u, yy + 0.068 * v, 0.917 * u, 0.91 * v),
                t,
                shadow,
                font,
                2,
            )
        typeset(im, tgt, t, c, font, 4 if border else 1 if font == "kai" else 0, border)


def mark(im, b, x, y, r):
    d = ImageDraw.Draw(im)
    xy = (x - r, y - r, x + r, y + r)
    if b.kind == "rx":
        d.rectangle(xy, fill=col(b.fg))
        s = r * 0.216
        for w, h in [(s, 0.79 * r), (0.79 * r, s)]:
            d.rectangle((x - w, y - h, x + w, y + h), fill=col(b.bg))
    elif b.kind in ("food", "tea", "fruit", "flower"):
        d.ellipse(xy, outline=col(b.ac), width=3, fill=col(b.fg))
        chinese(
            im, (x - r * 0.66, y - r * 0.66, r * 1.32, r * 1.32), b.name[0], b.bg, "kai"
        )
    else:
        for a in [0, pi * 0.5, pi, pi * 1.5]:
            q = []
            for t, z in [(0, 0.15), (0, 0.91), (0.74, 0.91), (1.25, 0.64)]:
                q.append([x + r * z * cos(t + a), y + r * z * sin(t + a)])
            d.polygon(list(map(tuple, q)), fill=col(b.ac if a > pi else b.fg))


def nameplate(b, ar=5.0, poster=False):
    h = 168
    w = int(min(1232, max(354, ar * h)))
    im = Image.new("RGB", (w, h), col(b.bg))
    d = ImageDraw.Draw(im)
    style = b.id % 5
    if style == 0 or b.kind in ("bank", "hotel"):
        mark(im, b, w * 0.115, 81, 49)
        span = min(w * 0.69, len(b.name) * 128)
        off = (w - span) * 0.5 + 0.062 * w
        chinese(
            im,
            (off, 12, span, 106),
            b.name,
            b.fg,
            b.font,
            shadow="302d25" if b.palette not in (3, 6, 8) else None,
        )
        typeset(
            im, (off + 4, 121, span - 8, 29), b.english, b.fg, b.euro, stretch=False
        )
    elif style == 1:
        d.rectangle((5, 7, w - 6, h - 8), outline=col(b.ac), width=2)
        d.rectangle((13, 14, w - 14, h - 15), outline=col(b.fg))
        chinese(im, (w * 0.066, 20, w * 0.868, 128), b.name, b.fg, b.font, shadow=b.ac)
    elif style == 2:
        d.rectangle((0, 124, w, 168), fill=col(b.ac))
        chinese(im, (w * 0.084, 5, w * 0.83, 112), b.name, b.fg, b.font)
        typeset(
            im,
            (w * 0.056, 133, w * 0.38, 26),
            b.slogan,
            "f7f3dd" if b.palette in (1, 3, 5, 6, 8, 9, 11) else "302622",
            "regular",
        )
        typeset(
            im,
            (w * 0.495, 132, w * 0.47, 28),
            b.english,
            "f3ede0" if b.palette in (1, 3, 5, 6, 8, 9, 11) else "433527",
            b.euro,
        )
    elif style == 3:
        chinese(im, (w * 0.04, 17, w * 0.61, 132), b.name, b.fg, b.font)
        d.line([(w * 0.69, 25), (w * 0.69, 143)], fill=col(b.ac), width=3)
        tokens = b.english.split(" ", 1)
        typeset(im, (w * 0.72, 35, w * 0.24, 44), tokens[0], b.fg, b.euro)
        typeset(im, (w * 0.72, 94, w * 0.24, 32), tokens[-1], b.fg, b.euro)
    else:
        for y in (16, 145):
            for q in [0, 5]:
                d.line(
                    [(0, y + q), (w, y + q)], fill=col(b.ac), width=2 if q == 0 else 1
                )
        chinese(
            im,
            (w * 0.074, 24, w * 0.85, 119),
            b.name,
            b.fg,
            b.font,
            border=b.ac if b.palette == 5 else None,
        )
    return im


def blade(b, ar=3.32):
    vertical = ar > 1.4
    w, h = (195, round(195 * ar)) if vertical else (328, max(121, round(328 * ar)))
    im = Image.new("RGB", (w, h), col(b.bg))
    d = ImageDraw.Draw(im)
    a = b.id % 4
    if a in (0, 2):
        d.rectangle((5, 5, w - 6, h - 6), outline=col(b.fg), width=3)
        d.rectangle((11, 11, w - 12, h - 12), outline=col(b.ac), width=2)
    if vertical:
        top = 22
        if a == 1 or b.kind == "rx":
            mark(im, b, w / 2, w * 0.418, w * 0.268)
            top = w * 0.826
        bot = round(0.206 * w)
        if h < 414:
            bot = 13
        chinese(
            im,
            (w * 0.104, top, w * 0.792, h - top - bot - 8),
            b.name,
            b.fg,
            b.font,
            vertical=True,
        )
        if h >= 414:
            typeset(
                im,
                (w * 0.09, h - 0.245 * w, w * 0.82, 0.119 * w),
                b.english,
                b.fg,
                b.euro,
            )
    elif ar > 0.912:
        mark(im, b, w / 2, h / 2, min(w, h) * 0.354)
    else:
        chinese(im, (w * 0.045, 16, w * 0.91, h * 0.6), b.name, b.fg, b.font)
        typeset(im, (w * 0.08, h * 0.738, w * 0.84, h * 0.151), b.english, b.fg, b.euro)
    return im


def notice(b, i=0):
    # Retail ephemera belongs to a business. Do not repeat generic discount copy across a block.
    k=b.kind
    if k not in ("food","tea","fruit","store"):
        paper=["efe4c7","dbdfcf","ece7d9","f4ddb4","e3dfd1"][(b.id+i*3)%5]
        im=Image.new("RGB",(337,472),col(paper))
        d=ImageDraw.Draw(im)
        accent=["355b4a","9c3b27","234760","7b342a","466476"][(b.id*2+i)%5]
        base="312f2b"
        d.rectangle((7,7,329,464),outline=col(accent),width=3)
        if i%2==0:
            d.rectangle((8,8,327,96),fill=col(accent))
            typeset(im,(25,23,286,53),b.name,paper,b.font)
        else:
            typeset(im,(23,26,291,45),b.name,accent,"kai")
            d.line((21,83,316,83),fill=col(accent),width=5)
        typed={
           "rx":("四季藥材","參茸海味   燕窩冬蟲草","正貨","門市選購  ·  歡迎查詢"),
           "office":("門市服務","星期一至星期六","10 – 7","公眾假期休息"),
           "bank":("外幣找換","兌換服務    匯款服務","HKD","人民幣   日圓   美元"),
           "hotel":("住宿登記","前台服務    行李寄存","24 H","歡迎光臨"),
           "hall":("大廈通告","公共地方嚴禁吸煙","禁煙","請保持出入口暢通"),
           "optic":("本月精選","新款上架    歡迎選購","新到","詳情請向店員查詢"),
           "hard":("水電五金","大小工程    批發零售","現貨","歡迎來圖訂造"),
           "shutter":("營業時間","星期一至星期六","9 – 6","星期日及公眾假期休息"),
           "flower":("鮮花預訂","開張花籃   節日花束","花禮","代客送遞    敬請預約"),
           "laundry":("代客乾洗","西裝    大衣    被褥","洗熨","磅洗服務    即日取件") }
        heading,body,large,end=typed[k]
        variants={13:('桃李滿堂','鮮花盆栽  時令花卉','花市','節日敬請預訂'),
                  53:('水果籃','歡迎查詢','鮮選','禮品包裝'),
                  82:('午後茶座','星期一至五','下午茶','歡迎惠顧'),
                  129:('找換服務','即日牌價請洽櫃檯','匯兌','各國貨幣  歡迎查詢')}
        if b.id in variants:heading,body,large,end=variants[b.id]
        if k=='rx' and b.id%3:
            heading,body,large,end=(('滋補藥材','老字號    品質保證','參茸','燕窩海味  南北乾貨') if b.id%3==1 else ('時令推介','陳皮   金銀花   羅漢果','涼茶','精選草本   歡迎選購'))
        if i:
            heading,body,large,end=(
               ('服務時間','星期一至星期六',['08:30','09:00','09:30','10:00','11:30'][b.id%5],'星期日及假期請另洽'),
               ('歡迎光臨','惠顧滿額  送貨上門','送貨','詳情請向職員查詢'),
               ('顧客須知','請保持出入口暢通','多謝','店內不准吸煙'),
               ('營業時間','星期一至五',['08:00','09:00','09:30','10:00','10:30'][b.id%5],'星期六照常營業'))[b.id%4 if k not in ("office","bank") else 3]
        typeset(im,(31,117,275,41),heading,base,'ming')
        typeset(im,(29,179,278,23),body,base,'regular')
        d.line((34,217,303,217),fill=col(accent),width=2)
        if k=='hall' and not i:
            d.ellipse((103,226,235,358),outline='#b82c23',width=13)
            d.rectangle((125,292,217,307),fill='#233137')
            d.line((122,244,219,339),fill='#b82c23',width=11)
        else:
            typeset(im,(47,244,243,92),large,accent,"cond" if all(ord(ch)<256 for ch in large) else 'kai')
        typeset(im,(29,372,278,24),end,base,'regular')
        d.line((29,409,303,409),fill=col(accent),width=2)
        typeset(im,(25,423,286,20),b.english,accent,'en')
        return im
    im = Image.new("RGB", (245, 337), col(b.fg))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 245, 67), fill=col(b.bg))
    typeset(im, (16, 10, 213, 46), b.name, b.fg, b.font)
    k = b.kind
    if k in ("food", "tea", "fruit", "store"):
        words = {
            "food": ["叉燒飯", "鮮蝦雲吞麵", "牛腩河粉", "凍奶茶", "油菜"],
            "fruit": ["香梨", "金菠蘿", "新奇橙", "紅蘋果", "蜜桃"],
            "store": ["豆漿", "鮮奶", "壽桃麵", "汽水", "檸檬茶"],
            "tea": ["普洱", "龍井", "香片", "鐵觀音", "白牡丹"],
        }[k]
        for j, t in enumerate(words):
            y = 84 + j * 45
            typeset(im, (14, y, 132, 27), t, b.bg, "regular", stretch=False)
            typeset(
                im, (165, y, 54, 26), f"$ {12 + ((b.id + i + j * 9) % 21)}", b.bg, "en"
            )
            d.line([(13, y + 35), (228, y + 35)], fill=col(b.ac), width=1)
    return im


def address(number):
    im = Image.new("RGB", (98, 66), "#235563")
    d = ImageDraw.Draw(im)
    d.rectangle((3, 2, 95, 63), outline="#e0e5da", width=2)
    typeset(im, (11, 8, 78, 47), str(number), "e1e0cb", "en")
    return im


def street_name(zh, en, span=""):
    im = Image.new("RGB", (686, 202), "#eeeae1")
    d = ImageDraw.Draw(im)
    d.rectangle((5, 5, 680, 196), outline="#242c2d", width=6)
    if span:
        typeset(im, (38, 45, 122, 106), span, "252a2c", "cond")
    off = 184 if span else 35
    typeset(im, (off, 23, 641 - off, 68), en, "252a2c", "en", stretch=False)
    typeset(im, (off, 105, 641 - off, 76), zh, "262b2c", "sans", stretch=False)
    return im


@lru_cache(maxsize=24)
def pack(i):
    bg, fg, ac = PALETTE[i % len(PALETTE)]
    im = Image.new("RGB", (88, 68), col(bg))
    d = ImageDraw.Draw(im)
    d.rectangle((3, 3, 84, 64), outline=col(ac), width=2)
    chinese(
        im,
        (10, 9, 68, 36),
        [
            "金華",
            "惠昌",
            "樂康",
            "新記",
            "海山",
            "龍鳳",
            "健美",
            "福記",
            "上品",
            "春華",
            "好味",
            "益力",
        ][i % 12],
        fg,
        "ming",
    )
    d.rectangle((15, 49, 71, 52), fill=col(fg))
    d.rectangle((29, 55, 59, 58), fill=col(fg))
    return im


@lru_cache(maxsize=20)
def ticket(i):
    im = Image.new("RGB", (88, 42), "#f7d389")
    v = ["8.0", "12", "28", "15", "24", "38", "9.9", "14"][i % 8]
    typeset(im, (7, 5, 74, 33), "$ " + v, "722718", "italic")
    return im


@lru_cache(maxsize=24)
def strip(i):
    im = Image.new("RGB", (164, 282), "#f6e7c5")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 164, 34), fill="#a8382e")
    typeset(
        im,
        (12, 4, 140, 24),
        ["優惠", "新到貨", "午市", "歡迎光臨"][i % 4],
        "f8ecdd",
        "regular",
    )
    typeset(
        im, (11, 51, 142, 52), ["是日", "精選", "特價", "推介"][i % 4], "363e43", "ming"
    )
    d.rectangle((8, 111, 156, 192), fill="#c44923")
    typeset(
        im, (20, 123, 124, 58), ["8折", "$38", "$22", "9折"][i % 4], "fff5ce", "sans"
    )
    for k in range(4):
        d.rectangle(
            (17, 212 + 12 * k, 144 - (i + k) % 3 * 8, 215 + k * 12), fill="#5b6254"
        )
    return im
