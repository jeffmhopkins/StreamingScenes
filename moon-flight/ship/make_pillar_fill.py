"""Makes pillar_fill.glb: two dark strips that close the gap the KR-417 model leaves
between each windscreen pillar's interior trim and the hull pillar outside it.

From the pilot's seat, a sliver of sky or ground shows down each pillar between the
two. For each height in view, this script casts rays from the seated eye across the
pillar to find where the hull pillar ends and the trim begins. It joins the two edges
with a strip set just inside the canopy glass, which hides any model drawn behind it,
so from the seat the strip covers the gap and a hair of each edge. The
strips are in the model's own frame, in metres, so the scene places them as it
places the ship.

    python3 moon-flight/ship/make_pillar_fill.py
"""
import json
import os
import struct

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "..", "..", "kr417-interior", "model", "kr417_interior_v3.glb")
OUT = os.path.join(HERE, "pillar_fill.glb")

EYE = np.array([2.80, 0.71, 0.0])   # the pilot's eye, as jstream/story.py has it
IN_FRONT_M = 0.03                    # how far inside the canopy glass the strip sits
OVERLAP_DEG = 0.15                   # how far past each edge it reaches
COLOUR = (0.045, 0.047, 0.052)       # the dark trim's tone


def load(path):
    b = open(path, "rb").read()
    jl = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + jl])
    bo = 20 + jl
    bl = struct.unpack("<I", b[bo:bo + 4])[0]
    return j, b[bo + 8:bo + 8 + bl]


