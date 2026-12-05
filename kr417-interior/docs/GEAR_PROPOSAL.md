# KR-417 landing-gear PROPOSAL v3 — TRIPOD, rear legs splay outward, fully retractable (needs Jeffrey's approval; not in any shipped model)

Files (all in `out-models/proposals/`; the four real v3 GLBs are byte-identical to before — md5 re-verified after this build):
- `kr417_ramp_open_gear_PROPOSAL.glb` — ramp-open model, tripod deployed, doors open, pad undersides exactly at the ramp-tip height z -2.4363.
- `kr417_gear_stowed_PROPOSAL.glb` — ramp-closed model, gear retracted into the belly wells, doors closed and flush.
- Both contain two glTF animations, **Retract** and **Extend** (frames 0-100, 20 channels each: 3 legs x [splay hinge, swing/lift hinge, 2 telescope stages, pad group] + 3 door hinges). Each file's rest pose is its own state (deployed / stowed; `gear_patch_rest.py` run after export).
  - Retract: pad lifts level while the legs **fold in from the splay** (rear legs 48° -> vertical) -> pads fold edge-on -> 3-stage telescope collapses -> leg swings 90° aft -> lifts into the well -> door closes.
  - Extend is the exact reverse: door opens -> leg drops out of the well -> swings down -> telescopes out -> pad unfolds -> **rear legs splay outward** to 48° while the pads stay level.
- v2 (4-leg) files, script and renders are archived in `proposals/archive_v2_4leg/` and `renders/gear_proposal/archive_v2_4leg/`.
- Build: `scripts/gear_build.sh` (= `gear_proposal3.py` + `gear_patch_rest.py`), renders `scripts/render_gear3.py`, sheets `scripts/sheet_gear3.py`; images in `renders/gear_proposal/`.

## Layout (tripod)
| | Nose leg | Rear legs (x2, mirrored) |
|---|---|---|
| hinge (x, y, z) on the belly skin | 3.10, 0.00, -1.28 | -2.25, ±0.60, -1.085 |
| splay out when deployed | none (centred) | **48° outward** (about the fore-aft axis) |
| hinge-to-ball length | 0.96 m (3-stage: housing 0.55 + 2 x 0.205 ext.) | 1.73 m (housing 0.72 + 2 x 0.50 ext.) |
| pad | octagon 0.56 m dia | rectangle 0.26 x 0.52 m, always level |
| pad centre when deployed (x, y) | 3.10, 0.00 | -2.25, ±1.90 |
| door (x range, y range) | 2.24..3.24, -0.27..+0.21 (hinged on the port edge) | -3.07..-1.87, 0.37..0.82 per side (hinged on the INBOARD edge, so the leg splays away from the open door) |

- Legs never come from fins/wings: rear legs mount in the underfloor void beneath the cargo bay, aft of the ramp tip (x -1.45) and outside the ramp lane; the nose leg mounts on the keel under the cockpit/crew floor, forward of the ramp hinge.
- Doors are cut from the hull's own belly faces (split on the outline; the faces inside become the door piece, same materials/UVs, incl. the thin belly liner), so closed they match the panelling vertex-for-vertex: no gaps, steps or protrusions. Note: the nose door outline contains the pre-existing small belly service hatch (with its original hazard border) — that is existing hull detail, not new tape; it simply travels with the door.

## Deployed stance and stability (`work/gear_check_deployed.json`)
- **Rear track (pad centre to centre): 3.80 m** (4.32 m outer pad edge to edge), vs 1.10 m for the v2 4-leg aft pair (hinge spacing is 1.20 m, so the legs spread 2.6 m beyond the hinges). Wheelbase nose-to-rear-axle 5.35 m. Support triangle area 10.2 m².
- Centre of gravity is NOT in the model (no mass data). Estimates: hull-skin area centroid x -1.93 (aft-heavy because the engines/aft body carry most of the skin area) and bbox centre x -0.12; CG height about 2.7-3.0 m above ground (z ~ +0.3).
  - Skin-area-centroid CG (worst case aft): inside the footprint, 0.32 m ahead of the rear axle line (tip-back angle ~6°), 1.68 m from the nose-rear side edges (side tip ~31°).
  - Bbox-centre CG (forward): 2.1 m ahead of the rear axle (tip-back ~36°), side margin 1.08 m (tip ~20°).
  - CG x window for >= 15° static tip margin (CG on centreline, z +0.3): **-1.52 m ... +0.91 m**. For >= 10°: -1.77 ... +1.66 m. If the real CG lands near the skin centroid (-1.9), move the rear axle about 0.5 m aft or accept the thin tip-back margin; ramp loading is safe because the whole ramp (x -1.45..+0.97, |y| < 0.33) is forward of the rear axle and inside the triangle.
- Pad undersides: all three exactly z -2.4363 (= ramp tip). Rear pad bevel adds 0.018 m of rounded edge, the underside is flat.

## Checks (stowed: `work/gear_check_stowed.json`; deployed: `work/gear_check_deployed.json`)
- Stowed gear fully inside the hull: 0 vertices outside; min clearance 0.012 m above the lower of the outer skin and the hull liner; nothing above the well ceilings.
- Wells / stowed gear vs interior geometry: 0 overlaps (triangle-bbox test, conservative). Nearest interior surface above each well ceiling: nose 0.066 m, rear 0.025 m (cargo floor underside -0.65).
- Doors flush: 0 unmatched hole-boundary vertices.
- Open doors: nose door to open ramp + hatches 1.01 m, rear doors 0.67 m; open door to own leg 0.12 m (nose), 0.30 m (rear) deployed.
- Animation sweep (every 4 frames, both animations, sampled points on every leg part): no leg point inside the hull outside its hole; min distance to carved hull 0.052 m (nose) / 0.055 m (rear); min distance to own door 4 mm (nose, closed pose = door skin vs folded pad) / 10 mm (rear) — never penetrates.
- Interior meshes unchanged; the 8 screens in these files are identical to the shipped model. Pre-existing item, unrelated to the gear: `check_screens169.py` reports 7 of 8 screens at exactly 16:9 and `screen_desk` at 0.72 x 0.27 m (2.67:1) in the shipped v3 GLBs too — flagged for Jeffrey, not changed here.
- Real models: md5 of all four `kr417_interior_v3*.glb` unchanged; no GR_ nodes in them. Proposal GLBs: 254,018 triangles (shipped ramp-open 249,674: +4.3k), 39.0 MB.

## Alternatives / notes
1. Lower the hull instead (-0.86 m): no gear, but keel, ramp hinge, nacelles and lights end up on the ground, the ramp becomes very shallow and every hull-fixed height changes.
2. Longer ramp so the tip reaches the ground: ramp tip hangs ~1 m off the ship; well geometry, hinge and pose all change.
3. Fixed (non-retractable) gear — rejected, per feedback.
4. Steeper/shallower splay: 48° gives 3.80 m track. 40° = 3.1 m, 55° = 4.5 m (legs get longer: hinge-to-ball 1.51 / 2.0 m) — one constant (`THETA`) in `gear_proposal3.py`.
5. Rear axle further aft: the belly rises aft (skin -1.0 at x -3.4), the stowed pad no longer fits below the cargo floor beyond x about -2.4 hinge.
6. Nose pad is only 0.56 m dia (void under the keel is ~0.7 m); a larger pad would need the leg to stow pad-flat in a deeper well.
