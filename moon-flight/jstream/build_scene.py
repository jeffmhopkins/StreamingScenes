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
# The KR-417's own engine plumes, ion banks and RCS jets (kr417-ship/README.md), in the
# same frame and scale as the ship.
KR_MODELS = os.path.normpath(os.path.join(HERE, "..", "..", "kr417-ship", "models"))
# Throttle: the plume of each length tier and the channel that fades it in.
PLUME_TIERS = [("mf_plume_t025", "plume_t025_nodiamond.glb", "mf_thr_tier1", "25%"),
               ("mf_plume_t050", "plume_t050_nodiamond.glb", "mf_thr_tier2", "50%"),
               ("mf_plume_t075", "plume_t075_nodiamond.glb", "mf_thr_tier3", "75%"),
               ("mf_plume_t100", "plume_t100_nodiamond.glb", "mf_thr_tier4", "100%")]
# The wing ion banks as one wide plume per wing (ship/make_wide_ion.py), not six.
ION = ("mf_plume_ion", os.path.normpath(os.path.join(HERE, "..", "ship", "plume_ion_wide.glb")),
       "mf_thr_ion")
RCS = ["pitch_pos", "pitch_neg", "yaw_pos", "yaw_neg", "roll_pos", "roll_neg"]
# Dark strips that close the gap the model leaves down each windscreen pillar.
PILLAR_FILL = os.path.normpath(os.path.join(HERE, "..", "ship", "pillar_fill.glb"))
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


def drive(mid, channel, prop, at0, at1, smoothing=0, source_param=None, material=None):
    m = {"modifier_id": mid, "property": prop, "enabled": True, "clock": "engine",
         "kind": "channel", "channel_id": channel, "smoothing_ms": smoothing, "curve": "linear",
         "from": at0, "to": at1}
    if source_param:
        m["source"] = {"param": source_param}
        if material:
            m["source"]["material"] = material
    return m


def glow(mid, channel, material, smoothing=60):
    """A material's glow following `channel`: off at 0, the file's strength at 1 (an emissive
    strength modifier adds to a rest of 1; kr417-ship/README.md)."""
    return drive(mid, channel, "source", -1.0, 0.0, smoothing, "emissive_strength", material)


def follower(cid, name, default, inputs, combine="latest"):
    """A channel that follows Ship.Thrust: each input maps the throttle 0..1 linearly from
    `from` to `to`, combined by `combine` (kr417-ship's thr_tier and thr_ion channels)."""
    return {"type": "channel.set", "channel": {
        "channel_id": cid, "name": name, "default": default, "combine": combine,
        "inputs": [{"kind": "channel", "channel_id": "mf_thrust", "from": a, "to": b,
                    "curve": "linear", "smoothing_ms": 0} for a, b in inputs]}}


init()
must(op({"type": "canvas.set_size", "width": 1920, "height": 1080}), "canvas")

# ---- channels ----
must(batch([
    chan("mf_warp", "Sky.Warp", 0.0),
    # The throttle, as kr417-ship's Thrusters.Amount: 0 off, 1 full. It scales the engine
    # glows and picks the plume length; the ion banks light only at full.
    # Which of the ship's two items shows (below): 0 the one that raises the gear, 1 the one
    # that lowers it.
    chan("mf_gear_down", "Ship.Gear down", 1.0),
    chan("mf_thrust", "Ship.Thrust", 0.0),
    follower("mf_thr_tier1", "Ship.Thrust.Plume 25%", 0.0, [(0.0, 4.0), (2.0, -2.0)], "min"),
    follower("mf_thr_tier2", "Ship.Thrust.Plume 50%", 0.0, [(-1.0, 3.0), (3.0, -1.0)], "min"),
    follower("mf_thr_tier3", "Ship.Thrust.Plume 75%", 0.0, [(-2.0, 2.0), (4.0, 0.0)], "min"),
    follower("mf_thr_tier4", "Ship.Thrust.Plume 100%", 0.0, [(-3.0, 1.0)]),
    follower("mf_thr_ion", "Ship.Thrust.Ion banks", 0.0, [(-9.0, 1.0)]),
] + [
    # The RCS jets, one channel a group: 0 off, 1 firing.
    chan(f"mf_rcs_{g}", "Ship.RCS." + g.replace("_pos", " +").replace("_neg", " -"), 0.0)
    for g in RCS
] + [
    # Step flight: each rests in the middle (0.5), a nudge moves it a step.
    chan("mf_fly_fwd", "Ship.Fly.Forward", 0.5),
    chan("mf_fly_up", "Ship.Fly.Climb", 0.5),
    chan("mf_fly_turn", "Ship.Fly.Turn", 0.5),
    chan("mf_fly_side", "Ship.Fly.Side", 0.5),
], "channels"), "channels")

