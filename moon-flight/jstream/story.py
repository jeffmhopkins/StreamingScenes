"""The moon flight's views, story beats, hotkeys and show.

A keyframe of `mf_flight` is one shot: where the ship is (a pose of its group), which
ground and sun are out, and where the camera sits in or around the ship. The camera rides
with the ship (the scene's anchor), so a view keeps its seat as the ship flies.

- VIEWS: seats in and around the ship, at the landed pose on the grey moon. Ctrl+Alt+1 to 9.
- BEATS: the story, each a pose and a view. Ctrl+Alt+Shift+1 to 9 (and 0, -).
- SHOW: the Moon flight show: one bookmark a chapter, keyframe markers for the glides, cues
  for the gear and the warp.
"""
import math

from space import S, W, gp

GLIDE_MS = 2200     # between views, and between beats that don't fly far
FLIGHT_MS = 9000    # a leg of the flight: a beat that moves the ship a long way

# The suns: the direction their light travels, world axes (+y up). The grey moon's is about
# 35 degrees up from the ship's right and a little ahead, so the ship's shadow falls near it
# as it lifts off, the craters still throw shadows, and the
# outside views see its lit side; the rust moon's is higher, from ahead and to the right.
SUN_A = (-0.72, -0.57, 0.39)
SUN_B = (-0.45, -0.62, 0.64)

# ---- where the camera sits, in the ship's own space (metres: +x the nose, +y up) ----
# The pilot's eye: 14 cm above the README's seated eye (y 0.57), sitting up a little to see
# over the dash screens. ship/make_pillar_fill.py uses the same eye.
EYE = (2.80, 0.71, 0.0)
STAND = 1.0                  # a standing eye: the deck (-0.65) plus 1.65 m


def cam(eye, look, fov):
    return {"position": gp(*eye), "target": gp(*look), "fov_deg": fov, "roll_deg": 0.0,
            "depth_sort": True}


CAMERAS = {
    # A little below level and 50 degrees high: the windscreen fills the view, the dash
    # along the bottom and the overhead console only a band at the top.
    "pilot": cam(EYE, (8.8, 0.3, 0.0), 50),
    "pilot_down": cam(EYE, (8.0, -2.2, 0.0), 62),
    "cockpit_back": cam((3.55, 0.75, 0.35), (1.2, 0.35, -0.2), 70),
    "crew_fwd": cam((-0.9, STAND, 0.25), (3.0, 0.65, 0.0), 70),
    "crew_aft": cam((1.15, STAND, -0.2), (-3.0, 0.55, 0.1), 70),
    "cargo": cam((-1.3, STAND, 0.35), (-4.5, 0.2, -0.1), 70),
    "front34": cam((15.0, 0.2, 13.0), (0.5, -0.3, 0.0), 40),
    "low_side": cam((5.0, -1.4, 16.0), (-0.5, -0.2, 0.0), 42),
    "chase": cam((-24.0, 5.0, 7.0), (1.5, 0.0, 0.0), 44),
    "chase_wide": cam((-60.0, 18.0, 30.0), (0.0, -2.0, 0.0), 40),
    # Under the ship, looking up at the gear as it comes down.
    "under": cam((1.5, -7.5, 4.5), (-0.6, -1.4, 0.0), 64),
}


# Cameras that stand still on the ground rather than ride with the ship: (eye, look, fov)
# in metres, in the pad's frame (to_ship). A keyframe places one relative to the ship's pose, so across a Move the
# ship's offset and the camera's ease together and the camera holds still in the world:
# the ship moves through a fixed frame, as a camera on a tripod would see it.
WORLD_CAMERAS = {
    # Low and wide on the grey moon's pad, side on: the lift off and the hover.
    "pad_wide": ((10.0, -1.2, 23.0), (0.0, 7.5, 0.0), 56),
    # Behind and to the side of the ship as it moves off and curves up and away: it travels
    # with the ship but stays level (TRACKING), so the nose is seen pitching up with the path.
    "depart_side": ((-9.0, 3.0, 24.0), (3.0, 0.0, 0.0), 42),
    # Low on the rust moon's pad, side on: the last of the descent and the touchdown.
    "pad_side": ((7.0, -1.5, 20.0), (-0.5, 7.0, 0.0), 55),
}


