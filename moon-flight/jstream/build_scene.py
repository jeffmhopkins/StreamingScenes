"""Builds the moon flight scene in a running JStream (the daemon, or the desktop app started
with `--mcp`) over MCP: the KR-417 (exterior and interior in one model) landed on a grey
moon, its views and story keyframes, the step-flight hotkeys, and the Moon flight show.

    python3 build_scene.py

JS_TOKEN and JS_MCP are as for ../../cockpit-3d/jstream/mcp.py. MODEL=full uses the
full-texture ship (about 411 MiB of textures) instead of the lite one (about 315 MiB).

What it makes, all with IDs that start `mf_` (story.py has the views and the show):

- `mf_ship`, a 3D group that shares its scene's space: the ship model and its cabin lights.
  The camera rides with it (its anchor), so every view is a seat in or around the ship and
  stays there as the ship moves.
- `mf_flight`, the 3D scene: the sky, the two suns, the two grounds (grey moon and rust moon,
  from ../ground), and the ship group.
- A keyframe of `mf_flight` per view and per story beat, filed in folders, each glided to
  with the `mf_glide` Move and on a hotkey, and the keyframes the show cuts to where it
  goes between a seat inside the hull and a view outside (the `mf_cut` transition).
- Channels the show and the hotkeys move: the warp, the gear, and the step-flight channels
  that move the ship (Ctrl+Alt+W/S forward and back, A/D turn, R/F climb and sink, Q/E
  slide, X and Ctrl+Alt+Shift+X/C/V recentre).
- The `mf_story` show: landed, cabin walk-through, take off, climb out, warp, arrive,
  approach and land on the rust moon, one bookmark each.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "cockpit-3d", "jstream"))
sys.path.insert(0, HERE)

from mcp import batch, init, op  # noqa: E402
import story  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "moon-flight", "ground"))
import make_ground  # noqa: E402

mg_presets = {name: make_ground.resolve(name, make_ground.presets()) for name in make_ground.presets()}
from space import G_CX, G_CY, S, W, aim_angles, gp  # noqa: E402

FULL = os.environ.get("MODEL", "lite") == "full"
SHIP = os.path.join(ROOT, "kr417-interior", "model", "animated",
                    "kr417_interior_v3_animated.glb" if FULL else "kr417_interior_v3_animated_lite.glb")
GROUNDS = {
    "mf_ground_a": ("Grey moon ground", os.path.join(ROOT, "moon-flight", "ground", "grey_moon.glb")),
    "mf_ground_b": ("Rust moon ground", os.path.join(ROOT, "moon-flight", "ground", "rust_moon.glb")),
}
ARRIVAL = os.path.join(ROOT, "cockpit-3d", "daw", "arrivals", "ringed_giant.png")
# Each moon's globe (../ground/make_globe.py), a metre across, and its preset: the rest of
# the body around its ground, out to the horizon and from space. A globe's radius is its
# preset's radius_m, the same curvature the ground falls away with, less a little so the
# ground's own hills and craters stay on top where the two overlap.
GLOBES = {"mf_globe_b": ("Rust moon (globe)", "rust_moon")}
GLOBE_SINK_M = 60.0
# The main engines' exhaust (../plume/make_plume.py): along -x from each nozzle.
PLUME = os.path.normpath(os.path.join(HERE, "..", "plume", "plume.glb"))
# Dark strips that close the gap the model leaves down each windscreen pillar.
PILLAR_FILL = os.path.normpath(os.path.join(HERE, "..", "ship", "pillar_fill.glb"))
# The two main engine nozzles on the ship's stern, metres in the ship's space.
NOZZLES = {"mf_plume_l": (-6.92, 0.47, -0.46), "mf_plume_r": (-6.92, 0.47, 0.46)}
# Where the landing pad is below the ship's origin: the gear's pads (kr417-interior README).
PAD_Y = -2.4363


def _node_matrix(n):
    """A glTF node's local transform, as a 4x4 list of rows."""
    if "matrix" in n:
        m = n["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    x, y, z, w = n.get("rotation", [0.0, 0.0, 0.0, 1.0])
    sx, sy, sz = n.get("scale", [1.0, 1.0, 1.0])
    tx, ty, tz = n.get("translation", [0.0, 0.0, 0.0])
    r = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[r[i][0] * sx, r[i][1] * sy, r[i][2] * sz, (tx, ty, tz)[i]] for i in range(3)] + [
        [0.0, 0.0, 0.0, 1.0]]


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def bounds(path):
    """A glb's bounds in metres, through its nodes' transforms, as JStream fits it: each
    mesh's box corners carried into the scene's space."""
    with open(path, "rb") as f:
        data = f.read()
    length = struct.unpack_from("<I", data, 12)[0]
    g = json.loads(data[20:20 + length])
    lo, hi = [1e9] * 3, [-1e9] * 3

    def visit(i, parent):
        nonlocal lo, hi
        node = g["nodes"][i]
        m = _mul(parent, _node_matrix(node))
        if "mesh" in node:
            for prim in g["meshes"][node["mesh"]]["primitives"]:
                a = g["accessors"][prim["attributes"]["POSITION"]]
                for corner in ([x, y, z] for x in (a["min"][0], a["max"][0])
                               for y in (a["min"][1], a["max"][1])
                               for z in (a["min"][2], a["max"][2])):
                    p = [sum(m[r][k] * corner[k] for k in range(3)) + m[r][3] for r in range(3)]
                    lo = [min(u, v) for u, v in zip(lo, p)]
                    hi = [max(u, v) for u, v in zip(hi, p)]
        for c in node.get("children", []):
            visit(c, m)

    ident = [[float(r == c) for c in range(4)] for r in range(4)]
    for root in g["scenes"][g.get("scene", 0)]["nodes"]:
        visit(root, ident)
    return lo, hi


