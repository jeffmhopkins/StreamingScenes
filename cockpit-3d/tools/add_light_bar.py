"""Makes the ledge's light bar live: it shows a strip of the screens atlas, so a scene can
light it from the centre outward to a level.

    python3 tools/add_light_bar.py model/cockpit.gltf

build_cockpit.py sweeps the light bar along the underside of the ledge's nose, over the
three monitors and up over the crown, on the glowing `led_amber` material, joined into the
`dashboard` node. This tool, run on the finished model, moves the bar (the one connected part
of `dashboard`'s `led_amber` that spans the bank) onto the `screens` material, mapping the
atlas strip BAR_AT: u runs across the strip with the bar's x, left end to right end, so the
middle of the strip is over the middle of the centre monitor, and v is the strip's middle
row. A box centred in the strip, from nothing to the strip's width, lights the bar from the
centre out. The bar keeps its own place in the model, so no second model is needed (a
second model costs a renderer full-screen layers of its own).

It paints the strip amber on the placeholder atlas `textures/screens.jpg`, between bands of
black BAR_GUARD pixels high, so the bar looks lit, as before, until a live source fills the
strip. A model it has already changed (no bar left on `led_amber`), and an atlas whose strip is
already painted, are left alone.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from live_readouts import ATLAS_H, ATLAS_W, Gltf, parts  # noqa: E402

# The strip on the 1920 x 1080 atlas: under the readouts' LED rows, over the soft keys'
# strip (softkeys.KEY_STRIP), in the space right of the desk that nothing else maps.
BAR_AT = (1280, 1016, 640, 32)
# Black above and below the strip, so the atlas's smaller mip levels, which a distant bar
# samples, don't blend in the LED rows over it or the soft keys under it.
BAR_GUARD = 12
AMBER = (255, 140, 13)   # led_amber's colour, (1.0, 0.55, 0.05)
MIN_SPAN = 1.0           # m: the bar spans the bank; no other amber part comes near


def main(path):
    m = Gltf(path)
    g = m.g
    mats = [mt["name"] for mt in g["materials"]]
    screens, amber = mats.index("screens"), mats.index("led_amber")
    dash = next(nd for nd in g["nodes"] if nd.get("name") == "dashboard")
    mesh = g["meshes"][dash["mesh"]]
    bx, by, bw, bh = BAR_AT
    moved = 0
    for p in list(mesh["primitives"]):
        if p["material"] != amber:
            continue
        pos = m.read(p["attributes"]["POSITION"])
        idx = m.read(p["indices"]).reshape(-1, 3)
        part = parts(pos, idx.ravel())
        span = {k: np.ptp(pos[idx[part == k]].reshape(-1, 3)[:, 0]) for k in np.unique(part)}
        bar = [k for k, s in span.items() if s > MIN_SPAN]
        if not bar:
            continue
        assert len(bar) == 1, f"{len(bar)} amber parts span the bank in dashboard"
        on = part == bar[0]
        tris = idx[on]
        used = np.unique(tris)
        local = np.full(len(pos), -1)
        local[used] = np.arange(len(used))
        x = pos[used, 0]
        u = (bx + (x - x.min()) / (x.max() - x.min()) * bw) / ATLAS_W
        v = np.full(len(used), (by + bh / 2) / ATLAS_H)
        attrs = {"POSITION": m.add(pos[used], 34962, minmax=True),
                 "TEXCOORD_0": m.add(np.stack([u, v], 1), 34962)}
        for k in ("NORMAL", "TANGENT"):
            if k in p["attributes"]:
                attrs[k] = m.add(m.read(p["attributes"][k])[used], 34962)
        mesh["primitives"].append({"attributes": attrs, "indices": m.add(local[tris].ravel(), 34963),
                                   "material": screens})
        rest = idx[~on]
        if len(rest):
            p["indices"] = m.add(rest.ravel(), 34963)
        else:
            mesh["primitives"].remove(p)
        moved += len(tris)
    if moved:
        m.save()
        print(f"light bar: {moved} triangles onto `screens`, strip {BAR_AT}")
    else:
        print("no light bar left on led_amber: already live")
    from PIL import Image, ImageDraw
    tex = os.path.join(os.path.dirname(path), "textures", "screens.jpg")
    atlas = Image.open(tex).convert("RGB")
    box = (bx, by - BAR_GUARD, bx + bw, by + bh + BAR_GUARD)
    was = np.asarray(atlas.crop(box)).astype(int)
    d = ImageDraw.Draw(atlas)
    d.rectangle((bx, by - BAR_GUARD, bx + bw - 1, by + bh + BAR_GUARD - 1), fill=(0, 0, 0))
    d.rectangle((bx, by, bx + bw - 1, by + bh - 1), fill=AMBER)
    # A JPEG save is lossy: save only when the strip or its bands aren't painted yet (within
    # what a save at this quality leaves of flat colour), so running it again changes nothing.
    if np.abs(was - np.asarray(atlas.crop(box)).astype(int)).max() > 24:
        atlas.save(tex, quality=92, subsampling=0)
        print("painted the strip on", tex)


if __name__ == "__main__":
    main(sys.argv[1])