# Ground cameras that travel with the ship's position but not its pitch: their points are
# offsets from the ship in the pad's frame.
TRACKING = {"depart_side"}
ROLL_SIGN = -1.0


def to_ship(point, pose, tracking=False):
    """A point of the pad's frame (metres, the ship's own axes on the pad: nose +x, up +y,
    its right side +z) in the ship's own space at `pose`, pitched nose up about its z."""
    (x, y, z), heading, pitch = pose
    assert heading == 0.0, "only level-heading poses place a ground camera"
    # The world's -z is the ship's +x, and the world's +x its +z.
    if tracking:
        dx, dy, dz = point
    else:
        dx, dy, dz = point[0] + z, point[1] - y, point[2] - x
    p = math.radians(-pitch)
    return (dx * math.cos(p) + dy * math.sin(p), -dx * math.sin(p) + dy * math.cos(p), dz)


def camera(name, pose="landed"):
    """The camera of view `name` for a keyframe with the ship at `pose`."""
    if name not in WORLD_CAMERAS:
        return CAMERAS[name]
    eye, look, fov = WORLD_CAMERAS[name]
    track = name in TRACKING
    c = cam(to_ship(eye, POSES[pose], track), to_ship(look, POSES[pose], track), fov)
    # The camera's up is the ship's up: roll it back by the pitch, so it stays level.
    c["roll_deg"] = ROLL_SIGN * POSES[pose][2]
    return c


# ---- where the ship is: world metres, heading (degrees, 0 = nose to -z), pitch (nose up) ----
POSES = {
    "landed": ((0.0, 0.0, 0.0), 0.0, 0.0),
    # Straight up off the pad to a hover, nose level, before moving off.
    "hover": ((0.0, 15.0, 0.0), 0.0, 0.0),
    # Moving off: low and gathering speed, then curving up, the nose following the path.
    "depart_a": ((0.0, 22.0, -50.0), 0.0, 10.0),
    "depart_b": ((0.0, 70.0, -170.0), 0.0, 22.0),
    "liftoff": ((0.0, 160.0, -380.0), 0.0, 22.0),
    "climb": ((0.0, 1800.0, -5200.0), 0.0, 22.0),
    "high": ((0.0, 7000.0, -16000.0), 0.0, 8.0),
    # Out of warp 400 km out from the rust moon (radius 80 km; its centre is 80 km below
    # the pad), short of the pad (the ship's nose points -z), so the moon is a globe ahead,
    # and closing on it for a while, nose down toward its centre. Its ground only shows
    # from a few km up, where it reaches past the horizon; the show cuts there rather than
    # flying a globe into a ground that only covers 40 km of it.
    "far": ((0.0, 40000.0, 400000.0), 0.0, -14.0),
    "closing": ((0.0, 28000.0, 290000.0), 0.0, -17.5),
    "arrive": ((0.0, 3800.0, 11000.0), 0.0, -9.0),
    "descent": ((0.0, 1500.0, 5000.0), 0.0, -8.0),
    "approach": ((0.0, 380.0, 1300.0), 0.0, -6.0),
    # Braking over the pad: forward way killed, nose up in the flare.
    "brake": ((0.0, 14.0, 0.0), 0.0, 7.0),
    # Hanging over the pad, level, gear coming down; then lowered straight down.
    "final": ((0.0, 14.0, 0.0), 0.0, 0.0),
    "settled": ((0.0, 0.0, 0.0), 0.0, 0.0),
}


def rig_geometry(pose):
    """The ship group's geometry for a pose: its canvas centre is the ship's origin, at one
    pixel a pixel, turned so the nose (the model's +x) points along the heading."""
    (x, y, z), heading, pitch = pose
    c = W(x, y, z)
    return {"center": {"x": c["x"], "y": c["y"]}, "depth_px": c["z"],
            "size": {"width": 1920, "height": 1080},
            "turn_deg": 90.0 + heading, "rotation_deg": -pitch, "tilt_deg": 0.0}


