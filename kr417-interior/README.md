# KR-417 interior

The KR-417 interior for [JStream](https://github.com/jeffmhopkins/JStream): a real-metre glTF model of the r15 ship's cockpit, crew cabin, cargo bay and boarding spaces, with closed and ramp-open static variants, lite textures, and one animated model.

This folder is only the interior models, docs and a few stills. It does not change [`kr417-ship`](../kr417-ship/), the DAW cockpit, `s_3d`, or the cockpit sky source `l_env` and its `warp` channel. Scene and show wiring for JStream is left to a follow-up; import these glbs into the collection from this folder.

## Models

Scale is **1.0**, in real metres, aligned to the r15 ship (`spaceship_r15_ship_2k_d.glb`) and to [`cockpit-3d`](../cockpit-3d/) at the same scale. The cockpit was turned −90° so the pilot faces the nose. The seated **pilot eye** is at ship **x 2.80**, **z 0.57** (deck z −0.65).

| File | What it is |
|---|---|
| [`model/kr417_interior_v3.glb`](model/kr417_interior_v3.glb) | Reviewed static model, closed / flight-ready (ramp up, deck leaves shut, hatch and cockpit door shut). Full textures. |
| [`model/kr417_interior_v3_lite.glb`](model/kr417_interior_v3_lite.glb) | Same geometry as the closed static model, lite textures. |
| [`model/kr417_interior_v3_ramp_open.glb`](model/kr417_interior_v3_ramp_open.glb) | Reviewed static model with the belly ramp at the 24° boarding pose and the deck leaves open. Full textures. |
| [`model/kr417_interior_v3_ramp_open_lite.glb`](model/kr417_interior_v3_ramp_open_lite.glb) | Same geometry as the ramp-open static model, lite textures. |
| [`model/animated/kr417_interior_v3_animated.glb`](model/animated/kr417_interior_v3_animated.glb) | One model with eight animations (see below), the tripod retractable gear, and the fixed cockpit-door crew-side normals. Full textures. Renamed from `kr417_interior_v3_animated_PROPOSAL.glb`. |
| [`model/animated/kr417_interior_v3_animated_lite.glb`](model/animated/kr417_interior_v3_animated_lite.glb) | Same geometry and animations as the animated model, lite textures. Renamed from `kr417_interior_v3_animated_PROPOSAL_lite.glb`. |

The rest pose of the animated model (no clip playing) is **closed / flight-ready**: gear stowed with flush doors, ramp up, deck leaves shut, roof hatch shut, cockpit door shut.

## Animations

All clips are at 24 fps, with flat Bézier handles (ease in/out, no overshoot). Each closing clip is the exact time-reverse of its opening. The four families share no nodes, so they can play **independently** or together.

| Animation | Reverse | Frames | Duration | What moves |
|---|---|---|---|---|
| `Gear_Extend` | `Gear_Retract` | 90 | 3.75 s | 17 `GR_*` nodes (three door hinges and three legs). Doors open 125°, then the legs swing down, telescope, splay, and the pads level at z −2.4363. |
| `Ramp_Lower` | `Ramp_Raise` | 72 | 3.00 s | `ANIM_Ramp_hinge`, `ANIM_RampLeafL_hinge`, `ANIM_RampLeafR_hinge`. Deck leaves ±90° (frames 0–24), then the ramp +24° (frames 24–72). |
| `TopHatch_Open` | `TopHatch_Close` | 60 | 2.50 s | `ANIM_TopHatch_hinge`. The roof hatch at x −2.62 pops up 0.20 m (frames 0–15), then swings 80° about its aft hinge (frames 15–60). |
| `CockpitDoor_Open` | `CockpitDoor_Close` | 60 | 2.50 s | `ANIM_CockpitDoor_hinge`. `Hatch_CockpitAft` swings 0→80° about the vertical axis at (1.524, −0.40), aft into the crew section. |

A fuller write-up, including hinge notes and the geometry changes needed to animate the hatch and door, is in [`docs/ANIM_PROPOSAL.md`](docs/ANIM_PROPOSAL.md). That file still uses the old `*_PROPOSAL.glb` names; the committed files dropped the suffix. Gear design notes are in [`docs/GEAR_PROPOSAL.md`](docs/GEAR_PROPOSAL.md).

## Texture memory and screens

Texture memory with mipmaps (see [`docs/TEXTURE_BUDGET_v3.md`](docs/TEXTURE_BUDGET_v3.md)):

| Variant | Texture memory | Use when |
|---|---|---|
| Full (`kr417_interior_v3.glb` and the other non-lite files) | ~411 MiB | JStream's per-model texture limit is at least **512 MiB**. |
| Lite (`*_lite.glb`) | ~315 MiB | Safer if the limit is tight; still needs headroom under 512 MiB. |

There are **eight** screens, each with a 1920×1080 texture: `screen_center`, `screen_left`, `screen_right`, `screen_side_left`, `screen_side_right`, `screen_overhead_left`, `screen_overhead_right`, and `screen_desk`. `screen_desk` is the only non-16:9 panel: 0.72 × 0.27 m, **2.67:1**.

## Known issues

- During `Ramp_Lower`, the ramp deck leaves pass through the boarding steps. The steps sit inside the leaves' swing arc; the same intersection is already present in the static ramp-open pose.
- The cockpit door grazes the jamb lining (`Interior_Crew`) by about **22 mm** mid-swing (worst around frame 36 of `CockpitDoor_Open`).
- The **static** v3 glbs still have the flipped cockpit-door crew-side (aft cap) normals. That is fixed only in the animated glbs.

## Docs and previews

| File | What it is |
|---|---|
| [`docs/ANIM_PROPOSAL.md`](docs/ANIM_PROPOSAL.md) | Animation names, timings, rest pose, and the hatch/door geometry changes. |
| [`docs/GEAR_PROPOSAL.md`](docs/GEAR_PROPOSAL.md) | Tripod retractable gear design and checks. |
| [`docs/TEXTURE_BUDGET_v3.md`](docs/TEXTURE_BUDGET_v3.md) | Full vs lite texture budget. |
| [`docs/VIEWS.txt`](docs/VIEWS.txt) | Walkthrough camera list used for the stills. |
| [`previews/contact_sheet_full.jpg`](previews/contact_sheet_full.jpg) | Contact sheet of the static interior views. |
| [`previews/02_pilot_pov_human.jpg`](previews/02_pilot_pov_human.jpg) | Pilot POV at a human-eye field of view, from the seated eye (x 2.80, z 0.57). |
| [`previews/anim_contact_sheet.jpg`](previews/anim_contact_sheet.jpg) | Contact sheet of the animated clips. |
| [`previews/gear_side_compare.jpg`](previews/gear_side_compare.jpg) | Side comparison of the retractable gear. |

v1 and v2 models, Blender work files, and videos are not in this folder.
