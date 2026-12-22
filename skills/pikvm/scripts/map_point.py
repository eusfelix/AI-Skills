"""Offline geometry only. Map a known native-frame rectangle to a viewport point."""

import argparse
import json
import sys


class GeometryError(ValueError):
    pass


def rectangle(box, bounds, label):
    x, y, width, height = box
    if (x < 0 or y < 0 or width <= 0 or height <= 0
            or x + width > bounds[0] or y + height > bounds[1]):
        raise GeometryError(f"{label}-outside-bounds")


def map_point(frame, viewport, video, target):
    """Use half-open rectangles and exact integer math. No screenshots or I/O."""
    if any(n <= 0 or n > 65536 for n in (*frame, *viewport)):
        raise GeometryError("invalid-dimensions")
    rectangle(video, viewport, "video")
    rectangle(target, frame, "target")
    # Refuse cropped/stretched content. Permit a single viewport unit of rounding.
    if abs(video[2] * frame[1] - video[3] * frame[0]) > max(frame):
        raise GeometryError("aspect-mismatch")
    point = []
    margins = []
    for axis, native in enumerate(frame):
        scale = video[axis + 2]
        low = target[axis] * scale
        high = low + target[axis + 2] * scale
        midpoint = (low + high) // (2 * native)
        margin = min(midpoint * native - low, high - midpoint * native) // native
        if margin < 3:
            raise GeometryError("target-too-small")
        point.append(video[axis] + midpoint)
        margins.append(margin)
    return {"candidate": point, "edge_margin": min(margins), "units": "viewport",
            "requires_visual_check": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--mode", required=True, choices=["absolute"])
    for name in ("frame", "viewport"):
        parser.add_argument("--" + name, required=True, nargs=2, type=int, metavar=("WIDTH", "HEIGHT"))
    for name in ("video", "target"):
        parser.add_argument("--" + name, required=True, nargs=4, type=int,
                            metavar=("X", "Y", "WIDTH", "HEIGHT"))
    args = parser.parse_args()
    try:
        result = map_point(args.frame, args.viewport, args.video, args.target)
    except GeometryError as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
