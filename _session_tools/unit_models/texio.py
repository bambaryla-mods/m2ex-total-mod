"""Read/write M2TW .texture files (48-byte header + DXT5 DDS with full mip chain)."""
import io, struct
from PIL import Image


def load(path):
    b = open(path, 'rb').read()
    assert b[12:16] == b'dds\x00', path
    return Image.open(io.BytesIO(b[48:])).convert("RGBA"), b[:48]


def shrink(img, size, how=Image.LANCZOS):
    """channel by channel: Pillow's RGBA resize blackens pixels whose alpha is 0, and relief maps have alpha 0"""
    return Image.merge(img.mode, [c.resize(size, how) for c in img.split()])


def _dxt5_level(im):
    w, h = im.size
    pad = im if (w % 4 == 0 and h % 4 == 0) else shrink(im, (max(4, w), max(4, h)))
    bio = io.BytesIO(); pad.save(bio, "DDS", pixel_format="DXT5")
    blocks = max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * 16
    return bio.getvalue()[128:128 + blocks], bio.getvalue()[:128]


def save(path, img, header48):
    levels, hdr = [], None
    w, h = img.size; cur = img
    while True:
        data, hh = _dxt5_level(cur)
        hdr = hdr or bytearray(hh)
        levels.append(data)
        if w == 1 and h == 1:
            break
        w, h = max(1, w // 2), max(1, h // 2)
        cur = shrink(img, (w, h))
    struct.pack_into('<I', hdr, 8, struct.unpack_from('<I', hdr, 8)[0] | 0x20000)
    struct.pack_into('<I', hdr, 28, len(levels))
    struct.pack_into('<I', hdr, 108, 0x1000 | 0x8 | 0x400000)
    open(path, 'wb').write(header48 + bytes(hdr) + b"".join(levels))
    return len(levels)