# ---- the ship: a group that shares its scene's space ----
# The ship is two items of the same model, one shown at a time: one plays `Gear_Retract`
# and one `Gear_Extend`, each once and held at its end, from when its source restarts. A
# source setting can't be driven, so the gear goes up or down by showing the other item and
# restarting its source (the gear timelines, story.py). Both stay in the program, faded out
# by Ship.Gear down rather than hidden, so a restart reaches the one about to show.
ship_settings = {"file": asset(SHIP), "lighting": "scene", "animation": "Gear_Retract",
                 "animation_loop": False, "animation_speed": 1.0, "reflections": True}
land_settings = dict(ship_settings, animation="Gear_Extend")


def hull_glows():
    """The engine, thruster and ion glows on the hull, following the throttle."""
    return [glow("thr_engine", "mf_thrust", "kr_engine_glow"),
            glow("thr_rcs", "mf_thrust", "kr_thruster_glow"),
            glow("thr_ion", "mf_thr_ion", "kr_ion_glow")]


lights = [
    # (id, name, settings, where in the ship, metres)
    ("mf_l_cockpit", "Cockpit light", {"type": "point", "color": "#ffd9a8", "intensity": 1.6,
                                        "range_px": S * 4.0}, (2.2, 0.95, 0.0)),
    ("mf_l_crew", "Crew cabin light", {"type": "point", "color": "#ffe2bf", "intensity": 1.4,
                                       "range_px": S * 4.5}, (-0.2, 0.9, 0.0)),
    ("mf_l_cargo", "Cargo bay light", {"type": "point", "color": "#d6e4ff", "intensity": 1.4,
                                       "range_px": S * 5.0}, (-2.6, 0.7, 0.0)),
    # Under the belly: the engines' glow thrown back up on it and the gear, by the throttle
    # (off at 0, below).
    ("mf_l_belly", "Belly glow", {"type": "point", "color": "#c4d8ff", "intensity": 0.0,
                                  "range_px": S * 9.0}, (-0.5, -4.5, 0.0)),
]
ed = [
    {"type": "scene.create", "scene_id": "mf_ship", "name": "KR-417 (moon flight)", "role": "group"},
    {"type": "scene.set_options", "scene_id": "mf_ship", "share_space": True},
    src("mf_ship_model", "KR-417 ship and interior", "model", ship_settings),
    {"type": "item.add", "scene_id": "mf_ship", "item_id": "mf_ship_model", "source_id": "mf_ship_model",
     "geometry": model_geometry(SHIP, gp)},
    {"type": "item.set_motion", "scene_id": "mf_ship", "item_id": "mf_ship_model", "motion": [
        drive("gear_way", "mf_gear_down", "opacity", 0.0, -1.0)] + hull_glows()},
    # The same ship with its gear coming down, shown first: its gear is down.
    src("mf_ship_land", "KR-417 ship and interior, gear down", "model", land_settings),
    {"type": "item.add", "scene_id": "mf_ship", "item_id": "mf_ship_land", "source_id": "mf_ship_land",
     "geometry": model_geometry(SHIP, gp)},
    {"type": "item.set_motion", "scene_id": "mf_ship", "item_id": "mf_ship_land", "motion": [
        drive("gear_way", "mf_gear_down", "opacity", -1.0, 0.0)] + hull_glows()},
    # The windscreen pillars' gap filled, in the model's own frame.
    src("mf_pillar_fill", "Windscreen pillar fill", "model", {"file": asset(PILLAR_FILL), "lighting": "scene",
                                                              "casts_shadows": False}),
    {"type": "item.add", "scene_id": "mf_ship", "item_id": "mf_pillar_fill",
     "source_id": "mf_pillar_fill", "geometry": model_geometry(PILLAR_FILL, gp)},
]