# The world as a beat sees it: which ground and which sun are out.
WORLDS = {
    "grey": {"mf_ground_a": True, "mf_ground_b": False, "mf_sun_a": True, "mf_sun_b": False,
             "mf_sky": True, "mf_sky_b": False},
    "space": {"mf_ground_a": False, "mf_ground_b": False, "mf_sun_a": True, "mf_sun_b": False,
              "mf_sky": True, "mf_sky_b": False},
    # Over the rust moon its ground reaches past the horizon, so its globe is hidden: during a
    # Move, JStream draws the globe over the ground's deeper craters, as holes to the sky.
    "rust": {"mf_ground_a": False, "mf_ground_b": True, "mf_sun_a": False, "mf_sun_b": True,
             "mf_sky": False, "mf_sky_b": True, "mf_globe_b": False},
    # Kilometres up over the rust moon: its sun without shadows (build_scene.py).
    "rust_high": {"mf_ground_a": False, "mf_ground_b": True, "mf_sun_a": False, "mf_sun_b": False,
                  "mf_sun_b_high": True, "mf_sky": False, "mf_sky_b": True, "mf_globe_b": False},
    # The rust moon from far out: only its globe. The show cuts to its ground a few km up.
    "rust_far": {"mf_ground_a": False, "mf_ground_b": False, "mf_sun_a": False, "mf_sun_b": True,
                 "mf_sky": False, "mf_sky_b": True, "mf_globe_b": True},
}
for _world in WORLDS.values():
    _world.setdefault("mf_sun_b_high", False)

# (keyframe ID, name, pose, world, camera, folder, hotkey)
VIEWS = [
    ("mf_v_front", "Outside: front three-quarter", "landed", "grey", "front34", "mf_views", "Ctrl+Alt+Digit1"),
    ("mf_v_low", "Outside: low side", "landed", "grey", "low_side", "mf_views", "Ctrl+Alt+Digit2"),
    ("mf_v_pilot", "Pilot's seat", "landed", "grey", "pilot", "mf_views", "Ctrl+Alt+Digit3"),
    ("mf_v_pilot_down", "Pilot's seat, looking down", "landed", "grey", "pilot_down", "mf_views", "Ctrl+Alt+Digit4"),
    ("mf_v_cockpit_back", "Cockpit, looking back", "landed", "grey", "cockpit_back", "mf_views", "Ctrl+Alt+Digit5"),
    ("mf_v_crew_fwd", "Crew cabin, looking forward", "landed", "grey", "crew_fwd", "mf_views", "Ctrl+Alt+Digit6"),
    ("mf_v_crew_aft", "Crew cabin, looking aft", "landed", "grey", "crew_aft", "mf_views", "Ctrl+Alt+Digit7"),
    ("mf_v_cargo", "Cargo bay", "landed", "grey", "cargo", "mf_views", "Ctrl+Alt+Digit8"),
    ("mf_v_chase", "Outside: chase", "landed", "grey", "chase", "mf_views", "Ctrl+Alt+Digit9"),
]
BEATS = [
    ("mf_b_landed", "1 Landed on the grey moon", "landed", "grey", "front34", "mf_story", "Ctrl+Alt+Shift+Digit1"),
    ("mf_b_hover", "2 Lift off", "hover", "grey", "pad_wide", "mf_story", "Ctrl+Alt+Shift+Digit2"),
    ("mf_b_liftoff", "3 Moving off", "depart_a", "grey", "depart_side", "mf_story", "Ctrl+Alt+Shift+Digit3"),
    ("mf_b_depart2", "3b Curving up", "depart_b", "grey", "depart_side", "mf_story", None),
    ("mf_b_depart3", "3c Climbing away", "liftoff", "grey", "depart_side", "mf_story", None),
    ("mf_b_climb", "4 Climb out", "climb", "grey", "chase_wide", "mf_story", "Ctrl+Alt+Shift+Digit4"),
    ("mf_b_high", "5 Leaving the moon", "high", "grey", "pilot", "mf_story", "Ctrl+Alt+Shift+Digit5"),
    ("mf_b_warp", "6 Warp", "high", "space", "pilot", "mf_story", "Ctrl+Alt+Shift+Digit6"),
    ("mf_b_dropout", "6b Out of warp", "far", "rust_far", "pilot", "mf_story", None),
    ("mf_b_closing", "6c Closing on the rust moon", "closing", "rust_far", "pilot", "mf_story", None),
    ("mf_b_arrive", "7 Arriving at the rust moon", "arrive", "rust_high", "chase", "mf_story", "Ctrl+Alt+Shift+Digit7"),
    ("mf_b_descent", "7b Coming down", "descent", "rust_high", "chase", "mf_story", None),
    ("mf_b_approach", "8 Final approach", "approach", "rust", "pilot_down", "mf_story", "Ctrl+Alt+Shift+Digit8"),
    ("mf_b_brake", "8b Braking over the pad", "brake", "rust", "chase", "mf_story", None),
    ("mf_b_final", "9 Over the pad", "final", "rust", "under", "mf_story", "Ctrl+Alt+Shift+Digit9"),
    ("mf_b_settled", "10 Down on the rust moon", "settled", "rust", "pad_side", "mf_story", "Ctrl+Alt+Shift+Digit0"),
]
KEYFRAMES = VIEWS + BEATS
FOLDERS = {"mf_views": "Views", "mf_story": "Story", "mf_cuts": "Show cuts"}
# Beats that fly the ship a long way glide over a flight leg, the rest over a glide.
FLIGHT = {"mf_b_liftoff", "mf_b_depart2", "mf_b_depart3", "mf_b_climb", "mf_b_high", "mf_b_closing", "mf_b_arrive", "mf_b_descent",
          "mf_b_approach", "mf_b_brake", "mf_b_final", "mf_b_settled"}


