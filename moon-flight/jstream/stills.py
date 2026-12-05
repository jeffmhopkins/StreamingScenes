"""Takes a still of every view and story beat of a built moon flight scene (build_scene.py),
cutting to each keyframe and waiting for it to settle.

    python3 stills.py <folder> [keyframe ID ...]

JS_TOKEN and JS_MCP are as for build_scene.py. WAIT is how many seconds to wait after a
cut before the still (default 4).
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "cockpit-3d", "jstream"))
sys.path.insert(0, HERE)

from mcp import init, op, snap  # noqa: E402
import story  # noqa: E402

WAIT = float(os.environ.get("WAIT", "4"))


def main(out, only):
    os.makedirs(out, exist_ok=True)
    init()
    for kid, name, *_ in story.KEYFRAMES:
        if only and kid not in only:
            continue
        # The engines burn in the beats that fly.
        thrust = 1.0 if kid in story.FLIGHT or kid == "mf_b_dropout" else 0.45 if kid == "mf_b_hover" else 0.0
        op({"type": "channel.set_value", "channel_id": "mf_thrust", "value": thrust})
        # The gear is up from lift-off until over the pad. Each item's clip has long
        # since played to its end, so showing one is enough.
        op({"type": "channel.set_value", "channel_id": "mf_gear_down",
            "value": 0.0 if kid in story.GEAR_UP else 1.0})
        op({"type": "scene.switch", "scene_id": kid, "preset_id": "mf_cut"})
        time.sleep(WAIT)
        path = os.path.join(out, kid + ".png")
        print(path if snap(path) else f"no still for {kid}", "-", name)


if __name__ == "__main__":
    main(sys.argv[1], set(sys.argv[2:]))
