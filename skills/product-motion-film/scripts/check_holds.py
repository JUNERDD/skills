#!/usr/bin/env python3
"""Check rigid holds in a decoded film. Each sample is relative to the first frame."""
import argparse
import json
import math
import subprocess as sp
import sys
from fractions import Fraction
from itertools import combinations
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError:
    sys.exit("Install numpy and opencv-python-headless for hold analysis.")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(plan, movie):
    probe = json.loads(sp.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams",
        "-of", "json", str(movie)]))["streams"][0]
    w, h = probe["width"], probe["height"]
    if any(round(info.get("rotation", 0)) % 180 == 90 for info in probe.get("side_data_list", [])):
        w, h = h, w
    require(plan["size"] == [w, h], f"Expected displayed size {[w, h]}")
    fps = Fraction(str(plan["fps"]))
    require(fps > 0 and abs(float(Fraction(probe["avg_frame_rate"]) - fps)) < .001,
            "Check the frame rate against the delivery file")
    names = set()
    require(plan["holds"], "Define at least one hold")
    for hold in plan["holds"]:
        name = hold["name"]
        require(isinstance(name, str) and name.strip() and name not in names, "Use distinct hold names")
        names.add(name)
        a, b = hold["frames"]
        require(type(a) is int and type(b) is int and 0 <= a < b-1,
                f"{name} needs at least two frames in [start, end)")
        anchors = hold["anchors"]
        require(isinstance(anchors, dict) and len(anchors) >= 2, f"{name} needs two or more anchors")
        boxes = []
        for tag, rect in anchors.items():
            x, y, u, v = rect
            require(tag and all(type(n) is int for n in rect) and min(u, v) >= 12 and
                    x >= 0 and y >= 0 and x+u <= w and y+v <= h,
                    f"{name}/{tag} needs a visible [x,y,width,height] of at least 12x12")
            for i, j, p, q in boxes:
                require(x >= i+p or i >= x+u or y >= j+q or j >= y+v, f"{name} has overlapping anchors")
            boxes.append(rect)
    return w, h


def gradients(patch):
    # Remove exposure differences. The two eigenvalues test for a corner
    # or texture that constrains motion in both directions.
    g = cv2.GaussianBlur(patch.astype(np.float32), (5, 5), .85)
    gy, gx = np.gradient(g)
    return g[2:-2, 2:-2].ravel(), np.column_stack([a[2:-2, 2:-2].ravel() for a in (gx, gy)])


class Anchor:
    def __init__(self, frame, rect):
        self.x, self.y, self.w, self.h = rect
        self.patch = frame[self.y:self.y+self.h, self.x:self.x+self.w].copy()
        self.ref, self.grad = gradients(self.patch)
        self.reliable = (self.ref.std() >= 3 and
                         np.linalg.eigvalsh(self.grad.T @ self.grad / len(self.ref))[0] >= .25)

    def measure(self, frame, radius, threshold):
        if not self.reliable:
            return "insufficient two-axis detail"
        x, y, w, h = self.x, self.y, self.w, self.h
        left, top = max(0, x-radius), max(0, y-radius)
        area = frame[top:y+h+radius, left:x+w+radius]
        score = cv2.matchTemplate(area, self.patch, cv2.TM_CCOEFF_NORMED)
        _, peak, _, (i, j) = cv2.minMaxLoc(score)
        if peak < threshold:
            return "weak match or occlusion"
        dx, dy = i+left-x, j+top-y
        if max(abs(dx), abs(dy)) >= radius:
            return "reached search boundary"
        score[max(0, j-2):j+3, max(0, i-2):i+3] = -1
        if score.max() > peak - .003:
            return "ambiguous repeated pattern"
        # Subpixel refinement by a symmetric first-order fit. Re-anchor every
        # frame. Integrating adjacent flow can hide drift or manufacture it.
        value, grad = gradients(area[j:j+h, i:i+w])
        gain = self.ref.std() / max(value.std(), .001)
        delta = self.ref - value*gain
        design = .5*(self.grad + grad*gain)
        step = np.linalg.lstsq(design, delta-delta.mean(), rcond=None)[0]
        if not np.isfinite(step).all() or abs(step).max() > 1.1:
            return "unstable local fit"
        return (dx+float(step[0]), dy+float(step[1]), peak)


