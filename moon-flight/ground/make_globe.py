"""Makes a moon or asteroid seen from far off: a sphere whose surface comes from the same
preset as its ground (presets.json), as a glTF model one metre across.

Seen from out of warp, a body is a globe, too far off for its ground's detail: its
colour, its dark plains, its craters and bright rays. Scale it to the size it should
look at the distance it is placed.

    python3 moon-flight/ground/make_globe.py rust_moon     # into ground/rust_moon_globe.glb
"""
import io
import json
import math
import os
import struct
import sys

import numpy as np
from PIL import Image

import make_ground as mg

W, H = 2048, 1024
SEGMENTS, RINGS = 128, 64


def noise3(p, seed, octaves=6, base=2.0):
    """Smooth 3D noise on unit vectors `p` (..., 3), from summed random waves: seamless on
    the sphere, about -1 to 1."""
    rng = np.random.default_rng(seed)
    out = np.zeros(p.shape[:-1])
    amp, freq, total = 1.0, base, 0.0
    for _ in range(octaves):
        for _ in range(6):
            d = rng.normal(size=3)
            d /= np.linalg.norm(d)
            out += amp * np.sin(freq * (p @ d) * math.pi + rng.random() * 2 * math.pi)
        total += amp * 6
        amp *= 0.55
        freq *= 2.0
    return out / math.sqrt(total)


def surface(p, preset):
    """The globe's sRGB albedo, (H, W, 3) in 0..1."""
    lon = (np.arange(W) + 0.5) / W * 2 * math.pi - math.pi
    lat = math.pi / 2 - (np.arange(H) + 0.5) / H * math.pi
    lo, la = np.meshgrid(lon, lat)
    v = np.stack([np.cos(la) * np.sin(lo), np.sin(la), np.cos(la) * np.cos(lo)], axis=-1)
    seed = preset["seed"]
    c1 = np.array(mg.hex_color(preset["color"]))
    c2 = np.array(mg.hex_color(preset["color_2"]))
    # Dark plains: large smooth blotches, about `plains` of the surface.
    n = noise3(v, seed, octaves=4, base=1.5)
    cut = np.quantile(n, 1.0 - preset["plains"])
    plain = np.clip((n - cut) / 0.45 + 0.5, 0.0, 1.0) * 0.85
    col = c1[None, None, :] * (1 - plain[..., None]) + c2[None, None, :] * plain[..., None]
    col *= (1.0 + 0.25 * preset["variation"] * noise3(v, seed + 1, octaves=6, base=6.0))[..., None]
    # Craters: a few large basins and many small ones, darker floors and bright rims,
    # the freshest with rays.
    rng = np.random.default_rng(seed + 2)
    shade = np.zeros((H, W))
    count = int(60 + preset["craters"] * 40)
    for _ in range(count):
        c = rng.normal(size=3)
        c /= np.linalg.norm(c)
        r = 0.006 + 0.10 * rng.random() ** 5      # angular radius, radians
        d = np.arccos(np.clip(v @ c, -1.0, 1.0)) / r
        inside = d < 1.0
        shade -= preset["crater_depth"] * 0.7 * inside * (1.0 - d ** 2)
        shade += preset["rim_brightness"] * 0.35 * np.exp(-((d - 1.0) / 0.07) ** 2)
        if rng.random() < 0.15:
            shade += preset["rim_brightness"] * 0.25 * np.exp(-np.clip(d - 1.0, 0, None) / 2.0) * (d >= 1.0) \
                * (0.5 + 0.5 * np.sin(np.arctan2(*(v - c)[..., :2].T).T * 9))
    col *= (1.0 + np.clip(shade, -0.6, 0.8))[..., None]
    return np.clip(col, 0.0, 1.0)


def sphere():
    pos, nrm, uv = [], [], []
    for j in range(RINGS + 1):
        la = math.pi / 2 - j / RINGS * math.pi
        for i in range(SEGMENTS + 1):
            lo = i / SEGMENTS * 2 * math.pi - math.pi
            p = (math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo))
            pos.append(tuple(0.5 * c for c in p))
            nrm.append(p)
            uv.append((i / SEGMENTS, j / RINGS))
    idx, w = [], SEGMENTS + 1
    for j in range(RINGS):
        for i in range(SEGMENTS):
            a, b = j * w + i, j * w + i + 1
            # Counter-clockwise seen from outside, so the outside is the front face.
            idx += [a, a + w, b, b, a + w, b + w]
    return (np.array(pos, np.float32), np.array(nrm, np.float32), np.array(uv, np.float32),
            np.array(idx, np.uint32))


def write(path, name, preset, albedo):
    pos, nrm, uv, idx = sphere()
    blobs, views, accessors = [], [], []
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

    def acc(arr, typ, comp, target, minmax=False):
        a = {"bufferView": view(arr.tobytes(), target), "componentType": comp,
             "count": int(arr.shape[0]), "type": typ}
        if minmax:
            a["min"], a["max"] = arr.min(0).tolist(), arr.max(0).tolist()
        accessors.append(a)
        return len(accessors) - 1

    b = io.BytesIO()
    Image.fromarray((albedo * 255).astype(np.uint8)).save(b, "JPEG", quality=90)
    image = view(b.getvalue())
    prim = {"attributes": {"POSITION": acc(pos, "VEC3", 5126, 34962, True),
                           "NORMAL": acc(nrm, "VEC3", 5126, 34962),
                           "TEXCOORD_0": acc(uv, "VEC2", 5126, 34962)},
            "indices": acc(idx, "SCALAR", 5125, 34963), "material": 0}
    doc = {"asset": {"version": "2.0", "generator": "moon-flight make_globe.py"},
           "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0}],
           "meshes": [{"name": name, "primitives": [prim]}],
           "materials": [{"name": name, "pbrMetallicRoughness": {
               "baseColorTexture": {"index": 0}, "roughnessFactor": float(preset["roughness"]),
               "metallicFactor": float(preset["metallic"])}}],
           "images": [{"bufferView": image, "mimeType": "image/jpeg"}],
           "textures": [{"source": 0, "sampler": 0}],
           "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 33071}],
           "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": 0}]}
    binary = b"".join(blobs)
    binary += b"\0" * ((-len(binary)) % 4)
    doc["buffers"][0]["byteLength"] = len(binary)
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * ((-len(js)) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binary)))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js)
        f.write(struct.pack("<I4s", len(binary), b"BIN\0") + binary)


def main(argv):
    name = argv[0] if argv else "rust_moon"
    preset = mg.resolve(name, mg.presets())
    out = os.path.join(mg.HERE, f"{name}_globe.glb")
    write(out, f"{name}_globe", preset, surface(None, preset))
    print(f"{out}: {os.path.getsize(out) / 1e6:.1f} MB")


if __name__ == "__main__":
    main(sys.argv[1:])
