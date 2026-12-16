#!/usr/bin/env python3
"""Check encoded glyph contrast and nearby picture detail on settled caption frames."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess as sp
import sys

import numpy as np


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def stream(path, spec):
    args = ["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe", "-select_streams", "v:0",
            "-show_entries", "stream=width,height,nb_frames,avg_frame_rate,color_space", "-of", "json", str(path)]
    data = json.loads(sp.check_output(args))["streams"][0]
    for src, key in (("nb_frames", "frames"), ("width", "width"), ("height", "height")):
        check(int(data[src]) == spec[key], f"{path.name} disagrees with the map on {key}")
    check(Fraction(data["avg_frame_rate"]) == spec["fps"], "Mismatched fps")
    check(data.get("color_space") == "bt709", "Use the toolkit's BT.709 SDR exports")


def neighbors(idx, width, strip):
    # Sample one small neighborhood per stroke point. Scale with rendered type.
    y, x = divmod(idx.astype(np.int64), width)
    radius = max(1, round(.22 * (int(np.ptp(y)) + 1)))
    steps = (-radius, 0, radius)
    grid = np.array([np.clip(y + dy, 0, strip - 1) * width + np.clip(x + dx, 0, width - 1)
                     for dy in steps for dx in steps])
    return grid, radius


def spans(mask, start):
    changes = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    return [[int(a + start), int(b + start)] for a, b in changes.reshape(-1, 2)]


def inspect(clean, film, spec, target, detail_limit=26):
    for key in ("width", "height", "strip", "fps", "frames"):
        check(type(spec[key]) is int and spec[key] > 0, f"Invalid {key}")
    check(spec["version"] == 1 and spec["strip"] <= spec["height"], "Unsupported caption map")
    check(film != clean, "Provide two different files, clean first")
    for video in (clean, film):
        stream(video, spec)
    size = spec["strip"] * spec["width"]
    active = []
    skipped = []
    for row in spec["lines"]:
        tag = {k: row[k] for k in ("cue", "lang", "from", "until", "base", "accent")}
        if "reason" in row:
            skipped.append({**tag, "reason": row["reason"]})
            continue
        idx = np.array(row["offsets"])
        check(idx.ndim == 1 and idx.dtype.kind in "iu" and idx.size >= 12
              and idx.min() >= 0 and idx.max() < size, "Invalid stencil")
        check(type(row["from"]) is int and type(row["until"]) is int and
              0 <= row["from"] < row["until"] <= spec["frames"], "Invalid read window")
        grid, radius = neighbors(idx, spec["width"], spec["strip"])
        active.append((tag, idx, grid, radius, [], []))

    # Compare the actual relative luminance at the same pixel with and without ink.
    # Use an sRGB display approximation for SDR. Edge antialiasing is excluded.
    x = np.arange(256) / 255.
    lut = np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
    weights = np.array([.2126, .7152, .0722])
    crop = f"crop=iw:{spec['strip']}:0:ih-{spec['strip']},scale=in_color_matrix=bt709:in_range=tv,format=rgb24"
    graph = f"[0:v:0]{crop}[a];[1:v:0]{crop}[b];[a][b]vstack=shortest=1[out]"
    args = ["ffmpeg", "-nostdin", "-v", "error"]
    for movie in (clean, film):
        args += ["-protocol_whitelist", "file,pipe", "-threads", "3", "-i", str(movie)]
    args += ["-filter_complex_threads", "2", "-filter_complex", graph, "-map", "[out]",
             "-fps_mode", "passthrough", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    if active:
        with sp.Popen(args, stdout=sp.PIPE) as proc:
            try:
                for frame in range(spec["frames"]):
                    block = proc.stdout.read(size * 6)
                    check(len(block) == size * 6, f"Short decode at frame {frame}")
                    rgb = np.frombuffer(block, dtype=np.uint8).reshape(2, size, 3)
                    for tag, idx, grid, _, values, detail in active:
                        if not tag["from"] <= frame < tag["until"]:
                            continue
                        a, b = (lut[rgb[:, idx, :]] * weights).sum(axis=2) + .05
                        ratio = np.maximum(a, b) / np.minimum(a, b)
                        values.append(float(np.partition(ratio, len(ratio)//20)[len(ratio)//20]))
                        # The clean image may carry UI labels across the baseline
                        # even when the text itself has excellent contrast.
                        luma = (rgb[0, grid] * weights).sum(axis=2)
                        ranges = np.ptp(luma, axis=0)
                        rank = len(ranges) * 95 // 100
                        detail.append(float(np.partition(ranges, rank)[rank]))
                check(not proc.stdout.read(1), "Unexpected extra decoded frames")
                check(proc.wait() == 0, "FFmpeg failed")
            finally:
                if proc.poll() is None:
                    proc.kill()
    lines = []
    for tag, idx, _, radius, values, detail in active:
        start = tag["from"]
        low = np.array(values) < target
        worst = int(np.argmin(values)) + start
        busy = np.array(detail) > detail_limit
        peak = int(np.argmax(detail)) + start
        lines.append({**tag, "samples_per_frame": len(idx), "min_p05": round(min(values), 2),
                      "worst_frame": worst, "worst_s": round(worst / spec["fps"], 4),
                      "below_target_frames": int(low.sum()), "review_ranges": spans(low, start),
                      "background": {"radius_px": radius, "max_p95_range": round(max(detail), 2),
                                     "peak_frame": peak, "peak_s": round(peak / spec["fps"], 4),
                                     "review_ranges": spans(busy, start)}})
    return {"clean": clean.name, "film": film.name, "target": target, "fps": spec["fps"],
            "detail_limit": detail_limit,
            "first_source_frame": spec["first"], "lines": lines, "skipped": skipped,
            "method": "Fifth percentile contrast at sampled opaque glyph pixels on each settled frame. "
                      "Background detail is the 95th percentile of local luma ranges on a sparse "
                      "three-by-three grid around each point in the clean image (0 to 255). "
                      "Inspect high-detail passages for collisions with other text or edges. "
                      "Times and half-open ranges are local to the export. Cue numbers are source frames. "
                      "Check fades, motion, fine strokes, visual masking and legibility by eye."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("clean", type=Path)
    p.add_argument("film", type=Path)
    p.add_argument("map", type=Path)
    p.add_argument("--target", type=float, default=4.5)
    p.add_argument("--detail-limit", type=float, default=26,
                   help="Flag nearby background luma ranges above this value (0 to 255)")
    p.add_argument("--out", type=Path, required=True, help="A new JSON file")
    opt = p.parse_args()
    check(1 <= opt.target <= 21, "Use a contrast target from 1 to 21")
    check(0 <= opt.detail_limit <= 255, "Use a background detail limit from 0 to 255")
    check(not opt.out.exists(), "Use a new output path")
    data = inspect(opt.clean.resolve(), opt.film.resolve(), json.loads(opt.map.read_text()),
                   opt.target, opt.detail_limit)
    opt.out.parent.mkdir(exist_ok=True, parents=True)
    with opt.out.open("x", encoding="utf-8") as report:
        json.dump(data, report, indent=2)
        report.write("\n")
    flagged = [r for r in data["lines"] if r["review_ranges"]]
    busy = [r for r in data["lines"] if r["background"]["review_ranges"]]
    print(f"{len(data['lines'])} lines measured, {len(data['skipped'])} skipped, "
          f"{len(flagged)} for contrast review, {len(busy)} for background review.")
    for row in flagged:
        print(row["lang"], row["cue"], "minimum p05", row["min_p05"], "at", row["worst_s"],
              "s, frames to inspect", row["below_target_frames"])
    for row in busy:
        layer = row["background"]
        print(row["lang"], row["cue"], "background p95", layer["max_p95_range"],
              "at", layer["peak_s"], "s")
    if not data["lines"]:
        print("No settled text measured. Inspect manually.", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except (OSError, sp.CalledProcessError, KeyError, IndexError, TypeError, ValueError, ZeroDivisionError) as exc:
        sys.exit(f"Caption check failed. {exc}")