def model_geometry(path, to_px, at=(0.0, 0.0, 0.0)):
    """The geometry that puts a model's origin at `at` (metres), through `to_px` (W or gp)."""
    lo, hi = bounds(path)
    mid = [(a + b) / 2 for a, b in zip(lo, hi)]
    c = to_px(*[at[i] + mid[i] for i in range(3)])
    return {"center": {"x": c["x"], "y": c["y"]}, "depth_px": c["z"],
            "size": {"width": S * (hi[0] - lo[0]), "height": S * (hi[1] - lo[1])}}


def src(sid, name, kind, settings):
    return {"type": "source.create", "source_id": sid, "name": name,
            "kind": {"type": "builtin", "kind": kind}, "settings": settings}


def asset(path):
    return {"type": "asset", "root": "absolute", "path": path}


def point(scene, iid, at, to_px, **kw):
    q = to_px(*at)
    g = {"center": {"x": q["x"], "y": q["y"]}, "depth_px": q["z"], "size": {"width": 60, "height": 60}}
    g.update(kw)
    return {"type": "item.add", "scene_id": scene, "item_id": iid, "source_id": iid, "geometry": g}


def must(result, what):
    text, ok = result
    if not ok:
        sys.exit(f"{what} failed")
    return text


def chan(cid, name, default, rise_fall_ms=0):
    return {"type": "channel.set", "channel": {
        "channel_id": cid, "name": name, "default": default,
        "rise_ms": rise_fall_ms, "fall_ms": rise_fall_ms}}


def drive(mid, channel, prop, at0, at1, smoothing=0, source_param=None):
    m = {"modifier_id": mid, "property": prop, "enabled": True, "clock": "engine",
         "kind": "channel", "channel_id": channel, "smoothing_ms": smoothing, "curve": "linear",
         "from": at0, "to": at1}
    if source_param:
        m["source"] = {"param": source_param}
    return m


init()
must(op({"type": "canvas.set_size", "width": 1920, "height": 1080}), "canvas")