def accessor(j, data, i):
    a = j["accessors"][i]
    bv = j["bufferViews"][a["bufferView"]]
    n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a["componentType"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    size = np.dtype(dt).itemsize * n
    stride = bv.get("byteStride", 0)
    if stride and stride != size:
        raw = np.frombuffer(data, np.uint8, count=stride * a["count"], offset=off)
        raw = raw.reshape(-1, stride)[:, :size]
        return np.frombuffer(raw.tobytes(), dt).reshape(-1, n)
    return np.frombuffer(data, dt, count=a["count"] * n, offset=off).reshape(-1, n)


def node_matrix(n):
    if "matrix" in n:
        return np.array(n["matrix"]).reshape(4, 4).T
    t = np.eye(4)
    t[:3, 3] = n.get("translation", [0, 0, 0])
    x, y, z, w = n.get("rotation", [0, 0, 0, 1])
    r = np.eye(4)
    r[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                 [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                 [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    s = np.diag(list(n.get("scale", [1, 1, 1])) + [1])
    return t @ r @ s


def triangles(j, data):
    """The model's triangles near the cockpit, as (vertices, labels)."""
    tris, labels = [], []

    def visit(i, parent):
        n = j["nodes"][i]
        m = parent @ node_matrix(n)
        if "mesh" in n:
            for pr in j["meshes"][n["mesh"]]["primitives"]:
                p = accessor(j, data, pr["attributes"]["POSITION"]).astype(float)
                w = (np.c_[p, np.ones(len(p))] @ m.T)[:, :3]
                idx = (accessor(j, data, pr["indices"]).reshape(-1, 3) if "indices" in pr
                       else np.arange(len(w)).reshape(-1, 3))
                t = w[idx]
                c = t.mean(1)
                keep = (c[:, 0] > 2.9) & (c[:, 0] < 7) & (c[:, 1] > 0.3) & (c[:, 1] < 2.5)
                if keep.any():
                    tris.append(t[keep])
                    labels.extend([n.get("name", "")] * int(keep.sum()))
        for c in n.get("children", []):
            visit(c, m)

    for r in j["scenes"][j.get("scene", 0)]["nodes"]:
        visit(r, np.eye(4))
    return np.concatenate(tris), np.array(labels)


class Caster:
    def __init__(self, tris, labels):
        self.v0 = tris[:, 0]
        self.e1 = tris[:, 1] - self.v0
        self.e2 = tris[:, 2] - self.v0
        self.labels = labels
        self.is_glass = np.char.find(labels.astype(str), "CanopyGlass") >= 0

    def glass(self, d):
        """How far along `d` from the eye the canopy glass is, or None."""
        hits = self.hits(d, True)
        return hits[0][0] if hits else None

    def first(self, d):
        """The nearest hit along `d` from the eye that isn't the canopy glass: (t, label)."""
        hits = self.hits(d, False)
        return hits[0] if hits else None

    def hits(self, d, glass):
        """The hits along `d` from the eye, nearest first: the canopy glass's, or the rest."""
        p = np.cross(d, self.e2)
        det = (self.e1 * p).sum(1)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        s = EYE - self.v0
        u = (s * p).sum(1) * inv
        q = np.cross(s, self.e1)
        v = (q * d).sum(1) * inv
        t = (self.e2 * q).sum(1) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4)
        hit &= self.is_glass if glass else ~self.is_glass
        idx = np.where(hit)[0]
        idx = idx[np.argsort(t[idx])]
        return [(float(t[i]), str(self.labels[i])) for i in idx]


def ray(az, el):
    a, e = np.radians(az), np.radians(el)
    return np.array([np.cos(e) * np.cos(a), np.sin(e), np.cos(e) * np.sin(a)])


def edges(caster):
    """Per height on the -z side: where the pillar trim ends and the cockpit begins, and how
    far in to put the strip between them."""
    out = []
    for el in np.arange(-8.0, 30.01, 0.5):
        seq = [(az, caster.first(ray(az, el))) for az in np.arange(-56.0, -18.0, 0.1)]
        # Outward to inward: the hull's dark pillar trim, then glass, perhaps a strip of
        # hull and more glass, then the cockpit. The strip spans from the trim to the cockpit.
        trim = next((i for i, (_, h) in enumerate(seq) if h and h[1] == "Ship_TrimDark"), None)
        if trim is None:
            continue
        e = trim
        while e + 1 < len(seq) and seq[e + 1][1] is not None:
            e += 1
        inner = next((i for i in range(e + 1, min(e + 40, len(seq)))
                      if seq[i][1] and not seq[i][1][1].startswith("Ship_")), None)
        if inner is None or inner == e + 1:
            continue
        az_out, az_in = seq[e][0], seq[inner][0]
        # Just inside the glass, which hides a model drawn behind it.
        glass = min(g for g in (caster.glass(ray(az_out, el)), caster.glass(ray(az_in, el)),
                                seq[inner][1][0]) if g)
        out.append((el, az_out, az_in, glass - IN_FRONT_M))
    return out


def strip(rows, mirror):
    pos = []
    for el, az_out, az_in, t in rows:
        pos += [EYE + ray(az_out - OVERLAP_DEG, el) * t, EYE + ray(az_in + OVERLAP_DEG, el) * t]
    pos = np.array(pos)
    if mirror:
        pos[:, 2] *= -1
    idx = []
    for r in range(len(rows) - 1):
        a, b, c, d = 2 * r, 2 * r + 1, 2 * r + 2, 2 * r + 3
        idx += [a, c, b, b, c, d]
    return pos, idx


def write(rows):
    pos, idx = [], []
    for mirror in (False, True):
        p, i = strip(rows, mirror)
        idx += [k + len(pos) for k in i]
        pos += list(p)
    pos = np.array(pos, np.float32)
    idx = np.array(idx, np.uint16)
    # Each vertex's normal: the sum of its triangles', facing the eye.
    nrm = np.zeros_like(pos)
    for a, b, c in idx.reshape(-1, 3):
        n = np.cross(pos[b] - pos[a], pos[c] - pos[a])
        if np.dot(n, EYE - pos[a]) < 0:
            n = -n
        nrm[[a, b, c]] += n
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    nrm = nrm.astype(np.float32)
    pb, nb, ib = pos.tobytes(), nrm.tobytes(), idx.tobytes()
    pad = (4 - len(ib) % 4) % 4
    data = pb + nb + ib + b"\0" * pad
    data += b"\0" * ((4 - len(data) % 4) % 4)
    g = {
        "asset": {"version": "2.0", "generator": "make_pillar_fill.py"},
        "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "pillar_fill", "mesh": 0}],
        "meshes": [{"name": "pillar_fill", "primitives": [
            {"attributes": {"POSITION": 0, "NORMAL": 2}, "indices": 1, "material": 0}]}],
        "materials": [{"name": "pillar_fill", "doubleSided": True, "pbrMetallicRoughness": {
            "baseColorFactor": list(COLOUR) + [1.0], "metallicFactor": 0.2,
            "roughnessFactor": 0.8}}],
        "buffers": [{"byteLength": len(data)}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(pb), "target": 34962},
                        {"buffer": 0, "byteOffset": len(pb) + len(nb), "byteLength": len(ib),
                         "target": 34963},
                        {"buffer": 0, "byteOffset": len(pb), "byteLength": len(nb),
                         "target": 34962}],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(pos), "type": "VEC3",
             "min": pos.min(0).tolist(), "max": pos.max(0).tolist()},
            {"bufferView": 1, "componentType": 5123, "count": len(idx), "type": "SCALAR"},
            {"bufferView": 2, "componentType": 5126, "count": len(nrm), "type": "VEC3"}],
    }
    js = json.dumps(g, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    with open(OUT, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(data)))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js)
        f.write(struct.pack("<I4s", len(data), b"BIN\0") + data)


def main():
    j, data = load(MODEL)
    rows = edges(Caster(*triangles(j, data)))
    print(f"{len(rows)} heights, from {rows[0][0]:.1f} to {rows[-1][0]:.1f} degrees up")
    write(rows)
    print(OUT)


if __name__ == "__main__":
    main()