def exhaust(iid, name, filename, motion):
    """One of the KR-417's exhaust models, where the ship is, added on top (additive)."""
    path = os.path.join(KR_MODELS, filename)
    return [src(iid, name, "model", {"file": asset(path), "lighting": "scene",
                                     "casts_shadows": False, "receives_shadows": False}),
            {"type": "item.add", "scene_id": "mf_ship", "item_id": iid, "source_id": iid,
             "geometry": model_geometry(path, gp), "blend": "additive"},
            {"type": "item.set_motion", "scene_id": "mf_ship", "item_id": iid, "motion": motion}]


# The engines' plumes: one length tier at a time, by the throttle, each brighter with it.
for iid, filename, tier, label in PLUME_TIERS:
    ed += exhaust(iid, f"KR-417 plumes, {label} length", filename, [
        glow("plume_eng", "mf_thrust", "kr_engine_plume"),
        glow("plume_rcs", "mf_thrust", "kr_thruster_plume"),
        drive("tier_fade", tier, "opacity", -1.0, 0.0, smoothing=60)])
ed += exhaust(ION[0], "KR-417 ion bank plumes, one per wing", ION[1], [
    glow("ion_plume", ION[2], "kr_engine_plume"),
    drive("ion_fade", ION[2], "opacity", -1.0, 0.0, smoothing=60)])
for g in RCS:
    ed += exhaust(f"mf_rcs_{g}", f"KR-417 RCS {g} jets", f"rcs_{g}_nodiamond.glb", [
        glow("rcs_plume", f"mf_rcs_{g}", "kr_thruster_plume", 40),
        glow("rcs_glow", f"mf_rcs_{g}", "rcs_glow", 40),
        drive("rcs_fade", f"mf_rcs_{g}", "opacity", -1.0, 0.0, smoothing=40)])
for lid, name, settings, at in lights:
    ed += [src(lid, name, "light", settings), point("mf_ship", lid, at, gp)]
ed.append({"type": "item.set_motion", "scene_id": "mf_ship", "item_id": "mf_l_belly", "motion": [
    drive("belly", "mf_thrust", "source", 0.0, 9.0, 200, "intensity")]})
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
for _kid, (pid, ms, (x1, y1, x2, y2)) in story.MOVES.items():
    must(op({"type": "transition.create", "preset_id": pid, "name": f"Moon flight: {pid[3:]}",
             "kind": "move", "duration_ms": ms,
             "easing": {"cubic_bezier": {"x1": x1, "y1": y1, "x2": x2, "y2": y2}}}), pid)
must(op({"type": "transition.create", "preset_id": "mf_cut", "name": "Moon flight cut",
         "kind": "cut", "duration_ms": 0, "easing": "linear"}), "cut")
must(batch(story.keyframes(), "keyframes"), "keyframes")
text, ok = batch(story.filing(), "folders")
if not ok:
    print("no scene folders in this JStream: the keyframes are left unfiled", file=sys.stderr)
must(batch(story.gear_timelines(), "gear"), "gear")
must(batch(story.hotkeys(), "hotkeys"), "hotkeys")
must(batch([{"type": "show.set", "show": story.SHOW}], "show"), "show")
print(f"built: {len(story.KEYFRAMES)} keyframes, show {story.LENGTH_MS / 1000:.0f} s, "
      f"{len(story.SHOW['bookmarks'])} bookmarks")