# Seats inside the hull. A glide between one of these and a view outside would fly the
# camera through the hull, so the show cuts there instead (see _build).
INSIDE = {"pilot", "pilot_down", "cockpit_back", "crew_fwd", "crew_aft", "cargo"}
# How long after a cut through the hull the beat's own Move starts.
CUT_LEAD_MS = 100


# Beats the show cuts to: dropping out of warp shows the rust moon there at once, and the
# arrival cuts from the globe far off to a few km over its ground.
CUT_BEATS = {"mf_b_dropout", "mf_b_arrive"}
# Beats whose view the show cuts to, like a cut through the hull, before their Move: the
# touchdown cuts from under the ship to the side.
CUT_VIEW_BEATS = {"mf_b_hover", "mf_b_liftoff", "mf_b_brake", "mf_b_final", "mf_b_settled"}
# Beats with their own Move, for how a ship moves near the ground: it lifts straight up and
# eases into a hover, moves off slowly and builds speed, brakes to a stop over the pad, and
# lowers itself the last metres slowly. (preset ID, length ms, cubic Bezier x1, y1, x2, y2)
MOVES = {
    "mf_b_hover": ("mf_lift", 6000, (0.42, 0.0, 0.3, 1.0)),
    # Moving off: from rest, gathering speed, then on along the curve without a pause.
    "mf_b_liftoff": ("mf_depart", 5000, (0.45, 0.0, 1.0, 1.0)),
    "mf_b_depart2": ("mf_arc", 4000, (0.0, 0.0, 1.0, 1.0)),
    "mf_b_depart3": ("mf_arc_on", 5000, (0.0, 0.0, 1.0, 1.0)),
    "mf_b_brake": ("mf_brake", 10000, (0.1, 0.55, 0.25, 1.0)),
    "mf_b_final": ("mf_level", 2500, (0.33, 0.0, 0.3, 1.0)),
    "mf_b_settled": ("mf_settle", 9000, (0.3, 0.25, 0.25, 1.0)),
}


def preset(kid):
    if kid in CUT_IDS or kid in CUT_BEATS:
        return "mf_cut"
    if kid in MOVES:
        return MOVES[kid][0]
    return "mf_flight_move" if kid in FLIGHT else "mf_glide"


# The rust moon's sky is tilted to place the ringed giant: 7 degrees puts it just above the
# horizon near the surface; from the drop out of warp, with the ship's nose down toward the
# far-off globe, more tilt and a turn put it beside the globe in the windscreen. A Move
# between the two swings it up and across as the ship comes down. (tilt, turn) degrees.
SKY_B_TILT = {"far": (11.0, -22.0), "closing": (11.0, -22.0)}
SKY_B_TILT_DEFAULT = (7.0, 0.0)


