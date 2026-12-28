"""Downloads CC0 models (1k glTF) and textures (1k jpg) from Poly Haven into blender/_src, checked against the site's md5.

python blender/_kit/fetch.py NAME ... [tex:NAME ...]
"""
import hashlib
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_src")


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()


def fetch(name):
    kind, name = name.split(":") if ":" in name else ("", name)
    files = json.loads(get("https://api.polyhaven.com/files/" + name))
    if kind:
        want = {new + ".jpg": files[old]["1k"]["jpg"] for old, new in (("Diffuse", "color"), ("nor_gl", "normal"), ("Rough", "rough"))}
    else:
        g = files["gltf"]["1k"]["gltf"]
        want = {name + ".gltf": g, **g["include"]}
    home = os.path.realpath(os.path.join(ROOT, "textures" if kind else "polyhaven", name))
    for path, f in want.items():
        to = os.path.realpath(os.path.join(home, path))
        assert to.startswith(home + os.sep), path
        assert f["url"].startswith("https://dl.polyhaven.org/"), f["url"]
        if os.path.exists(to) and hashlib.md5(open(to, "rb").read()).hexdigest() == f["md5"]:
            continue
        data = get(f["url"])
        assert hashlib.md5(data).hexdigest() == f["md5"], path
        os.makedirs(os.path.dirname(to), exist_ok=True)
        open(to, "wb").write(data)
    return name


for n in ThreadPoolExecutor(6).map(fetch, sys.argv[1:]):
    print("ok", n)
