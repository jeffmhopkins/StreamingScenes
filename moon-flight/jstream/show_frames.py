"""Renders the Moon flight show (story.py) frame by frame from a built scene, on a machine
too slow to draw it live: holds JStream's clock, plays the show, and steps the clock a frame
at a time, saving each frame. Each pausing bookmark is continued at once.

    python3 show_frames.py <folder> [fps] [from s] [to s]

Then, for example: ffmpeg -framerate <fps> -i <folder>/%05d.png -pix_fmt yuv420p out.mp4
JS_TOKEN and JS_MCP are as for build_scene.py.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "cockpit-3d", "jstream"))
sys.path.insert(0, HERE)

from mcp import init, op, snap  # noqa: E402
import story  # noqa: E402


def main(out, fps=10.0, start=0.0, end=None):
    os.makedirs(out, exist_ok=True)
    end = story.LENGTH_MS / 1000 if end is None else end
    init()
    op({"type": "clock.hold"})
    op({"type": "show.play", "show_id": "mf_story"})
    step = 1000.0 / fps
    marks = sorted(b["at_ms"] for b in story.SHOW["bookmarks"])
    t, n, acc = 0.0, 0, 0.0
    while t < end * 1000:
        acc += step
        ms = int(acc)
        acc -= ms
        crossed = [m for m in marks if t < m <= t + ms]
        op({"type": "clock.step", "ms": ms})
        t += ms
        if crossed:
            op({"type": "show.continue"}, quiet=True)
        if t >= start * 1000:
            snap(os.path.join(out, f"{n:05d}.png"))
            n += 1
    op({"type": "show.stop"}, quiet=True)
    op({"type": "clock.release"})
    print(f"{n} frames in {out}")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], *(float(v) for v in a[1:]))
