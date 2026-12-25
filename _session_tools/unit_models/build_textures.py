"""Gun art lives on the Ostland ATTACHMENT sheet, and which sheet a mesh group samples
is decided by data we cannot read - so both new sheets get the Ostland attachment sheet on the right.
Build 2048x1024 combined .texture files: left = gondor sheet (1024^2), right-top = ostland sheet scaled to 1024x512.
usage: python build_textures.py <SS6.3/data/unit_models/_Units> <out_dir>"""
import sys, os, io, struct
from PIL import Image

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
W = "warhammer/empire/model/"
PAIRS = {
    "gondor_arq_body_diff.texture": ("NGU/textures/soldiers_diff.texture", W + "PROVINCES/attachmentsets/Att_ostland_infantry_diff.texture"),
    "gondor_arq_body_norm.texture": ("NGU/textures/soldiers_norm.texture", W + "PROVINCES/attachmentsets/Att_ostland_infantry_norm.texture"),
    "gondor_arq_att_diff.texture": ("NGU/attachments/soldiers_attachments_diff.texture", W + "PROVINCES/attachmentsets/Att_ostland_infantry_diff.texture"),
    "gondor_arq_att_norm.texture": ("NGU/attachments/soldiers_attachments_norm.texture", W + "PROVINCES/attachmentsets/Att_ostland_infantry_norm.texture"),
}
HDR48 = open(os.path.join(SRC, W + "PROVINCES/attachmentsets/Att_ostland_infantry_diff.texture"), 'rb').read()[:48]


def load(p):
    b = open(os.path.join(SRC, p), 'rb').read()
    assert b[12:16] == b'dds\x00'
    return Image.open(io.BytesIO(b[48:])).convert("RGBA")


def shrink(img, size, how=Image.LANCZOS):
    """channel by channel: Pillow's RGBA resize blackens pixels whose alpha is 0, and relief maps have alpha 0"""
    return Image.merge(img.mode, [c.resize(size, how) for c in img.split()])


def dxt5_level(im):
    bio = io.BytesIO()
    w, h = im.size
    pad = im if (w % 4 == 0 and h % 4 == 0) else shrink(im, (max(4, w), max(4, h)))
    pad.save(bio, "DDS", pixel_format="DXT5")
    data = bio.getvalue()[128:]
    blocks = max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * 16
    return data[:blocks], bio.getvalue()[:128]


def write_dds(img):
    levels, w, h = [], *img.size
    cur = img; hdr = None
    while True:
        data, hh = dxt5_level(cur)
        if hdr is None:
            hdr = bytearray(hh)
        levels.append(data)
        if w == 1 and h == 1:
            break
        w, h = max(1, w // 2), max(1, h // 2)
        cur = shrink(img, (w, h))
    struct.pack_into('<I', hdr, 8, struct.unpack_from('<I', hdr, 8)[0] | 0x20000)   # DDSD_MIPMAPCOUNT
    struct.pack_into('<I', hdr, 28, len(levels))
    struct.pack_into('<I', hdr, 108, 0x1000 | 0x8 | 0x400000)                        # TEXTURE|COMPLEX|MIPMAP
    return bytes(hdr) + b"".join(levels), len(levels)


for name, (g, o) in PAIRS.items():
    A, B = load(g), load(o)
    assert A.size == (1024, 1024), (g, A.size)
    canvas = Image.new("RGBA", (2048, 1024), (0, 0, 0, 255))
    canvas.paste(A, (0, 0))
    canvas.paste(B.resize((1024, 512), Image.LANCZOS), (1024, 0))
    dds, n = write_dds(canvas)
    open(os.path.join(OUT, name), 'wb').write(HDR48 + dds)
    back = Image.open(io.BytesIO(dds))
    print(name, "src", A.size, B.size, "-> 2048x1024 mips", n, "bytes", 48 + len(dds), "decodes as", back.size, back.mode)
