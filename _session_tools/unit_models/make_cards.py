import sys
from PIL import Image, ImageDraw, ImageFilter
S = sys.argv[1]
JOBS = {  # image: (card dictionary, crop box 3:4, outline)
 4: ("Eriador_Bandolet_Infantry", (15, 50, 333, 474),
     [(150,112),(165,72),(200,55),(235,66),(248,100),(262,122),(250,140),(258,160),(292,170),(300,180),(305,195),(303,240),(305,300),(310,340),(310,474),(105,474),(105,420),(60,430),(25,440),(8,420),(20,395),(40,355),(95,350),(100,300),(108,240),(112,200),(135,175),(160,165),(150,140),(135,135)]),
 5: ("Gondor_Arquebusiers", (0, 80, 345, 540),
     [(165,90),(195,120),(222,175),(230,215),(255,225),(272,250),(272,300),(265,350),(262,385),(270,460),(275,540),(120,540),(125,460),(130,400),(140,340),(120,335),(95,345),(60,330),(20,300),(0,285),(0,245),(30,250),(80,270),(115,295),(140,240),(138,200),(135,160),(145,120)]),
 6: ("Arnor_Arquebusiers", (0, 30, 412, 580),
     [(125,45),(135,40),(150,90),(165,40),(205,80),(220,150),(215,200),(240,215),(265,235),(285,280),(300,330),(305,380),(300,400),(413,400),(413,445),(270,455),(280,580),(100,580),(95,460),(40,455),(0,450),(0,420),(40,400),(60,360),(95,330),(98,250),(130,205),(128,170)]),
 7: ("Dale_Bandolet_Infantry", (20, 55, 372, 525),
     [(195,65),(212,62),(220,75),(245,68),(265,90),(270,125),(285,165),(310,195),(330,215),(345,240),(355,300),(352,340),(345,400),(340,450),(345,525),(165,525),(170,450),(175,400),(160,370),(140,395),(125,390),(130,350),(140,320),(150,290),(165,215),(180,95)]),
 8: ("Rohan_Bandolet_Infantry", (30, 0, 450, 560),
     [(165,0),(260,0),(262,60),(270,100),(320,110),(355,100),(380,150),(385,250),(380,330),(375,420),(372,500),(380,560),(120,560),(105,520),(110,450),(100,380),(90,360),(70,355),(45,370),(35,350),(60,320),(55,280),(70,265),(85,255),(90,215),(115,200),(130,150),(150,90)]),
}


def save_card(im, path):
    """Write like the game's own cards (precaution): RLE (type 10), 32-bit, bottom-left origin, no TGA 2.0 footer.
    NOTE: units with the mercenary_unit attribute read their card from ui/units/mercs/, so copy it there too."""
    import io
    b = io.BytesIO(); im.save(b, "TGA", compression="tga_rle"); d = b.getvalue()
    if d.endswith(b"TRUEVISION-XFILE.\x00"):
        d = d[:-26]
    assert d[2] == 10 and d[16] == 32
    open(path, "wb").write(d)


K = 4; review = []
for n, (dic, box, poly) in JOBS.items():
    im = Image.open(rf"{S}\images\{n}.png").convert("RGBA")
    m = Image.new("L", (im.width * K, im.height * K), 0)
    ImageDraw.Draw(m).polygon([(x * K, y * K) for x, y in poly], fill=255)
    im.putalpha(m.resize(im.size, Image.LANCZOS))
    card = im.crop(box).resize((48, 64), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=0.6, percent=60, threshold=1))
    save_card(card, rf"{S}\scratchpad\card_{dic}.tga")
    ov = Image.open(rf"{S}\images\{n}.png").convert("RGB"); d = ImageDraw.Draw(ov)
    d.line(poly + [poly[0]], fill=(255, 0, 255), width=3); d.rectangle(box, outline=(255, 255, 0), width=2)
    ov.thumbnail((300, 600))
    review.append((ov, card))
W = sum(o.width for o, _ in review) + 20 * len(review)
sheet = Image.new("RGBA", (W, 600 + 280), (90, 70, 50, 255)); x = 0
for o, c in review:
    sheet.paste(o, (x, 0)); sheet.alpha_composite(c, (x, 610)); sheet.alpha_composite(c.resize((144, 192), Image.NEAREST), (x + 60, 610))
    x += o.width + 20
sheet.save(rf"{S}\scratchpad\cards_review.png"); print("ok")
