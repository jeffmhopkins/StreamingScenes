# KR-417 v3 texture budget / size (2026-12-04)
Tex MiB = sum(w*h*4*4/3) per image (GLB image list, with mips). Before = shipped v3 at 07:11; after = rebuilt with the A-pillar slim + interior detail pass + budget stage (`scripts/export_v3.py`).

| variant | GLB MB before -> after | tex MiB before -> after | images before -> after | triangles before -> after |
|---|---|---|---|---|
| kr417_interior_v3.glb | 56.2 -> 38.3 | 651 -> 411 | 32 -> 32 | 243,976 -> 249,674 |
| kr417_interior_v3_lite.glb | 46.2 -> 31.2 | 523 -> 315 | 32 -> 32 | 243,976 -> 249,674 |
| kr417_interior_v3_ramp_open.glb | 56.2 -> 38.3 | 651 -> 411 | 32 -> 32 | 243,976 -> 249,674 |
| kr417_interior_v3_ramp_open_lite.glb | 46.2 -> 31.2 | 523 -> 315 | 32 -> 32 | 243,976 -> 249,674 |

Changes: 1K (JPEG) for floor, ramp_tread, leather, plastic (colour/normal/ORM), paint+panel ORM, FX_ORM; lite additionally 1K for paint/panel colour+normal and the A/B hull ORMs. Kept at full size: screens 1920x1080, decals, readouts, cockpit paint/panel colour+normal (full only), exterior hull A_/B_ colour+normal, FX colour/emissive. Duplicate Blender images (.001 copies, 11) are remapped before export; the GLB already stored one copy of each, so the GLB image count stays 32. The back room and cargo bay share the paint/panel/plastic/floor materials with the cockpit, so there are no separate back-room textures to shrink; the shared ORM/floor/plastic/ramp maps are what went to 1K.
Triangles +5.7k from the interior detail pass (geometry only, shared materials, no new emissives, tape or hex).
