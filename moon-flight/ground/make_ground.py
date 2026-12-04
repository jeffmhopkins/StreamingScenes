"""Makes a cratered ground for a moon or an asteroid as a glTF model (.glb), from a preset.

    python3 make_ground.py <preset> [out.glb]     one preset from presets.json
    python3 make_ground.py --all                  every preset not marked `"build": false`,
                                                  into this folder
    python3 make_ground.py --list                 the presets and what they set

One generator makes every ground: a preset only changes numbers, so a grey moon, a dark
asteroid and a rusty moon are the same ground with another colour, roughness, crater
count, relief and curvature. A preset in presets.json may also name another as `base` and
set only what differs.

The model is in metres, glTF axes (+y up). The ground's origin is the middle of a flat
landing pad, at height 0, so a lander's pads stand on it at y 0. It reaches `size_m` out in
every direction, on a grid that is dense at the pad (about 0.3 m) and coarse at the edge,
and it bends down with the body's curvature (`radius_m`), so on a small asteroid the
horizon is close. Fine grit comes from a tiling detail texture and normal map; the large
features (craters, hills, dark plains, bright rims) are in the mesh and its vertex colours.

The base colour lives in the vertex colours, so JStream's model `color` setting multiplies
it live (a tint), and the material's roughness and metallic come from the preset.

Settings (presets.json):
- `seed`: which ground, 0 to 9999.
- `size_m`: how far it reaches from the pad, in metres.
- `radius_m`: the body's radius, for the curvature; 0 is flat.
- `relief_m`: the height of the rolling hills.
- `hill_scale_m`: the width of the hills.
- `craters`: how many large craters (tens of metres to a kilometre) per square kilometre.
- `small_craters`: how many small ones (one to 25 metres) per hectare near the pad.
- `hummocks_m`: the height of the small rolls in the ground near the pad.
- `crater_depth`: a crater's depth as a share of its diameter (0.2 is a fresh bowl).
- `rim`: how high a crater's rim stands, as a share of its depth.
- `color`: the ground's main colour, "#rrggbb".
- `color_2`: the colour of its dark plains (maria).
- `plains`: how much of the ground is dark plain, 0 to 1.
- `rim_brightness`: how much brighter fresh rims and ejecta are, 0 to 1.
- `variation`: how much the colour wanders, 0 to 1.
- `roughness`, `metallic`: the material, 0 to 1.
- `grit`: how strong the fine detail is in the normal map, 0 to 2.
- `pebbles`: how many pebbles the detail texture shows, 0 to 1.
- `tile_m`: how many metres the detail texture spans before it repeats.
- `mottle`: how much the colour is blotched at a metre to tens of metres near the pad,
  which hides the detail texture's repeats, 0 to 1.
- `pad_m`: the flat landing pad's radius, in metres.
- `grid`: vertices along each side.
"""
import io
import json
import math
import os
import struct
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PRESETS = os.path.join(HERE, "presets.json")
TEXTURE = 2048


def presets():
    with open(PRESETS, encoding="utf-8") as f:
        return json.load(f)


def resolve(name, all_presets):
    """A preset's settings, with those of its `base` (and its base's) under them."""
    p = dict(all_presets[name])
    if "base" in p:
        base = resolve(p.pop("base"), all_presets)
        base.update(p)
        p = base
    p.pop("about", None)
    p.pop("build", None)
    return p