def sky_b_geometry(pose):
    c = W(0.0, 0.0, 0.0)
    return {"center": {"x": c["x"], "y": c["y"]}, "depth_px": c["z"],
            "size": {"width": 60, "height": 60},
            "tilt_deg": SKY_B_TILT.get(pose, SKY_B_TILT_DEFAULT)[0],
            "turn_deg": SKY_B_TILT.get(pose, SKY_B_TILT_DEFAULT)[1]}


def keyframes(base="mf_flight"):
    out = []
    for kid, name, pose, world, view, _, _ in KEYFRAMES + CUTS:
        out += [{"type": "scene.create_variant", "scene_id": kid, "variant_of": base, "name": name},
                {"type": "scene.set_camera", "scene_id": kid, "camera": camera(view, pose)},
                {"type": "item.set_geometry", "scene_id": kid, "item_id": "mf_ship",
                 "geometry": rig_geometry(POSES[pose])},
                {"type": "scene.set_transitions", "scene_id": kid, "transition_in": preset(kid)}]
        out += [{"type": "item.set_visible", "scene_id": kid, "item_id": item, "visible": shown}
                for item, shown in WORLDS[world].items()]
        if world.startswith("rust"):
            out.append({"type": "item.set_geometry", "scene_id": kid, "item_id": "mf_sky_b",
                        "geometry": sky_b_geometry(pose)})
    return out


def filing(base="mf_flight"):
    return ([{"type": "folder.create", "folder_id": fid, "name": name, "scene_id": base}
             for fid, name in FOLDERS.items()]
            + [{"type": "scene.set_folder", "scene_id": kid, "folder_id": folder}
               for kid, _, _, _, _, folder, _ in KEYFRAMES + CUTS])


def _go(kid):
    return {"type": "scene.switch", "scene_id": kid, "preset_id": preset(kid)}


# The gear: the ship is two items, one playing `Gear_Retract` and one `Gear_Extend`
# (build_scene.py), and Ship.Gear down shows one. Each timeline restarts one's source, so
# its clip plays from the start, and shows it.
GEAR_ITEMS = {"up": "mf_ship_model", "down": "mf_ship_land"}
# The beats between lift-off and the gear coming down over the pad.
GEAR_UP = {"mf_b_hover", "mf_b_liftoff", "mf_b_depart2", "mf_b_depart3", "mf_b_climb", "mf_b_high", "mf_b_warp", "mf_b_dropout",
           "mf_b_closing", "mf_b_arrive", "mf_b_descent", "mf_b_approach", "mf_b_brake"}


def gear_timelines(base="mf_flight"):
    return [{"type": "timeline.set", "scene_id": base, "timeline": {
        "timeline_id": f"mf_gear_{way}", "name": f"Gear {way}", "duration_ms": 100,
        "cues": [{"at_ms": 0, "action": {"type": "source.restart", "source_id": item}},
                 {"at_ms": 0, "action": _value("mf_gear_down", float(way == "down"))}]}}
        for way, item in GEAR_ITEMS.items()]


def _gear(way):
    return {"type": "timeline.play", "timeline_id": f"mf_gear_{way}"}


def _value(cid, value, fade_ms=0):
    a = {"type": "channel.set_value", "channel_id": cid, "value": value}
    if fade_ms:
        a["fade_ms"] = fade_ms
    return a


# Step flight: (key, channel, step, ramp ms). Forward and side 50 m a step, climb 20 m,
# turn 15 degrees (the channels' ranges, 1 km either way, are in build_scene.py).
FLY_KEYS = [
    ("W", "mf_fly_fwd", 0.025, 1500), ("S", "mf_fly_fwd", -0.025, 1500),
    ("A", "mf_fly_turn", -15 / 360, 1200), ("D", "mf_fly_turn", 15 / 360, 1200),
    ("R", "mf_fly_up", 0.01, 1200), ("F", "mf_fly_up", -0.01, 1200),
    ("Q", "mf_fly_side", -0.025, 1500), ("E", "mf_fly_side", 0.025, 1500),
]
FLY_CHANNELS = ["mf_fly_fwd", "mf_fly_up", "mf_fly_turn", "mf_fly_side"]