# ---- channels ----
must(batch([
    chan("mf_warp", "Sky.Warp", 0.0),
    # The gear plays `Gear_Retract`: held at its start (gear down) at 0, played to its end
    # (stowed) at 1. See the README's limits.
    chan("mf_gear", "Ship.Gear up", 0.0),
    # The main engines' plumes: 0 off, 1 full.
    chan("mf_thrust", "Ship.Thrust", 0.0),
    # Step flight: each rests in the middle (0.5), a nudge moves it a step.
    chan("mf_fly_fwd", "Ship.Fly.Forward", 0.5),
    chan("mf_fly_up", "Ship.Fly.Climb", 0.5),
    chan("mf_fly_turn", "Ship.Fly.Turn", 0.5),
    chan("mf_fly_side", "Ship.Fly.Side", 0.5),
], "channels"), "channels")

# ---- the ship: a group that shares its scene's space ----
ship_settings = {"file": asset(SHIP), "lighting": "scene", "animation": "Gear_Retract",
                 "animation_loop": False, "animation_speed": 0.0, "reflections": True}
lights = [
    # (id, name, settings, where in the ship, metres)
    ("mf_l_cockpit", "Cockpit light", {"type": "point", "color": "#ffd9a8", "intensity": 1.6,
                                        "range_px": S * 4.0}, (2.2, 0.95, 0.0)),
    ("mf_l_crew", "Crew cabin light", {"type": "point", "color": "#ffe2bf", "intensity": 1.4,
                                       "range_px": S * 4.5}, (-0.2, 0.9, 0.0)),
    ("mf_l_cargo", "Cargo bay light", {"type": "point", "color": "#d6e4ff", "intensity": 1.4,
                                       "range_px": S * 5.0}, (-2.6, 0.7, 0.0)),
]
ed = [
    {"type": "scene.create", "scene_id": "mf_ship", "name": "KR-417 (moon flight)", "role": "group"},
    {"type": "scene.set_options", "scene_id": "mf_ship", "share_space": True},
    src("mf_ship_model", "KR-417 ship and interior", "model", ship_settings),
    {"type": "item.add", "scene_id": "mf_ship", "item_id": "mf_ship_model", "source_id": "mf_ship_model",
     "geometry": model_geometry(SHIP, gp)},
    {"type": "item.set_motion", "scene_id": "mf_ship", "item_id": "mf_ship_model", "motion": [
        drive("gear", "mf_gear", "source", 0.0, 1.0, source_param="animation_speed")]},
    # The windscreen pillars' gap filled, in the model's own frame.
    src("mf_pillar_fill", "Windscreen pillar fill", "model", {"file": asset(PILLAR_FILL), "lighting": "scene",
                                                              "casts_shadows": False}),
    {"type": "item.add", "scene_id": "mf_ship", "item_id": "mf_pillar_fill",
     "source_id": "mf_pillar_fill", "geometry": model_geometry(PILLAR_FILL, gp)},
    # The engines' plumes, added on top of what is behind them; Ship.Thrust fades them.
    src("mf_plume", "Engine plume", "model", {"file": asset(PLUME), "lighting": "unlit",
                                               "casts_shadows": False, "receives_shadows": False}),
]
for pid, nozzle in NOZZLES.items():
    ed += [{"type": "item.add", "scene_id": "mf_ship", "item_id": pid, "source_id": "mf_plume",
            "geometry": model_geometry(PLUME, gp, nozzle), "blend": "additive"},
           {"type": "item.set_motion", "scene_id": "mf_ship", "item_id": pid, "motion": [
               drive("thrust", "mf_thrust", "opacity", -1.0, 0.0, smoothing=60)]}]
for lid, name, settings, at in lights:
    ed += [src(lid, name, "light", settings), point("mf_ship", lid, at, gp)]
must(batch(ed, "ship"), "ship")

# ---- the flight scene ----
sky = {"type": "environment", "backdrop": True, "intensity": 0.35, "color": "#ffffff",
       "sky_color": "#020308", "horizon_color": "#06080d", "ground_color": "#020202",
       "stars": 0.65, "star_brightness": 1.6, "galaxy": 0.55, "nebula": 0.18,
       "nebula_color": "#3a1460", "nebula_color_2": "#0d3a5c", "sky_seed": 417,
       "warp": 0.0, "warp_ramp_s": 2.5, "warp_aim": "ahead", "warp_look_deg": 20.0,
       "sky_picture_deg": 100.0, "sky_picture_light": 0.8}