def srgb_to_linear(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def hex_color(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


# ---------------------------------------------------------------- noise

def value_noise(x, z, cell, rng_seed):
    """Smooth value noise at points (x, z) with features `cell` metres across, -1 to 1."""
    gx, gz = x / cell, z / cell
    ix, iz = np.floor(gx).astype(np.int64), np.floor(gz).astype(np.int64)
    fx, fz = gx - ix, gz - iz
    ux, uz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)

    def h(a, b):
        n = (a * 374761393 + b * 668265263 + rng_seed * 2147483647) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 32767.5 - 1.0

    a, b = h(ix, iz), h(ix + 1, iz)
    c, d = h(ix, iz + 1), h(ix + 1, iz + 1)
    return (a + (b - a) * ux) * (1 - uz) + (c + (d - c) * ux) * uz


def fbm(x, z, cell, seed, octaves=5, gain=0.5):
    total, amp, norm = np.zeros_like(x), 1.0, 0.0
    for o in range(octaves):
        total += amp * value_noise(x, z, cell / (2 ** o), seed + 17 * o)
        norm += amp
        amp *= gain
    return total / norm


def tiling_noise(n, rng, slope, low=0):
    """A tileable n x n field of noise whose spectrum falls as 1/f^slope, 0 mean, unit std.
    Waves of fewer than `low` cycles across the tile are left out."""
    white = rng.standard_normal((n, n))
    f = np.fft.fftfreq(n)
    fr = np.sqrt(f[:, None] ** 2 + f[None, :] ** 2)
    fr[0, 0] = 1.0
    spectrum = np.fft.fft2(white) / fr ** slope
    spectrum[fr * n < low] = 0.0
    field = np.real(np.fft.ifft2(spectrum))
    return (field - field.mean()) / field.std()


# ---------------------------------------------------------------- the ground

def axis(n, size):
    """Grid coordinates from -size to size: about 0.3 m apart at 0, wider toward the edge."""
    u = np.linspace(-1.0, 1.0, n)
    du = 2.0 / (n - 1)
    # x = a sinh(k u): spacing a k du at the middle, `size` at the edge.
    target = 0.3
    k = 1.0
    for _ in range(60):  # solve sinh(k)/k = size / (target / du)
        want = size * du / target
        k = math.asinh(want * k) if k > 0 else 1.0
    a = size / math.sinh(k)
    return a * np.sinh(k * u)


def crater_profile(x, depth, rim):
    """Height of a crater at x = distance / radius: a bowl inside, a rim at 1, ejecta past it."""
    inner = depth * (x * x - 1.0) + rim * depth
    outer = rim * depth * np.clip(x, 1.0, None) ** -3.0
    return np.where(x < 1.0, inner, outer)


def build(p):
    rng = np.random.default_rng(p["seed"])
    n = int(p["grid"])
    size = float(p["size_m"])
    xs = axis(n, size)
    zs = axis(n, size)
    X, Z = np.meshgrid(xs, zs, indexing="xy")  # rows are z, columns x
    R = np.hypot(X, Z)

    # Rolling hills.
    H = p["relief_m"] * fbm(X, Z, p["hill_scale_m"], p["seed"], octaves=6)
    # Hummocks: small rolls in the regolith that the hills' noise is too wide to give.
    H += p["hummocks_m"] * fbm(X, Z, 40.0, p["seed"] + 3, octaves=4) * np.clip(1.0 - R / 3000.0, 0.0, 1.0)
    # Freshness: how bright a crater's rim and ejecta are; plains: dark lava plains.
    bright = np.zeros_like(X)
    plains = np.clip((fbm(X, Z, 2500.0, p["seed"] + 5, octaves=4) + 0.15 - 0.6 * (1 - p["plains"])) * 3.0,
                     0.0, 1.0) if p["plains"] > 0 else np.zeros_like(X)

    def add_craters(count, rmin, rmax, reach, slope):
        nonlocal H, bright
        # Radii by a power law: many small, few large.
        u = rng.random(count)
        radii = (rmin ** -slope + u * (rmax ** -slope - rmin ** -slope)) ** (-1.0 / slope)
        for r in sorted(radii, reverse=True):
            ang = rng.random() * 2 * math.pi
            dist = reach * math.sqrt(rng.random())
            cx, cz = dist * math.cos(ang), dist * math.sin(ang)
            if math.hypot(cx, cz) < p["pad_m"] + r * 1.2:
                continue  # leave the pad alone
            if r < 0.05 * math.hypot(cx, cz) * (size / 40000.0) ** 0.25:
                continue  # smaller than the grid there: it would only alias
            ext = r * 3.0
            i0, i1 = np.searchsorted(xs, cx - ext), np.searchsorted(xs, cx + ext)
            j0, j1 = np.searchsorted(zs, cz - ext), np.searchsorted(zs, cz + ext)
            if i1 <= i0 or j1 <= j0:
                continue
            sx, sz = X[j0:j1, i0:i1], Z[j0:j1, i0:i1]
            d = np.hypot(sx - cx, sz - cz) / r
            depth = p["crater_depth"] * 2 * r * (0.6 + 0.4 * rng.random())
            age = rng.random()  # 0 fresh, 1 worn
            prof = crater_profile(d, depth, p["rim"] * (1.0 - 0.6 * age))
            fade = np.clip(3.0 - d, 0.0, 1.0)  # reach zero at 3 radii
            # Worn craters are softened toward the ground around them.
            H[j0:j1, i0:i1] += prof * fade * (1.0 - 0.5 * age)
            glow = (1.0 - age) ** 2 * np.exp(-((d - 1.0) / 0.35) ** 2) + \
                (1.0 - age) ** 3 * 0.5 * np.clip(2.5 - d, 0, 1) * (d > 1)
            bright[j0:j1, i0:i1] = np.maximum(bright[j0:j1, i0:i1], glow * fade)

    area_km2 = (2 * size / 1000.0) ** 2
    add_craters(int(p["craters"] * area_km2), 15.0, min(3000.0, size / 8), size, 1.5)
    near = min(400.0, size)
    add_craters(int(p["small_craters"] * (math.pi * near * near) / 1e4), 0.6, 25.0, near, 1.6)

    # The landing pad: flat at 0 inside pad_m, easing into the ground by 2 pad_m.
    pad = np.clip((R - p["pad_m"]) / p["pad_m"], 0.0, 1.0)
    pad = pad * pad * (3 - 2 * pad)
    H0 = H[n // 2, n // 2]
    H = (H - H0) * pad
    # Curvature: the surface falls away as r^2 / 2R.
    if p["radius_m"] > 0:
        rad = float(p["radius_m"])
        H -= rad - np.sqrt(np.clip(rad * rad - R * R, 0.0, None))
        H -= np.where(R > rad, (R - rad) * 2.0, 0.0)

    # Normals from the height field.
    dHdz, dHdx = np.gradient(H, zs, xs)
    N = np.stack([-dHdx, np.ones_like(H), -dHdz], axis=-1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)

    # Vertex colours, linear.
    c1 = srgb_to_linear(hex_color(p["color"]))
    c2 = srgb_to_linear(hex_color(p["color_2"]))
    col = c1[None, None, :] * (1 - plains[..., None]) + c2[None, None, :] * plains[..., None]
    wander = 1.0 + p["variation"] * 0.35 * fbm(X, Z, 300.0, p["seed"] + 9, octaves=5)
    col = col * wander[..., None]
    col = col * (1.0 + p["rim_brightness"] * 0.9 * bright[..., None])
    # Mottling at a metre to tens of metres, where the grid is fine enough to carry it (near
    # the pad), so the tiling detail texture doesn't read as a repeating pattern there.
    mottle = 0.6 * fbm(X, Z, 9.0, p["seed"] + 11, octaves=3) + 0.4 * fbm(X, Z, 1.7, p["seed"] + 13, octaves=2)
    col = col * (1.0 + p["mottle"] * mottle * np.clip(1.5 - R / 1500.0, 0.0, 1.0))[..., None]
    col = np.clip(col, 0.0, 1.0)

    pos = np.stack([X, H, Z], axis=-1).reshape(-1, 3).astype(np.float32)
    nrm = N.reshape(-1, 3).astype(np.float32)
    tile = float(p["tile_m"])
    uv = np.stack([X / tile, Z / tile], axis=-1).reshape(-1, 2).astype(np.float32)
    # Tangent along +x on the surface; w -1 because v grows with +z (glTF's bitangent is
    # cross(normal, tangent) * w, and cross(+y, +x) is -z).
    T = np.stack([np.ones_like(H), dHdx, np.zeros_like(H)], axis=-1)
    T /= np.linalg.norm(T, axis=-1, keepdims=True)
    tan = np.concatenate([T.reshape(-1, 3), -np.ones((n * n, 1))], axis=1).astype(np.float32)
    colors = col.reshape(-1, 3).astype(np.float32)

    i = np.arange(n - 1)
    a = (i[:, None] * n + i[None, :]).reshape(-1)  # row j, column i: index j*n + i
    b, c, d = a + 1, a + n, a + n + 1
    # Counter-clockwise seen from above (+y): a, c, b and b, c, d.
    idx = np.stack([a, c, b, b, c, d], axis=1).reshape(-1).astype(np.uint32)
    return pos, nrm, uv, tan, colors, idx


def detail_maps(p):
    """The tiling detail: a near-white albedo with grit and pebbles, and its normal map."""
    rng = np.random.default_rng(p["seed"] + 1)
    n = TEXTURE
    # Only small detail: nothing wider than a sixteenth of the tile, so seen from far off,
    # where the tile is small on screen, nothing in it lines up into a visible grid. The
    # ground's own colour and shape carry everything larger.
    grit = tiling_noise(n, rng, 0.9, low=16)
    mid = tiling_noise(n, rng, 1.6, low=16)
    height = 0.6 * mid + 0.4 * grit
    shade = np.zeros((n, n))
    # Pebbles: small round bumps, wrapped at the edges so the tile repeats.
    count = int(p["pebbles"] * 900 * (n / 1024) ** 2)
    for _ in range(count):
        cx, cy = rng.random() * n, rng.random() * n
        r = ((rng.random() ** 3) * 10 + 1.5) * n / 1024
        # Only the pebble's own square, wrapped at the edges.
        xs = np.arange(int(cx - r) - 1, int(cx + r) + 2)
        ys = np.arange(int(cy - r) - 1, int(cy + r) + 2)
        d2 = (ys[:, None] - cy) ** 2 + (xs[None, :] - cx) ** 2
        bump = np.clip(1.0 - d2 / (r * r), 0, None)
        win = np.ix_(ys % n, xs % n)
        height[win] += 2.5 * np.sqrt(bump)
        shade[win] += (rng.random() - 0.4) * 0.5 * (bump > 0)
    albedo = 0.82 + 0.06 * grit + 0.05 * mid + 0.08 * np.clip(shade, -1, 1)
    albedo = np.clip(albedo, 0, 1)
    rgb = (np.stack([albedo] * 3, axis=-1) * 255).astype(np.uint8)

    # Normal map (OpenGL-style, +y up in the image's green), from the wrapped gradient.
    strength = p["grit"] * 0.5
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5 * strength
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5 * strength
    nm = np.stack([-gx, gy, np.ones_like(gx)], axis=-1)
    nm /= np.linalg.norm(nm, axis=-1, keepdims=True)
    nmap = ((nm * 0.5 + 0.5) * 255).astype(np.uint8)

    def jpeg(a):
        b = io.BytesIO()
        Image.fromarray(a).save(b, "JPEG", quality=90)
        return b.getvalue()

    return jpeg(rgb), jpeg(nmap)


def write_glb(path, name, p, pos, nrm, uv, tan, col, idx, albedo, normal):
    blobs, views, accessors = [], [], []
    offset = 0

    def add_view(data, target=None):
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

    def add_acc(arr, typ, comp=5126, target=34962, minmax=False):
        v = add_view(arr.tobytes(), target)
        a = {"bufferView": v, "componentType": comp, "count": int(arr.shape[0]), "type": typ}
        if minmax:
            a["min"] = arr.min(axis=0).tolist()
            a["max"] = arr.max(axis=0).tolist()
        accessors.append(a)
        return len(accessors) - 1

    attrs = {
        "POSITION": add_acc(pos, "VEC3", minmax=True),
        "NORMAL": add_acc(nrm, "VEC3"),
        "TANGENT": add_acc(tan, "VEC4"),
        "TEXCOORD_0": add_acc(uv, "VEC2"),
        "COLOR_0": add_acc(col, "VEC3"),
    }
    ind = add_view(idx.tobytes(), 34963)
    accessors.append({"bufferView": ind, "componentType": 5125, "count": int(idx.size), "type": "SCALAR"})
    ind_acc = len(accessors) - 1
    img_a = add_view(albedo)
    img_n = add_view(normal)
    doc = {
        "asset": {"version": "2.0", "generator": "streamingscenes moon-flight/ground/make_ground.py"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "ground", "mesh": 0}],
        "meshes": [{"name": "ground", "primitives": [{"attributes": attrs, "indices": ind_acc, "material": 0}]}],
        "materials": [{
            "name": "ground",
            "pbrMetallicRoughness": {
                "baseColorTexture": {"index": 0},
                "metallicFactor": float(p["metallic"]),
                "roughnessFactor": float(p["roughness"]),
            },
            "normalTexture": {"index": 1, "scale": 1.0},
        }],
        "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}],
        "images": [{"bufferView": img_a, "mimeType": "image/jpeg", "name": "ground_detail"},
                   {"bufferView": img_n, "mimeType": "image/jpeg", "name": "ground_detail_normal"}],
        "textures": [{"source": 0, "sampler": 0}, {"source": 1, "sampler": 0}],
        "accessors": accessors,
        "bufferViews": views,
        "extras": {"preset": name, "settings": p},
    }
    binary = b"".join(blobs)
    binary += b"\0" * ((-len(binary)) % 4)
    doc["buffers"] = [{"byteLength": len(binary)}]
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * ((-len(js)) % 4)
    total = 12 + 8 + len(js) + 8 + len(binary)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js)
        f.write(struct.pack("<I4s", len(binary), b"BIN\0") + binary)


def make(name, out=None):
    all_p = presets()
    if name not in all_p:
        sys.exit(f"no preset {name}: {', '.join(all_p)}")
    p = resolve(name, all_p)
    out = out or os.path.join(HERE, f"{name}.glb")
    geo = build(p)
    albedo, normal = detail_maps(p)
    write_glb(out, name, p, *geo, albedo, normal)
    print(f"{out}: {geo[0].shape[0]} vertices, {geo[5].size // 3} triangles, "
          f"{os.path.getsize(out) / 1e6:.1f} MB")


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return
    all_p = presets()
    if argv[0] == "--list":
        for k in all_p:
            print(f"{k}: {all_p[k].get('about', '')}")
        return
    if argv[0] == "--all":
        for k in all_p:
            if all_p[k].get("build", True):
                make(k)
        return
    make(argv[0], argv[1] if len(argv) > 1 else None)


if __name__ == "__main__":
    main(sys.argv[1:])
