"""Makes ship/plume_ion_wide.glb: kr417-ship's wing ion-bank exhaust as one wide plume per
wing instead of six narrow ones.

It reads kr417-ship/models/plume_ion_nodiamond.glb and keeps its first nozzle's plume on
each wing, stretched by its node's transform across all six nozzles (and a little longer),
with the same material, texture and BoundsMarker, so it fits where the six did. The other
ten plumes are left out of the scene. The mesh data is unchanged.

    python3 moon-flight/ship/make_wide_ion.py
"""
import json
import os
import struct

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "kr417-ship", "models", "plume_ion_nodiamond.glb")
OUT = os.path.join(HERE, "plume_ion_wide.glb")
# How much longer than a single nozzle's plume the wide one is.
LENGTH_SCALE = 1.6


def read(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[12:16])[0]
    doc = json.loads(data[20:20 + n])
    rest = data[20 + n:]
    return doc, rest


def positions(doc, rest, mesh):
    acc = doc["accessors"][mesh["primitives"][0]["attributes"]["POSITION"]]
    view = doc["bufferViews"][acc["bufferView"]]
    start = 8 + view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    return np.frombuffer(rest, "<f4", acc["count"] * 3, start).reshape(-1, 3)


def main():
    doc, rest = read(SRC)
    meshes = {m["name"]: i for i, m in enumerate(doc["meshes"])}
    nodes = {nd.get("name"): i for i, nd in enumerate(doc["nodes"])}
    keep = []
    for side in "LR":
        boxes = [positions(doc, rest, doc["meshes"][meshes[f"Plume_IonBank_{k}_{side}"]])
                 for k in range(6)]
        lo = np.min([b.min(0) for b in boxes], axis=0)
        hi = np.max([b.max(0) for b in boxes], axis=0)
        one_lo, one_hi = boxes[0].min(0), boxes[0].max(0)
        # Scale about the nozzle (the plume's +x end) along x, and across the wing (z)
        # from one nozzle's width to all six; y stays.
        sx = LENGTH_SCALE
        sz = (hi[2] - lo[2]) / (one_hi[2] - one_lo[2])
        z_one, z_all = (one_lo[2] + one_hi[2]) / 2, (lo[2] + hi[2]) / 2
        y_one, y_all = (one_lo[1] + one_hi[1]) / 2, (lo[1] + hi[1]) / 2
        node = doc["nodes"][nodes[f"Plume_IonBank_0_{side}"]]
        node["scale"] = [sx, 1.0, float(sz)]
        node["translation"] = [float(one_hi[0] * (1 - sx)), float(y_all - y_one),
                               float(z_all - sz * z_one)]
        node["name"] = f"Plume_IonWide_{side}"
        keep.append(nodes[f"Plume_IonBank_0_{side}"])
    ship = doc["nodes"][nodes["Spaceship"]]
    ship["children"] = keep
    body = json.dumps(doc, separators=(",", ":")).encode()
    body += b" " * (-len(body) % 4)
    out = (struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(body) + len(rest))
           + struct.pack("<II", len(body), 0x4E4F534A) + body + rest)
    open(OUT, "wb").write(out)
    print(OUT, len(out), "bytes")


if __name__ == "__main__":
    main()