def hotkeys():
    out = [{"type": "hotkey.set", "chord": key, "action": _go(kid)}
           for kid, _, _, _, _, _, key in KEYFRAMES if key]
    out += [{"type": "hotkey.set", "chord": "Ctrl+Alt+Key" + key,
             "action": {"type": "channel.nudge", "channel_id": cid, "by": by, "fade_ms": ms}}
            for key, cid, by, ms in FLY_KEYS]
    # X puts the ship back on its keyframe's pose (each flight channel back to the middle).
    # A hotkey runs one action, so it takes four: Ctrl+Alt+X and Ctrl+Alt+Shift+X/C/V.
    for chord, cid in zip(["Ctrl+Alt+KeyX", "Ctrl+Alt+Shift+KeyX", "Ctrl+Alt+Shift+KeyC", "Ctrl+Alt+Shift+KeyV"],
                          FLY_CHANNELS):
        out.append({"type": "hotkey.set", "chord": chord, "action": _value(cid, 0.5, 1500)})
    out += [{"type": "hotkey.set", "chord": "Ctrl+Alt+KeyG", "action": _gear("up")},
            {"type": "hotkey.set", "chord": "Ctrl+Alt+Shift+KeyG", "action": _gear("down")},
            {"type": "hotkey.set", "chord": "Ctrl+Alt+KeyT", "action": _value("mf_thrust", 1.0, 1000)},
            {"type": "hotkey.set", "chord": "Ctrl+Alt+Shift+KeyT", "action": _value("mf_thrust", 0.0, 1000)},
            {"type": "hotkey.set", "chord": "Ctrl+Alt+Shift+KeyW", "action": _value("mf_warp", 1.0, 2500)},
            {"type": "hotkey.set", "chord": "Ctrl+Alt+Shift+KeyQ", "action": _value("mf_warp", 0.0, 1500)}]
    return out


# ---- the show ----
SEC = 1000
# (bookmark id, name, length, [(offset ms, keyframe ID or an action)], note)
CHAPTERS = [
    ("landed", "Landed on the grey moon", 14 * SEC, [
        (0, "mf_b_landed"),
        # On its gear: the gear-down item, held at its clip's end, without a restart.
        (0, _value("mf_gear_down", 1.0)),
        (0, _value("mf_warp", 0.0)),
        (0, _value("mf_thrust", 0.0)),
        (7 * SEC, "mf_v_low"),
    ],
     "The KR-417 sits on its tripod gear on a grey moon. It is one glTF model, hull and "
     "interior together, lit by a low sun that throws the crater rims into long shadows."),
    ("aboard", "Aboard", 24 * SEC, [
        (0, "mf_v_cargo"),
        (6 * SEC, "mf_v_crew_fwd"),
        (12 * SEC, "mf_v_cockpit_back"),
        (18 * SEC, "mf_v_pilot"),
    ],
     "Inside: the cargo bay, forward through the crew cabin to the cockpit, and into the "
     "pilot's seat. Each stop is a keyframe of the scene, so a key or a note glides there."),
    # Spool up in the seat, then from the ground: straight up to a hover with the gear
    # coming up, a beat, and away from behind, slowly at first.
    ("liftoff", "Lift off", 25 * SEC, [
        (0, "mf_v_pilot"),
        (1 * SEC, _value("mf_thrust", 0.45, 2000)),
        (3 * SEC, "mf_b_hover"),
        (4 * SEC, _gear("up")),
        # From beside and behind it, level: moving off, then curving up and away, the nose
        # pitching up with the path.
        (10 * SEC, "mf_b_liftoff"),
        (10 * SEC, _value("mf_thrust", 1.0, 3000)),
        (15200, "mf_b_depart2"),
        (19300, "mf_b_depart3"),
    ],
     "Engines up in the seat, then from the ground: the ship lifts straight up to a hover, "
     "its gear folding away, moves off slowly and curves up and away, its nose following "
     "the path."),
    ("climb", "Climb out", 18 * SEC, [
        (0, "mf_b_climb"),
        (9 * SEC, "mf_b_high"),
    ],
     "Climbing out over the craters, then up and away until the moon is a curve below."),
    ("warp", "Warp", 14 * SEC, [
        (0, "mf_b_warp"),
        (500, _value("mf_warp", 1.0, 2500)),
    ],
     "Warp. The stars stream past; nothing else is out here."),
    ("arrive", "Arriving at the rust moon", 21 * SEC, [
        (0, _value("mf_warp", 0.0, 1500)),
        (0, "mf_b_dropout"),
        (1500, "mf_b_closing"),
        (11 * SEC, "mf_b_arrive"),
        (11 * SEC + CUT_LEAD_MS, "mf_b_descent"),
    ],
     "Dropping out of warp with the rust-red moon ahead and a ringed giant beside it, "
     "closing on it, then a few km over its ground and coming down."),
    # Each beat starts once the Move before it has ended: a Move that starts while another
    # runs loses the ship (README, Limits).
    ("approach", "Approach and landing", 40 * SEC, [
        (0, "mf_b_approach"),
        # From behind: braking to a stop over the pad, nose up.
        (9500, "mf_b_brake"),
        (9500, _value("mf_thrust", 0.7, 2000)),
        # Under the ship, level, hanging there as the gear comes down.
        (20 * SEC, "mf_b_final"),
        (20 * SEC, _value("mf_thrust", 0.45, 2000)),
        (21 * SEC, _gear("down")),
        # From the side on the ground: lowered slowly onto the gear.
        (26 * SEC, "mf_b_settled"),
        (35500, _value("mf_thrust", 0.0, 2000)),
    ],
     "Down through the approach, braking to a stop over the pad, the gear coming down "
     "under the ship, and from the side, lowered slowly onto its gear."),
]


