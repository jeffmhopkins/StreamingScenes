# KR-417 v3 — animated PROPOSAL (not merged; the 4 real GLBs are untouched)

**Files**
- `out-models/proposals/kr417_interior_v3_animated_PROPOSAL.glb` (39.0 MB, 254,823 tris, 117 nodes, 8 animations)
- `out-models/proposals/kr417_interior_v3_animated_PROPOSAL_lite.glb` (31.9 MB, same geometry/animations, lite textures)
- Build: `scripts/anim_build.sh full|lite` (= `anim_proposal.py` → `gear_patch_rest.py` ×4 → `anim_json_check.py` → md5 of the real GLBs)
- Checks: `scripts/anim_checks.py`, `scripts/anim_endstate_check.py` → `work/anim_check_{full,lite}.json`, `work/anim_endstate_{full,lite}.json`, `work/anim_json_{full,lite}.json`, `work/anim_gear_check_{full,lite}.json`; shipped baselines `work/anim_check_real{,_lite}.json`
- Renders: `scripts/render_anim.py`, `scripts/render_anim_all.sh`, `scripts/anim_media.py` → `renders/anim_proposal/`

**Rest pose (no animation playing) = closed / flight-ready**: gear stowed with flush doors, ramp up, deck leaves shut, roof hatch shut, cockpit door shut.
Each node's rest TRS was patched to the first sample of its opening animation and verified by re-import (max 5 µm).

| Animation | Reverse | Frames @24 fps | Duration | Nodes (only these) | Motion |
|---|---|---|---|---|---|
| Gear_Extend | Gear_Retract | 90 | 3.75 s | 17 GR_* nodes (3 door hinges + 3×(root/swing/ext1/ext2/padgrp), nose root static) | doors open 125° → legs swing down, telescope out, splay, pads level at z −2.4363 |
| Ramp_Lower | Ramp_Raise | 72 | 3.00 s | ANIM_Ramp_hinge, ANIM_RampLeafL_hinge, ANIM_RampLeafR_hinge | deck leaves ±90° about their shipped hinges (f0–24), then ramp +24° about (−1.45, 0, −1.0875) (f24–72) |
| TopHatch_Open | TopHatch_Close | 60 | 2.50 s | ANIM_TopHatch_hinge | roof hatch at x −2.62 pops up 0.20 m on its hinge strut (f0–15), then swings 80° about its aft hinge (f15–60) |
| CockpitDoor_Open | CockpitDoor_Close | 60 | 2.50 s | ANIM_CockpitDoor_hinge | Hatch_CockpitAft swings 0→80° about (1.524, −0.40) vertical axis (aft, into the crew section) |

Every key uses flat Bézier handles (ease in/out on every stage, no overshoot). Each closing clip is the exact time-reverse of its opening (checked: 0 difference). The four families share no nodes, so they can play alone or together.

**Changes relative to the shipped geometry (needed to animate it)**
- Roof top hatch: the hull had no opening under the lid. A Ø0.67 m hole is now cut through Ship_HullGrey and Ship_HullGreyDark with an exact boolean. The lid is the existing lid faces (hull, trim, gunmetal, and the v3 inner lid), plus a small gunmetal hinge arm.
- Cockpit door: the two hinge knuckles were modelled 31 mm off the hinge axis, so they orbited it and cut into the jamb. They are now coaxial with the axis. The rest of the leaf at 80° matches the shipped door to 0.01 mm.
- Gear doors: the hinge axis is now 3 cm outboard of and 3 cm below the hinge edge, outside the skin, and the doors open 125° (was 100°). With the old axis at the door top, the hinge edge swept up to 0.1 m into the adjacent skin. At 100° with the new axis, the door touched the nose leg.

**Hinge note**: the requested TopHatch hinge (1.524, −0.40, −0.65) is the cockpit-door hinge (Hatch_CockpitAft). It is used for CockpitDoor_*. The roof crew hatch is at x −2.62 (aft hinge at (−3.09, 0, 2.19)) and is used for TopHatch_*.