def summarize(track, start, tolerance):
    bad = [(start+i, row) for i, row in enumerate(track) if isinstance(row, str)]
    good = [(start+i, row) for i, row in enumerate(track) if not isinstance(row, str)]
    info = {"matched": len(good), "lost": len(bad), "passed": False}
    if bad:
        info.update(first_lost=bad[0][0], reasons=sorted({reason for _, reason in bad}))
    if len(good) < 2:
        return info
    frames, rows = zip(*good)
    pts = np.asarray(rows)[:, :2]
    # The diameter of the trajectory catches out-and-back motion even
    # when the first and last samples are identical.
    hull = cv2.convexHull(pts.astype(np.float32), returnPoints=False).ravel()
    best, pair = 0., [frames[0], frames[0]]
    for i in hull:
        d = np.linalg.norm(pts[hull] - pts[i], axis=1)
        j = int(d.argmax())
        if d[j] > best:
            best = float(d[j])
            pair = sorted([frames[i], frames[hull[j]]])
    info.update(span_px=round(best, 4), worst_pair=pair,
                min_match=round(min(r[2] for r in rows), 5), passed=not bad and best <= tolerance)
    if not bad:
        info.update(end_offset_px=round(float(np.linalg.norm(pts[-1])), 4),
                    max_step_px=round(float(np.linalg.norm(np.diff(pts, axis=0), axis=1).max()), 4))
    return info


def spacing(anchors, tracks):
    """Find changing size even when the center stays fixed."""
    positions = {}
    for key, rows in tracks.items():
        x, y, w, h = anchors[key]
        positions[key] = np.asarray(rows)[:, :2] + (x+w/2, y+h/2)
    pairs = {}
    for a, b in combinations(positions, 2):
        distances = np.linalg.norm(positions[a] - positions[b], axis=1)
        pairs[a, b] = float(np.ptp(distances))
    pair = max(pairs, key=pairs.get)
    return pairs[pair], list(pair)


def check(movie, plan, tolerance, radius, threshold):
    w, h = validate(plan, movie)
    cv2.setNumThreads(1)
    tasks = [(hold, {}, {key: [] for key in hold["anchors"]}) for hold in plan["holds"]]
    stop = max(h["frames"][1] for h in plan["holds"])
    args = ["ffmpeg", "-v", "error", "-nostdin", "-threads", "3", "-i", str(movie),
            "-map", "0:v:0", "-frames:v", str(stop), "-vf", "format=gray",
            "-fps_mode", "passthrough", "-f", "rawvideo", "-"]
    with sp.Popen(args, stdout=sp.PIPE) as process:
        try:
            for i in range(stop):
                raw = process.stdout.read(w*h)
                require(len(raw) == w*h, f"Missing or partial frame {i}")
                frame = np.frombuffer(raw, np.uint8).reshape(h, w)
                for hold, anchors, tracks in tasks:
                    a, b = hold["frames"]
                    if a <= i < b:
                        if i == a:
                            anchors.update({k: Anchor(frame, v) for k, v in hold["anchors"].items()})
                        for key, obj in anchors.items():
                            tracks[key].append(obj.measure(frame, radius, threshold))
            require(process.wait() == 0, "Video decode failed")
        finally:
            if process.poll() is None:
                process.kill()
    results = []
    for hold, _, tracks in tasks:
        a, b = hold["frames"]
        metrics = {key: summarize(track, a, tolerance) for key, track in tracks.items()}
        measured = all(not v["lost"] for v in metrics.values())
        span, pair = spacing(hold["anchors"], tracks) if measured else (None, None)
        results.append({**hold, "samples": b-a, "metrics": metrics,
                        "max_spacing_change_px": round(span, 4) if measured else None,
                        "spacing_pair": pair,
                        "passed": measured and span <= tolerance and all(v["passed"] for v in metrics.values())})
    return {"movie": movie.name, "size": plan["size"], "fps": plan["fps"],
            "tolerance_px": tolerance, "radius_px": radius, "min_match": threshold,
            "passed": all(x["passed"] for x in results), "holds": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie", type=Path)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--tolerance", type=float, default=.25, help="Maximum peak-to-peak span in output pixels")
    parser.add_argument("--radius", type=int, default=12, help="Template search radius in output pixels")
    parser.add_argument("--min-match", type=float, default=.85)
    args = parser.parse_args()
    try:
        require(not args.out.exists(), "Choose a new report path")
        require(0 < args.tolerance < args.radius-1 and 0 < args.min_match <= 1,
                "Use a positive tolerance, a larger search radius and a match threshold in (0,1]")
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        result = check(args.movie, plan, args.tolerance, args.radius, args.min_match)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8") as out:
            json.dump(result, out, indent=2, allow_nan=False)
            out.write("\n")
    except (OSError, ValueError, TypeError, KeyError, IndexError, ZeroDivisionError, sp.SubprocessError, cv2.error) as exc:
        parser.error(str(exc))
    for hold in result["holds"]:
        peak = max((row.get("span_px", 0.) for row in hold["metrics"].values()), default=0.)
        lost = sum(row["lost"] for row in hold["metrics"].values())
        gap = hold["max_spacing_change_px"]
        detail = f"{lost} untracked samples" if lost else f"{peak:.4f}px motion, {gap:.4f}px spacing change"
        print("PASS" if hold["passed"] else "REVIEW", hold["name"], detail)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
