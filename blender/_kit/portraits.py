"""Makes the pictures of people for the frames, the photograph and the locket: python blender/_kit/portraits.py
Old portraits, all CC0: Cleveland Museum of Art (openaccess-api.clevelandart.org) and, for the family, the Metropolitan Museum (Wikimedia Commons). Aged only by colour: darker, warmer, cracked varnish.
"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "_src", "portraits")
# accession number, crop (left, top, right, bottom as parts of the picture), light, saturation, tint, size
PICTURES = {
    "PortraitMan": ("cleveland/1947.206", (.08, .08, .92, .97), .62, .5, (1, .9, .76), (752, 1024)),       # Samuel Lovett Waldo, Portrait of a Man, 1832
    "PortraitLady": ("cleveland/1980.267", (.06, .02, .9, .92), .62, .45, (1, .9, .76), (752, 1024)),     # Jean-Jacques Henner, Portrait of a Woman, 1875-80
    "PortraitFamily": ("commons/family", (.025, .03, .965, .97), .6, .45, (1, .9, .76), (1024, 752)),     # A Family Group, Metropolitan Museum of Art (DP159187)
    "Photo": ("cleveland/2024.16", (.2, .15, .82, .87), .8, 0, (1, .88, .7), (752, 1024)),                 # unknown, Young Woman in a Patterned Dress, 1860s
    "PhotoLocket": ("cleveland/2017.8.2", (.2, .13, .8, .64), .85, 0, (1, .88, .7), (512, 512)),           # Etienne Carjat, Portrait of a Woman, 1879
}
rng = np.random.default_rng(4)
for name, (number, box, light, sat, tint, size) in PICTURES.items():
    im = Image.open(os.path.join(SRC, number + ".jpg")).convert("RGB")
    w, h = im.size
    im = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
    k = size[0] / size[1]
    w, h = im.size
    if w / h > k:
        im = im.crop((int((w - h * k) / 2), 0, int((w + h * k) / 2), h))
    else:
        im = im.crop((0, 0, w, int(w / k)))
    p = np.asarray(im.resize(size, Image.LANCZOS), np.float32) / 255
    grey = p @ np.float32([.3, .59, .11])
    p = (grey[..., None] * (1 - sat) + p * sat) * light * np.float32(tint)
    spots = Image.fromarray(rng.integers(0, 255, (9, 7), np.uint8)).resize(size, Image.BICUBIC)
    p *= (.86 + .22 * np.asarray(spots, np.float32) / 255)[..., None]                             # uneven old varnish
    y, x = np.mgrid[-1:1:size[1] * 1j, -1:1:size[0] * 1j]
    p *= (1 - .45 * np.clip(np.hypot(x, y) - .6, 0, 1))[..., None]
    Image.fromarray((np.clip(p, 0, 1) * 255).astype(np.uint8)).save(os.path.join(HERE, "textures", name + ".png"))
print("PORTRAITS ok")
