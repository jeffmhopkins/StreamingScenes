"""The moon flight's units and axes, shared by build_scene.py, story.py and the capture
scripts.

Everything is laid out in metres, with glTF's axes: +y up.

- The world: the landing pad on the grey moon is the origin. At heading 0 the ship's nose
  points along -z, the way JStream's sky warps when its warp is aimed ahead.
- The ship: the KR-417 model's own space (kr417-interior/README.md): +x is the nose,
  the seated pilot's eye is at (2.80, 0.57, 0), the deck at y -0.65 and the gear's pads at
  y -2.4363.

JStream's scene space is in pixels with +y down. S pixels make a metre.
"""
import math

S = 100.0
# The scene's (and the ship group's) canvas centre, where a metre's origin lands.
CX, CY = 960.0, 540.0
G_CX, G_CY = CX, CY


def W(x, y, z):
    """A world point (metres) in the flight scene's space (pixels)."""
    return {"x": CX + S * x, "y": CY - S * y, "z": S * z}


def gp(x, y, z):
    """A point of the ship (metres) in the ship group's own space (pixels)."""
    return {"x": G_CX + S * x, "y": G_CY - S * y, "z": S * z}


def aim_angles(dx, dy, dz):
    """The item turn and tilt that aim a light along (dx, dy, dz), world axes (+y up).

    A light shines along its item's back normal, (0, 0, -1) turned by the item's turn and then
    its tilt, in scene axes (+y down): (-sin t, cos t sin a, -cos t cos a).
    """
    n = math.sqrt(dx * dx + dy * dy + dz * dz)
    x, y, z = dx / n, -dy / n, dz / n
    t = math.asin(max(-1.0, min(1.0, -x)))
    a = math.atan2(y, -z)
    return {"turn_deg": math.degrees(t), "tilt_deg": math.degrees(a)}