# The rust moon's sky: the same sky, with the ringed giant to arrive at. It only shows from
# the drop out of warp at the rust moon, so the giant is picked as that warp drops and is
# pinned ahead, there in full at once rather than fading in with the stars. The grey moon's
# sky has nothing to arrive at.
sky_b = dict(sky, sky_pictures={"type": "scene", "scene_id": "mf_arrivals"},
             sky_picture_reveal="at_once")
ed = [
    {"type": "scene.create", "scene_id": "mf_arrivals", "name": "Moon flight arrivals", "role": "group"},
    src("mf_arr_giant", "Ringed giant", "image", {"file": asset(ARRIVAL)}),
    {"type": "item.add", "scene_id": "mf_arrivals", "item_id": "mf_arr_giant", "source_id": "mf_arr_giant",
     "geometry": {"center": {"x": 960, "y": 540}, "size": {"width": 480, "height": 480}}},
    {"type": "scene.create", "scene_id": "mf_flight", "name": "Moon flight"},
    src("mf_sky", "Moon flight sky", "light", sky),
    src("mf_sky_b", "Moon flight sky (rust moon)", "light", sky_b),
    src("mf_sun_a", "Grey moon sun", "light", {"type": "directional", "color": "#fff3e2", "intensity": 3.4,
                                                "shadows": True, "shadow_softness": 0.15}),
    src("mf_sun_b", "Rust moon sun", "light", {"type": "directional", "color": "#ffd2a6", "intensity": 4.0,
                                                "shadows": True, "shadow_softness": 0.2}),
    # The same sun high over the rust moon, casting no shadow: from kilometres up the ship's
    # shadow map would lay a black blot on the ground far bigger than its real shadow.
    src("mf_sun_b_high", "Rust moon sun (high up)", "light", {"type": "directional", "color": "#ffd2a6",
                                                              "intensity": 4.0, "shadows": False}),
    src("mf_ambient", "Moon flight fill", "light", {"type": "ambient", "color": "#8aa0c8", "intensity": 0.12}),
    {"type": "source.create", "source_id": "mf_ship_src", "name": "KR-417 (moon flight)",
     "kind": {"type": "scene", "scene_id": "mf_ship"}},
]
for gid, (name, path) in GROUNDS.items():
    ed.append(src(gid, name, "model", {"file": asset(path), "lighting": "scene",
                                        "casts_shadows": False, "receives_shadows": True}))
for gid, (name, preset) in GLOBES.items():
    path = os.path.join(HERE, "..", "ground", preset + "_globe.glb")
    radius = mg_presets[preset]["radius_m"] - GLOBE_SINK_M
    c = W(0.0, PAD_Y - mg_presets[preset]["radius_m"], 0.0)
    ed += [src(gid, name, "model", {"file": asset(os.path.normpath(path)), "lighting": "scene",
                                     "casts_shadows": False, "receives_shadows": False}),
           {"type": "item.add", "scene_id": "mf_flight", "item_id": gid, "source_id": gid,
            "geometry": {"center": {"x": c["x"], "y": c["y"]}, "depth_px": c["z"],
                         "size": {"width": S * 2 * radius, "height": S * 2 * radius}}},
           {"type": "item.set_visible", "scene_id": "mf_flight", "item_id": gid, "visible": False}]
ed += [
    point("mf_flight", "mf_sky", (0, 0, 0), W),
    # Tilted to place the ringed giant; each rust moon keyframe sets its own tilt (story.py).
    point("mf_flight", "mf_sky_b", (0, 0, 0), W, tilt_deg=story.SKY_B_TILT_DEFAULT[0]),
    point("mf_flight", "mf_ambient", (0, 0, 0), W),
    point("mf_flight", "mf_sun_a", (0, 50, 0), W, **aim_angles(*story.SUN_A)),
    point("mf_flight", "mf_sun_b", (0, 50, 0), W, **aim_angles(*story.SUN_B)),
    point("mf_flight", "mf_sun_b_high", (0, 50, 0), W, **aim_angles(*story.SUN_B)),
]
for gid, (_, path) in GROUNDS.items():
    ed.append({"type": "item.add", "scene_id": "mf_flight", "item_id": gid, "source_id": gid,
               "geometry": model_geometry(path, W, (0.0, PAD_Y, 0.0))})
