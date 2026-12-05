# Moon flight

A story scene for [JStream](https://github.com/jeffmhopkins/JStream) built on the
[KR-417 interior](../kr417-interior/) model, which is the ship's hull and its cockpit, crew
cabin and cargo bay in one glTF file. The ship sits on a grey moon. You can look around
inside it, lift off, climb out, go to warp, drop out over a rust-red moon with a ringed giant
in its sky, and land. Every view and every story beat is a keyframe on a hotkey, and the
**Moon flight** show runs the whole story with one bookmark per chapter.

![Stills of every view and story beat](stills/contact_sheet.jpg)

`stills/` has each still at 1280×720, and `stills/liftoff_to_arrival.mp4` is the show from
lift-off to touchdown on the rust moon, rendered frame by frame at 6 fps and blended up to 24 fps. The
stills show the gear down even where the story has it up, because the gear only moves when
the show plays.

## Build it

Start JStream with MCP: the desktop app with `--mcp`, or the daemon
([headless guide](https://github.com/jeffmhopkins/JStream/blob/main/docs/guide/headless.md)).
Then, from a checkout of this repo:

```sh
python3 moon-flight/jstream/build_scene.py
```

`JS_TOKEN` and `JS_MCP` work as they do for [`cockpit-3d/jstream/mcp.py`](../cockpit-3d/jstream/mcp.py).
The script reads the models from this checkout by absolute path, so nothing needs copying.
It uses the lite ship (about 315 MiB of textures). Set `MODEL=full` to use the full-texture
ship instead (about 411 MiB). The full ship needs JStream's per-model memory limit at
512 MiB or more, or JStream halves its largest textures to fit.

Two more scripts work on a built scene:

- `python3 moon-flight/jstream/stills.py <folder> [keyframe ID ...]` cuts to each keyframe and
  saves a still.
- `python3 moon-flight/jstream/show_frames.py <folder> [fps] [from s] [to s]` holds JStream's
  clock and renders the show frame by frame, for a machine that can't draw it live.

## What it makes

Every ID starts with `mf_`.

| ID | What it is |
|---|---|
| `mf_flight` | The 3D scene: the sky, two suns, two grounds and the ship. |
| `mf_ship` | A 3D group that shares the scene's space. It holds the ship model twice, one shown at a time: `mf_ship_model` raises the gear (`Gear_Retract`) and `mf_ship_land` lowers it (`Gear_Extend`), each played from its start when its source restarts (the gear timelines, below). It also holds three cabin lights (cockpit, crew cabin, cargo bay), a belly glow under the hull that follows the throttle, the KR-417's own exhaust from [`kr417-ship`](../kr417-ship/README.md#throttle-behaviour): four plume-length tiers (`mf_plume_t025` to `mf_plume_t100`), the wing ion banks as one wide plume per wing (`mf_plume_ion`, from [`ship/make_wide_ion.py`](ship/make_wide_ion.py), which stretches one of kr417-ship's six nozzle plumes across all six) and six RCS jet groups (`mf_rcs_*`), all additive, and `mf_pillar_fill`, which closes a gap the model leaves down each windscreen pillar (see [`ship/make_pillar_fill.py`](ship/make_pillar_fill.py)). The scene's camera **rides with it** (its camera anchor), so every view is a seat in or around the ship and moves with the ship. |
| `mf_ground_a`, `mf_ground_b` | The grey moon and the rust moon, from [`ground/`](ground/). |
| `mf_globe_b` | The whole rust moon as a globe, 160 km across, from [`ground/make_globe.py`](ground/make_globe.py). Its centre is where the rust ground's curve puts it, so the globe from far out and the ground close in are the same moon. The ground only reaches 40 km from the pad, so the show never flies from one to the other: it shows the globe from far out and cuts to the ground from a few km up, where the ground reaches past the horizon, and hides the globe there. |
| `mf_sun_a`, `mf_sun_b` | Each moon's sun: a directional light that casts the ship's shadow. The grey moon's sun is about 35° up: high enough that the ship's shadow falls near it as it lifts off, low enough that crater rims still throw shadows. |
| `mf_sun_b_high` | The rust moon's sun with no shadows, for the beats kilometres up. From that high the ship's shadow map would lay a black blot on the ground. |
| `mf_sky` | The grey moon's environment backdrop: stars, galaxy, a little nebula, and the warp, which is driven by the `mf_warp` channel. It has nothing to arrive at. |
| `mf_sky_b` | The rust moon's backdrop: the same sky, with the ringed giant to arrive at (`mf_arrivals`). It takes over as the ship drops out of warp, so the giant is placed ahead, and its `sky_picture_reveal` is `at_once`, so the giant is there in full as the warp ends instead of fading in with the stars. It is tilted 7 degrees near the moon, which puts the giant just above the horizon, and 11 degrees and turned 22 degrees left at the drop out of warp, which puts the giant beside the moon rather than behind it. |
| `mf_story` | The Moon flight show. |

### Views

These are keyframes of `mf_flight`, in the scene's **Views** folder, at the landed pose.

| Hotkey | View |
|---|---|
| Ctrl+Alt+1 | Outside: front three-quarter |
| Ctrl+Alt+2 | Outside: low side |
| Ctrl+Alt+3 | Pilot's seat |
| Ctrl+Alt+4 | Pilot's seat, looking down |
| Ctrl+Alt+5 | Cockpit, looking back |
| Ctrl+Alt+6 | Crew cabin, looking forward |
| Ctrl+Alt+7 | Crew cabin, looking aft |
| Ctrl+Alt+8 | Cargo bay |
| Ctrl+Alt+9 | Outside: chase |

### Story beats

These are keyframes in the **Story** folder. Each one sets where the ship is, which moon and
sun are out, and a view. A beat that moves the ship a long way glides over 9 s; the rest
glide over 2.2 s.

| Hotkey | Beat |
|---|---|
| Ctrl+Alt+Shift+1 | Landed on the grey moon |
| Ctrl+Alt+Shift+2 | Lift off (15 m straight up, from the ground) |
| Ctrl+Alt+Shift+3 | Moving off (from beside and behind, level) |
| Ctrl+Alt+Shift+4 | Climb out (wide chase, 1.8 km up) |
| Ctrl+Alt+Shift+5 | Leaving the moon (pilot) |
| Ctrl+Alt+Shift+6 | Warp (no ground; press Ctrl+Alt+Shift+W for the streaks) |
| (none) | Out of warp: the pilot's seat, 400 km out with the whole rust moon ahead and the ringed giant beside it. The show cuts here as the warp drops. |
| (none) | Closing on the rust moon: the pilot's seat, 290 km out, the moon a little larger |
| Ctrl+Alt+Shift+7 | Arriving at the rust moon: chase, 4 km up over its ground with the horizon curving away. The show cuts here from the globe. |
| (none) | Coming down: chase, 1.5 km up |
| Ctrl+Alt+Shift+8 | Final approach (pilot, looking down) |
| Ctrl+Alt+Shift+9 | Over the pad (from below) |
| Ctrl+Alt+Shift+0 | Down on the rust moon |

### Other keys

| Hotkey | What it does |
|---|---|
| Ctrl+Alt+G | Gear up (plays the `mf_gear_up` timeline) |
| Ctrl+Alt+Shift+G | Gear down (plays the `mf_gear_down` timeline) |
| Ctrl+Alt+Shift+W / Ctrl+Alt+Shift+Q | Warp in, warp out |
| Ctrl+Alt+T / Ctrl+Alt+Shift+T | Engines on, engines off |
| Ctrl+Alt+W / S | Step flight: forward / back 50 m |
| Ctrl+Alt+A / D | Step flight: turn 15° left / right |
| Ctrl+Alt+R / F | Step flight: climb / sink 20 m |
| Ctrl+Alt+Q / E | Step flight: slide 50 m left / right |
| Ctrl+Alt+X, Ctrl+Alt+Shift+X / C / V | Put the ship back on its keyframe's pose: forward, climb, turn, side |

Step flight is a stand-in for real piloting (see [Limits](#limits)). Each key nudges one of
the `Ship.Fly.*` channels, which ramp the ship's group from whatever pose the current
keyframe gives it, up to 1 km either way. Forward and side follow the scene's axes, not the
ship's heading. For free looking around, inside or out, use the editor's **Fly** mode
(camera mode, then F). It flies the camera without collision.

### The show

**Moon flight** runs for 2:36 and has seven pausing bookmarks:

| Bookmark | What happens |
|---|---|
| Landed on the grey moon | Two outside views of the ship on its gear |
| Aboard | Cargo bay, crew cabin, cockpit, then the pilot's seat |
| Lift off | Engines up in the pilot's seat, then from the ground: straight up to a hover as the gear folds away, then off slowly, curving up and away with its nose following the path |
| Climb out | Over the craters and away until the moon is a curve below |
| Warp | The sky streams past |
| Arriving at the rust moon | Drop out of warp 400 km out with the rust moon ahead and the ringed giant beside it, and close on it. Then cut to 4 km over its ground and come down |
| Approach and landing | Approach, then from behind, braking to a stop over the pad, nose up. From under the ship, looking up as the gear comes down, and from the ground at the side, lowered slowly onto its gear |

Where the show goes between a seat inside the hull and a view outside it, it cuts instead
of gliding, so the camera never flies through the hull: it cuts to the new view with the
ship still where it was, then the beat's Move flies the ship on from there. Those extra
keyframes are in the scene's **Show cuts** folder. The view and beat hotkeys always glide,
so pressing an outside view from a seat inside glides the camera out through the hull.

Near the ground the show moves the ship the way a hovering ship would: each of those beats
has its own Move and easing (`MOVES` in `story.py`). It lifts straight up and eases into a
hover, moves off slowly and curves up and away in three legs, each pitched further nose up, brakes to a stop over the pad, and lowers itself
the last metres slowly. The lift-off and the touchdown are seen from a camera that stands
still on the ground (`WORLD_CAMERAS` in `story.py`), so the ship moves through the frame
and the ground stays put. The departure is seen from a camera that travels beside the
ship but stays level (`TRACKING`), so its nose is seen pitching up with the path. Every outside view is on the same side of the ship, so its
screen direction holds across the cuts.

At its end the show goes back to the first bookmark.

### Gear timelines

The gear goes up or down by two timelines in `mf_flight`, which the show's cues and the
gear hotkeys play. `mf_gear_up` restarts `mf_ship_model`'s source and sets Ship.Gear down
to 0; `mf_gear_down` restarts `mf_ship_land`'s source and sets it to 1. Each item's clip
plays once from the restart and holds at its end. A source setting can't be driven by a
channel, so the two clips are two items. Both stay drawn, the hidden one faded out by the
channel, so a restart reaches the one about to show. Playing a model's clip again on
`source.restart` needs a JStream with
[JStream PR 2170](https://github.com/jeffmhopkins/JStream/pull/2170); an older one holds
each item at its clip's end, so the gear never moves.

### Channels

| ID | Name | What it does |
|---|---|---|
| `mf_warp` | Sky.Warp | The sky's warp, 0 to 1. |
| `mf_thrust` | Ship.Thrust | The throttle, 0 (off) to 1, as `kr417-ship`'s Thrusters.Amount. It scales the hull's engine and thruster glows and the plumes' brightness, and picks the plume length. The show runs it at 45% for lift-off and the approach and 100% in flight. |
| `mf_thr_tier1`–`mf_thr_tier4`, `mf_thr_ion` | Ship.Thrust.* | Follow `mf_thrust`; don't set them. Each fades in one plume-length tier, and the ion banks light only at full throttle. |
| `mf_rcs_pitch_pos` and the other five `mf_rcs_*` | Ship.RCS.* | Fire one RCS jet group, 0 to 1. The show doesn't use them. |
| `mf_gear_down` | Ship.Gear down | Which ship item shows: 0 the one that raises the gear, 1 the one that lowers it. The gear timelines set it. |
| `mf_fly_fwd`, `mf_fly_up`, `mf_fly_turn`, `mf_fly_side` | Ship.Fly.* | Step flight. Each rests at 0.5. |

## The ground

[`ground/make_ground.py`](ground/make_ground.py) makes a cratered ground as a glTF model from a
preset in [`ground/presets.json`](ground/presets.json). Every moon or asteroid comes from the
same generator. A preset only sets numbers: colour, plains colour and amount, roughness,
metallic, crater density, depth and rim height, hill relief and width, rim brightness, grit,
pebbles, and the body's radius, which sets how fast the ground curves away to the horizon.
A preset can name a `base` and set only what differs from it.

```sh
python3 moon-flight/ground/make_ground.py --list         # the presets
python3 moon-flight/ground/make_ground.py rust_moon      # one preset, into ground/
python3 moon-flight/ground/make_ground.py --all          # every preset not marked "build": false
```

[`ground/make_globe.py`](ground/make_globe.py) makes the same body seen from far off: a
sphere one metre across whose surface comes from the same preset (colour, plains, craters,
roughness, metallic). Scale it to twice the preset's `radius_m` and put its centre that far
below the pad, and it lines up with the ground, which curves on the same sphere.

```sh
python3 moon-flight/ground/make_globe.py rust_moon       # into ground/rust_moon_globe.glb
```

| Preset | Look | Built here |
|---|---|---|
| `grey_moon` | A large grey moon: worn hills, many craters, dark plains in the distance | yes |
| `rust_moon` | A smaller rust-red moon, 80 km in radius: rougher hills, fresher craters, a nearer horizon | yes |
| `dark_asteroid` | A small dark asteroid: a steeply curving horizon, a faint sheen | no |
| `ice_moon` | A pale, smoother, shinier icy moon with blue-grey plains | no |

Each ground reaches 40 km from its landing pad, on a grid that is about 0.3 m apart at the pad
and coarser toward the edge (about 200,000 vertices, 20 MB). The pad is flat and sits at the
model's origin. Fine grit and pebbles come from a detail texture and normal map that repeat
every `tile_m` metres (20 m). The detail texture holds only small features, a sixteenth of
the tile or less, so its repeats don't line up into a visible grid when the ground is seen
from altitude. Everything larger is in the mesh and its vertex colours: craters, hills,
plains, bright rims, and a blotchy `mottle` of colour around the pad. Because the base colour is in
the vertex colours, the ground's model **Color** setting tints it live, and a value binding
or keyframe can change that tint. Roughness and metallic are baked into the file. To change
them live, JStream would need to let a model's own materials take those settings (see
[Limits](#limits)).

## Limits

The story's keyframe Moves fly the ship over the ground, so they need a JStream build that
draws the models of a Move in depth against each other. The giant showing in full as the
warp ends needs a build with the sky's `sky_picture_reveal` setting; an older one fades it
in with the stars. An older build draws each model of
a Move in its own layer with no depth test against the others, and the moon can show in
front of the ship until the Move ends.

A Move that starts while another is still running loses the ship until it ends
([JStream issue 2164](https://github.com/jeffmhopkins/JStream/issues/2164)), so each story beat starts after the Move before it has finished.

These are things JStream can't do yet. The scene works around them, and each one is a
general engine feature rather than something specific to this scene.

- **Walking with collision and real piloting.** JStream has no walk or vehicle mode yet,
  only the editor's Fly camera, which has no collision or gravity. This scene uses keyframes
  for the cabin walk-through and story, and stepped channels for flying. The Pilot plan
  (walk mode, vehicle mode, interactables) covers what's needed: walk mode with
  collision against model meshes for the cabin, and vehicle mode with free-flight handling
  to fly the `mf_ship` group with the camera in the seat.
- **Two clips on one model.** A model source plays one named clip, and a cue or hotkey
  can't change which, so the gear's two clips are two copies of the ship (above). The ramp,
  roof hatch and cockpit door clips would each need a copy too. This needs a way to play
  several of a model's clips, or to pick the clip from an action.
- **Live roughness and metallic on a file's materials.** A model's Roughness and
  Metallic settings only apply to built-in shapes. A file's materials keep their own values.
- **Step flight moves along the scene's axes**, not the ship's heading, because a motion
  modifier moves an item in its scene's space.

The ship's screens show the model's placeholder cards. Any source can go on them through the
model's texture slots (`screen_center` and the rest; see the
[interior README](../kr417-interior/README.md#texture-memory-and-screens)).

## Files

| Path | What it is |
|---|---|
| `jstream/build_scene.py` | Builds everything over MCP |
| `jstream/story.py` | The views, poses, story beats, hotkeys and the show |
| `jstream/space.py` | Units and axes: metres to scene pixels (100 px a metre), light aims |
| `jstream/stills.py`, `jstream/show_frames.py` | Captures |
| `ground/make_ground.py`, `ground/presets.json` | The ground generator and its presets |
| `ground/grey_moon.glb`, `ground/rust_moon.glb` | The two grounds the scene uses |
| `ground/make_globe.py`, `ground/rust_moon_globe.glb` | The globe generator (a whole moon from a ground preset) and the rust moon's globe |
| `../kr417-ship/models/` | The plume, ion bank and RCS models the ship uses (not copied here) |
| `ship/make_pillar_fill.py`, `ship/pillar_fill.glb` | The windscreen pillar fill: dark strips that close the gap the model leaves down each pillar, seen from the pilot's seat |
| `stills/` | Stills and the preview video, rendered with JStream on software Vulkan (lavapipe) |
