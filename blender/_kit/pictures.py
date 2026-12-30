"""Look at every picture inside an FBX before it is uploaded: Roblox checks the whole picture, also the parts that no face uses.

python blender/_kit/pictures.py OUT_FOLDER FILE.fbx ...     writes sheet_NN.jpg (12 pictures each) and prints which file each one is from
"""
import hashlib
import io
import os
import sys

from PIL import Image, ImageDraw


def pictures(path):
    """Every PNG and JPEG that the file carries."""
    b, at = open(path, "rb").read(), 0
    while True:
        spots = [q for q in (b.find(b"\x89PNG\r\n\x1a\n", at), b.find(b"\xff\xd8\xff", at)) if q >= 0]
        if not spots:
            return
        at = min(spots)
        try:
            im = Image.open(io.BytesIO(b[at:]))
            im.load()
            yield im.convert("RGB")
            end = b.find(b"IEND\xaeB`\x82", at) if im.format == "PNG" else -1
            at = end if end > 0 else at + 3
        except (OSError, SyntaxError, ValueError):
            at += 3


def main(out, files):
    os.makedirs(out, exist_ok=True)
    seen, cells = set(), []
    for f in files:
        n = 0
        for im in pictures(f):
            n += 1
            key = hashlib.md5(im.tobytes()).digest()
            if key not in seen:
                seen.add(key)
                cells.append((os.path.basename(f), im.resize((400, 400))))
        print(f"{os.path.basename(f)}: {n} pictures")
    for s in range(0, len(cells), 12):
        sheet = Image.new("RGB", (1600, 1260))
        for i, (name, im) in enumerate(cells[s:s + 12]):
            x, y = i % 4 * 400, i // 4 * 420
            sheet.paste(im, (x, y + 20))
            ImageDraw.Draw(sheet).text((x + 4, y + 4), name, fill="white")
        sheet.save(os.path.join(out, f"sheet_{s // 12 + 1:02}.jpg"))
    print(len(cells), "different pictures")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