ed.append({"type": "item.add", "scene_id": "mf_flight", "item_id": "mf_ship", "source_id": "mf_ship_src",
           "geometry": story.rig_geometry(story.POSES["landed"])})
ed += [
    {"type": "item.set_visible", "scene_id": "mf_flight", "item_id": "mf_ground_b", "visible": False},
    {"type": "item.set_visible", "scene_id": "mf_flight", "item_id": "mf_sun_b", "visible": False},
    {"type": "item.set_visible", "scene_id": "mf_flight", "item_id": "mf_sun_b_high", "visible": False},
    {"type": "item.set_visible", "scene_id": "mf_flight", "item_id": "mf_sky_b", "visible": False},
] + [
    # Each sky's warp follows its channel.
    {"type": "item.set_motion", "scene_id": "mf_flight", "item_id": sid, "motion": [
        drive("warp", "mf_warp", "source", 0.0, 1.0, smoothing=30, source_param="warp")]}
    for sid in ("mf_sky", "mf_sky_b")
] + [
    # Step flight: the channels move the ship's group from its keyframe's pose. Forward is
    # along the scene's -z (the ship's nose at heading 0), 1 km either way (a motion
    # modifier reaches at most 100,000 px); climb and side 1 km; turn 180 degrees.
    {"type": "item.set_motion", "scene_id": "mf_flight", "item_id": "mf_ship", "motion": [
        drive("fly_fwd", "mf_fly_fwd", "depth", S * 1000, -S * 1000, smoothing=120),
        drive("fly_up", "mf_fly_up", "y", S * 1000, -S * 1000, smoothing=120),
        drive("fly_turn", "mf_fly_turn", "turn", -180.0, 180.0, smoothing=120),
        drive("fly_side", "mf_fly_side", "x", -S * 1000, S * 1000, smoothing=120),
    ]},
    {"type": "scene.set_camera", "scene_id": "mf_flight", "camera": story.camera("pilot")},
    {"type": "scene.set_camera_anchor", "scene_id": "mf_flight", "anchor": "mf_ship"},
]
must(batch(ed, "flight"), "flight")

# ---- the views and the story: keyframes, glides, hotkeys, the show ----
must(op({"type": "transition.create", "preset_id": "mf_glide", "name": "Moon flight glide",
         "kind": "move", "duration_ms": story.GLIDE_MS,
         "easing": {"cubic_bezier": {"x1": 1 / 3, "y1": 0.0, "x2": 2 / 3, "y2": 1.0}}}), "glide")
must(op({"type": "transition.create", "preset_id": "mf_flight_move", "name": "Moon flight: a flight leg",
         "kind": "move", "duration_ms": story.FLIGHT_MS,
         "easing": {"cubic_bezier": {"x1": 0.45, "y1": 0.0, "x2": 0.55, "y2": 1.0}}}), "flight move")
must(op({"type": "transition.create", "preset_id": "mf_cut", "name": "Moon flight cut",
         "kind": "cut", "duration_ms": 0, "easing": "linear"}), "cut")
must(batch(story.keyframes(), "keyframes"), "keyframes")
text, ok = batch(story.filing(), "folders")
if not ok:
    print("no scene folders in this JStream: the keyframes are left unfiled", file=sys.stderr)
must(batch(story.hotkeys(), "hotkeys"), "hotkeys")
must(batch([{"type": "show.set", "show": story.SHOW}], "show"), "show")
print(f"built: {len(story.KEYFRAMES)} keyframes, show {story.LENGTH_MS / 1000:.0f} s, "
      f"{len(story.SHOW['bookmarks'])} bookmarks")
