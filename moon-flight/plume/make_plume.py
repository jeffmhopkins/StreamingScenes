"""Makes plume.glb: an engine's exhaust plume as a glTF model, in metres.

The plume points along -x from its origin, the nozzle, like the KR-417's main engines.
It is two open cones, a white-hot core inside a blue sheath. Each one is unlit and
blended, and its texture fades along the plume to clear at the tip. Placed with the
`additive` blend, it only adds light, so it glows over whatever is behind it.

    python3 moon-flight/plume/make_plume.py
"""
import io
import json
import math
import os
import struct

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "plume.glb")

LENGTH = 5.0      # metres
SEGMENTS = 32
RINGS = 24
# (name, base radius, tip radius, length share, colour at the nozzle, fade power)
CONES = [
    ("plume_sheath", 0.26, 0.10, 1.0, (0.45, 0.70, 1.0), 1.6),
    ("plume_core", 0.15, 0.03, 0.55, (0.95, 0.97, 1.0), 1.2),
]


def cone(r0, r1, length):
    pos, uv, idx = [], [], []
    for j in range(RINGS + 1):
        v = j / RINGS
        # Rings bunch toward the nozzle, where the plume changes fastest.
        t = v ** 1.4
        r = r0 + (r1 - r0) * t
        x = -length * t
        for i in range(SEGMENTS + 1):
            a = 2 * math.pi * i / SEGMENTS
            pos.append((x, r * math.cos(a), r * math.sin(a)))
            uv.append((i / SEGMENTS, t))
    w = SEGMENTS + 1
    for j in range(RINGS):
        for i in range(SEGMENTS):
            a, b = j * w + i, j * w + i + 1
            c, d = a + w, b + w
            idx += [a, c, b, b, c, d]
    return (np.array(pos, np.float32), np.array(uv, np.float32), np.array(idx, np.uint16))


def gradient(colour, power):
    """A 4 x 256 RGBA strip: the colour down its length, its alpha fading to the tip."""
    v = np.linspace(0.0, 1.0, 256)
    alpha = (1.0 - v) ** power
    rgb = np.array(colour)[None, :] * (0.55 + 0.45 * (1.0 - v))[:, None]
    a = np.concatenate([rgb, alpha[:, None]], axis=1)
    a = np.repeat(a[:, None, :], 4, axis=1)
    b = io.BytesIO()
    Image.fromarray((a * 255).astype(np.uint8), "RGBA").save(b, "PNG")
    return b.getvalue()


def main():
    blobs, views, accessors, meshes, materials, images, textures = [], [], [], [], [], [], []
    offset = 0

    def view(data, target=None):
        nonlocal offset
        pad = (-offset) % 4
        if pad:
            blobs.append(b"\0" * pad)
            offset += pad
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data)})
        if target:
            views[-1]["target"] = target
        blobs.append(data)
        offset += len(data)
        return len(views) - 1

    def accessor(arr, typ, comp, target, minmax=False):
        a = {"bufferView": view(arr.tobytes(), target), "componentType": comp,
             "count": int(arr.shape[0]), "type": typ}
        if minmax:
            a["min"] = arr.min(0).tolist()
            a["max"] = arr.max(0).tolist()
        accessors.append(a)
        return len(accessors) - 1

    prims = []
    for n, (name, r0, r1, share, colour, power) in enumerate(CONES):
        pos, uv, idx = cone(r0, r1, LENGTH * share)
        images.append({"bufferView": view(gradient(colour, power)), "mimeType": "image/png"})
        textures.append({"source": n})
        materials.append({"name": name, "doubleSided": True, "alphaMode": "BLEND",
                          "pbrMetallicRoughness": {"baseColorTexture": {"index": n},
                                                   "metallicFactor": 0.0, "roughnessFactor": 1.0},
                          "extensions": {"KHR_materials_unlit": {}}})
        prims.append({"attributes": {"POSITION": accessor(pos, "VEC3", 5126, 34962, True),
                                     "TEXCOORD_0": accessor(uv, "VEC2", 5126, 34962)},
                      "indices": accessor(idx, "SCALAR", 5123, 34963), "material": n})
    meshes.append({"name": "plume", "primitives": prims})
    doc = {"asset": {"version": "2.0", "generator": "moon-flight make_plume.py"},
           "extensionsUsed": ["KHR_materials_unlit"],
           "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": "plume", "mesh": 0}],
           "meshes": meshes, "materials": materials, "images": images, "textures": textures,
           "samplers": [{"magFilter": 9729, "minFilter": 9729, "wrapS": 33071, "wrapT": 33071}],
           "accessors": accessors, "bufferViews": views,
           "buffers": [{"byteLength": offset}]}
    for t in textures:
        t["sampler"] = 0
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * ((-len(js)) % 4)
    binary = b"".join(blobs)
    binary += b"\0" * ((-len(binary)) % 4)
    doc["buffers"][0]["byteLength"] = len(binary)
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * ((-len(js)) % 4)
    with open(OUT, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binary)))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js)
        f.write(struct.pack("<I4s", len(binary), b"BIN\0") + binary)
    print(OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