def _build():
    """The show, and the extra keyframes it cuts to. Where a beat goes from a seat inside
    the hull to a view outside it, or back, the show cuts instead of gliding: to the beat's
    view where the ship still is (a keyframe of CUTS), and the beat's own Move starts
    CUT_LEAD_MS later and flies the ship on from there."""
    by_id = {k[0]: k for k in KEYFRAMES}
    bookmarks, cues, markers, cuts = [], [], [], []
    t, prev = 0, None
    for bid, name, length, beats, note in CHAPTERS:
        bookmarks.append({"bookmark_id": "mf_" + bid, "name": name, "at_ms": t, "note": note})
        for n, (off, what) in enumerate(beats):
            at = t + off
            if not isinstance(what, str):
                cues.append({"cue_id": f"mf_{bid}_{n}", "at_ms": at, "action": what})
                continue
            kid, _, pose, world, view, _, _ = by_id[what]
            how = preset(what)
            through = (by_id[prev][4] in INSIDE) != (view in INSIDE) if prev else False
            if prev and what not in CUT_BEATS and (through or what in CUT_VIEW_BEATS):
                _, _, was_pose, was_world, _, _, _ = by_id[prev]
                if (was_pose, was_world) == (pose, world):
                    how = "mf_cut"
                else:
                    cut = f"{kid}_cut"
                    cuts.append((cut, f"Cut to {by_id[what][1]}", was_pose, was_world, view,
                                 "mf_cuts", None))
                    markers.append({"marker_id": f"mf_{bid}_{n}_cut", "at_ms": at,
                                    "keyframe_id": cut, "preset_id": "mf_cut"})
                    at += CUT_LEAD_MS
            markers.append({"marker_id": f"mf_{bid}_{n}", "at_ms": at,
                            "keyframe_id": what, "preset_id": how})
            prev = what
        t += length
    return {
        "show_id": "mf_story",
        "name": "Moon flight",
        "program": [{"clip_id": "mf_c_flight", "scene_id": "mf_flight", "length_ms": t}],
        "keyframes": markers,
        "sequences": [{"track_id": "s1", "name": "Gear and warp", "cues": cues}],
        "bookmarks": bookmarks,
        "end": {"type": "go_to", "bookmark_id": "mf_landed"},
        "next_monitor": "still",
    }, t, cuts


CUT_IDS = set()
SHOW, LENGTH_MS, CUTS = _build()
CUT_IDS = {k[0] for k in CUTS}

if __name__ == "__main__":
    import json
    print(json.dumps(SHOW, indent=1))
    print(f"{LENGTH_MS / 1000:.0f} s, {len(SHOW['bookmarks'])} bookmarks, S = {S}")
