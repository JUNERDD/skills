#!/usr/bin/env python3
"""Offline edit checks. Uses display PTS, decodes every frame, never alters input."""
import argparse
import json
import math
import re
import shutil
import subprocess as sp
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np


def probe(movie, selector):
    fields = ("stream=index,codec_name,width,height,pix_fmt,color_space,avg_frame_rate,"
              "sample_rate,channels,time_base,duration,nb_frames:stream_side_data=rotation:"
              "frame=pts,duration,nb_samples")
    raw = sp.check_output(["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
                           "-select_streams", selector,
                           "-show_streams", "-show_frames", "-show_entries", fields,
                           "-of", "json", str(movie)], stderr=sp.PIPE)
    data = json.loads(raw)
    if not data["streams"]:
        return None, np.array([]), 0
    stream = data["streams"][0]
    frames = data["frames"]
    if not frames or any("pts" not in f for f in frames):
        raise ValueError(f"{selector} has no decodable frames or lacks presentation timestamps")
    tick = float(Fraction(stream["time_base"]))
    pts = np.array([f["pts"] for f in frames], dtype=float) * tick
    if "sample_rate" in stream:
        sections = np.array([f["nb_samples"] for f in frames[:-1]]) / int(stream["sample_rate"])
        errors = np.abs(np.diff(pts) - sections)
        stream["max_audio_gap"] = float(errors.max(initial=0))
    last = frames[-1]
    if last.get("duration", 0) > 0:
        end = pts[-1] + last["duration"] * tick
    elif stream.get("duration"):
        end = pts[0] + float(stream["duration"])
    elif "nb_samples" in last:
        end = pts[-1] + last["nb_samples"] / int(stream["sample_rate"])
    elif len(pts) > 1:
        end = pts[-1] + np.median(np.diff(pts))
    else:
        raise ValueError(f"Cannot determine the end time of {selector}")
    return stream, pts, end


def ffmpeg(movie):
    return ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror",
            "-protocol_whitelist", "file,pipe", "-i", str(movie)]


def analyze_audio(args, start, end, report):
    stream, pts, stop = probe(args.movie, "a:0")
    if not stream:
        report["audio"] = None
        if not (args.silent or args.reference):
            report["errors"].append("Missing audio stream")
        return
    # Read only the input measurements. The filtered output goes to the null muxer.
    cmd = ffmpeg(args.movie) + ["-map", "0:a:0", "-af", "loudnorm=print_format=json",
                                "-f", "null", "-"]
    log = sp.run(cmd, check=True, stderr=sp.PIPE).stderr.decode(errors="replace")
    summary = re.search(r'\{\s*"input_i"[^}]+\}', log)
    if not summary:
        raise ValueError("Cannot read loudnorm measurements")
    values = json.loads(summary[0])
    info = report["audio"] = {
        "codec": stream["codec_name"], "hz": int(stream["sample_rate"]),
        "channels": stream["channels"], "duration_s": round(stop-pts[0], 6),
        "start_offset_s": round(pts[0]-start, 6), "end_offset_s": round(stop-end, 6),
        "max_gap_or_overlap_ms": round(stream["max_audio_gap"]*1000, 3)
    }
    for key, dest in [("input_i", "LUFS_I"), ("input_tp", "dBTP"), ("input_lra", "LRA")]:
        n = float(values[key])
        info[dest] = n if math.isfinite(n) else None
    if np.any(np.diff(pts) <= 0):
        report["errors"].append("Audio presentation timestamps repeat or run backward")
    issues = report["warnings" if args.reference else "errors"]
    if stream["max_audio_gap"] > max(.001, float(Fraction(stream["time_base"]))*1.01):
        issues.append("Audio timestamps contain a gap or overlap")
    if max(abs(pts[0]-start), abs(stop-end)) > 1/float(args.fps) + .001:
        issues.append("Audio and video start or end times differ by more than one frame plus 1 ms. Check encoder padding and edit points.")
    if info["dBTP"] is None:
        if not args.silent:
            issues.append("No measurable signal in the audio stream")
    elif info["dBTP"] > -1:
        report["warnings"].append("True peak exceeds -1 dBTP. Listen to the encoded output and check headroom.")
    if info["LUFS_I"] is None and not args.silent:
        report["warnings"].append("Cannot measure integrated loudness. Check the audio level and duration.")


def scan(movie, bottom, width, height):
    # Limit memory to consecutive frames plus scalar traces.
    cmd = ffmpeg(movie) + ["-v", "error", "-map", "0:V:0",
                            "-vf", f"scale={width}:{height}:flags=area,format=gray",
                            "-fps_mode", "passthrough", "-f", "rawvideo", "-"]
    delta, contrast = [], []
    prev = None
    rows = max(1, round(height * (1-bottom)))
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        while True:
            raw = proc.stdout.read(width*height)
            if not raw:
                break
            body = np.frombuffer(raw, np.uint8).reshape(height, width)[:rows].astype(np.float32)
            contrast.append(body.std())
            delta.append(0.0 if prev is None else np.abs(body-prev).mean())
            prev = body
        if proc.wait():
            raise ValueError("Full video decode failed")
    return np.array(delta), np.array(contrast)


def rhythm(t, change, a, b):
    # Differences are integrated in wall-clock bins rather than counted as cuts.
    use = (t >= a) & (t < b)
    bins = np.floor((t[use]-a)*10 + 1e-8).astype(int)
    block = np.bincount(bins, weights=change[use], minlength=math.ceil((b-a)*10-1e-8))
    smoothed = np.convolve(np.pad(block, 1, mode="edge"), [.18, .64, .18], mode="valid")
    peaks = [i for i, v in enumerate(smoothed)
             if v > 8 and v > max(smoothed[max(0, i-2):i], default=-1)
             and v >= max(smoothed[i+1:i+3], default=-1)]
    return {"window_s": [a, round(b, 6)], "low_percent": round(100*np.mean(smoothed < 2), 2),
            "peak_count": len(peaks),
            "peak_spacing_median_s": round(float(np.median(np.diff(peaks)))*.1, 3)
            if len(peaks) > 1 else None,
            "peak_bins_s": [round(a+i*.1, 3) for i in peaks],
            "activity_per_100ms": [round(x, 3) for x in smoothed]}


def candidates(t, length, change, contrast):
    # A target can be a valid hold, planned impact or deliberate cut.
    result = []
    edges = np.append(t, length)

    def add(kind, first, last):
        result.append({"type": kind, "frame": int(first), "last": int(last),
                       "at_s": round(t[first], 5), "end_s": round(edges[last+1], 5)})

    def runs(mask):
        return np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)

    for i, j in runs(contrast < 3):
        add("flat", i, j-1)
    for i, j in runs(change < .04):
        if edges[j] - t[i] >= .35:
            add("quiet", i, j-1)
    neighbors = np.convolve(np.pad(change, 4, mode="edge"),
                            np.array([1, 1, 1, 1, 0, 1, 1, 1, 1])/8, mode="valid")
    for i in np.flatnonzero((change > .60) & (change > 2.1*neighbors + .36)):
        add("spike", i, i)
    for i in np.flatnonzero((change[1:-1] < .01) & (change[:-2] > .35) & (change[2:] > .35)):
        add("stall", i+1, i+1)
    return result


def sheets(args, pts, marks, width, height):
    count = len(pts)
    overview = sorted({0, int(np.argmin(np.abs(pts - pts[-1]/2))), count-1})
    # Show a few non-overlapping triples. Include at least one of each detected kind.
    chosen = []
    by_kind = [[m["frame"] for m in marks if m["type"] == kind]
               for kind in ("flat", "stall", "spike", "quiet")]
    for k in range(max(map(len, by_kind))):
        for group in by_kind:
            if k < len(group) and len(chosen) < 8 and count >= 3:
                center = max(1, min(count-2, group[k]))
                if all(abs(center-c) >= 3 for c in chosen):
                    chosen.append(center)
    sheet = {"overview.jpg": overview}
    if chosen:
        sheet["seams.jpg"] = [i+d for i in sorted(chosen) for d in (-1, 0, 1)]
    graph = ["[0:V:0]split=" + str(len(sheet)) + "".join(f"[v{k}]" for k in range(len(sheet)))]
    outputs = []
    for k, (name, frames) in enumerate(sheet.items()):
        sel = "+".join(f"eq(n,{i})" for i in frames)
        graph.append(f"[v{k}]select='{sel}',scale={width}:{height},setsar=1,"
                     f"tile=3x{math.ceil(len(frames)/3)}:padding=2:color=gray[s{k}]")
        outputs += ["-map", f"[s{k}]", "-frames:v", "1", "-q:v", "2", str(args.out/name)]
    sp.run(ffmpeg(args.movie) + ["-v", "error", "-filter_complex", ";".join(graph)] + outputs,
           stderr=sp.PIPE, check=True)
    if not all((args.out/name).is_file() for name in sheet):
        raise ValueError("Could not export frame sheets")
    return sheet


def analyze(args, report):
    stream, pts, stop = probe(args.movie, "V:0")
    if not stream:
        raise ValueError("Missing video stream")
    start = pts[0]
    t = pts-start
    duration = stop-start
    width, height = stream["width"], stream["height"]
    if any(side.get("rotation", 0) % 180 == 90 for side in stream.get("side_data_list", [])):
        width, height = height, width
    size = f"{width}x{height}"
    scale = 480/max(width, height)
    w, h = max(2, round(width*scale/2)*2), max(2, round(height*scale/2)*2)
    errors = report["errors"]
    info = report["video"] = {"codec": stream["codec_name"], "size": size,
                              "pixel_format": stream.get("pix_fmt"), "color_space": stream.get("color_space"),
                              "frames": len(t), "avg_fps": stream["avg_frame_rate"],
                              "start_s": round(start, 6), "duration_s": round(duration, 6)}
    if args.size and size != args.size:
        errors.append(f"Expected size {args.size}, got {size}")
    if args.frames and len(t) != args.frames:
        errors.append(f"Expected {args.frames} frames, decoded {len(t)}")
    if stream.get("nb_frames") and int(stream["nb_frames"]) != len(t):
        errors.append("Container and decoded frame counts differ")
    if np.any(np.diff(pts) <= 0) or stop <= pts[-1]:
        raise ValueError("Video presentation timestamps repeat or run backward, or the last frame has an invalid duration")
    if args.fps is None:
        try:
            args.fps = Fraction(stream["avg_frame_rate"])
        except (ZeroDivisionError, ValueError, KeyError):
            args.fps = None
        if not args.fps:
            args.fps = Fraction(len(t)/duration).limit_denominator(100000)
    if not args.reference:
        info["checked_fps"] = str(args.fps)
        tick = float(Fraction(stream["time_base"]))
        drift = np.abs(np.append(t, duration) - np.arange(len(t)+1)/float(args.fps))
        info["max_pts_error_ms"] = round(float(drift.max())*1000, 4)
        bad = np.flatnonzero(drift > min(tick*1.01, .25/float(args.fps)) + 1e-8)
        if len(bad):
            errors.append(f"Frame boundary {bad[0]} is off the {args.fps} fps grid")
    analyze_audio(args, start, stop, report)
    change, contrast = scan(args.movie, args.bottom, w, h)
    if len(change) != len(pts):
        raise ValueError("The full decode and presentation timestamp counts differ")
    a, b = args.window or (0., duration)
    if not (0 <= a < b <= duration+.000001):
        raise ValueError("--window must fall within the film duration")
    report["rhythm"] = rhythm(t, change, a, b)
    report["review"] = candidates(t, duration, change, contrast)
    report["sheet_frames"] = sheets(args, t, report["review"], w, h)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("movie", type=Path)
    p.add_argument("--out", type=Path, required=True, help="New output directory. Existing paths are never overwritten.")
    p.add_argument("--fps", help="Target frame rate, e.g. 24, 60, or 30000/1001. Defaults to the source average.")
    p.add_argument("--frames", type=int, help="Expected number of video frames")
    p.add_argument("--size", help="Expected width and height, e.g. 1920x1080")
    p.add_argument("--silent", action="store_true", help="Allow a missing or silent audio stream")
    p.add_argument("--reference", action="store_true", help="Allow variable frame rate and missing audio")
    p.add_argument("--window", type=float, nargs=2, metavar=("START", "END"),
                   help="Limit rhythm statistics to this interval in seconds from the first frame")
    p.add_argument("--bottom", type=float, default=.15, help="Exclude this fraction of frame height from the bottom (default 0.15)")
    args = p.parse_args()
    if args.fps is not None:
        try:
            args.fps = Fraction(args.fps)
        except (ZeroDivisionError, ValueError):
            p.error("--fps must be a valid frame rate")
    if (args.fps is not None and args.fps <= 0) or (args.frames is not None and args.frames <= 0) or not 0 <= args.bottom < .95:
        p.error("Frame rate and frame count must be positive. The bottom fraction must be in [0, 0.95).")
    if args.size and not re.fullmatch(r"[1-9]\d*x[1-9]\d*", args.size):
        p.error("Use WIDTHxHEIGHT for --size")
    args.movie = args.movie.resolve()
    if not args.movie.is_file() or not all(shutil.which(cmd) for cmd in ("ffmpeg", "ffprobe")):
        p.error("Cannot find the input file, ffmpeg, or ffprobe")
    try:
        args.out.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        p.error(str(exc))
    report = {"source": args.movie.name, "reference": args.reference, "ignore_bottom": args.bottom,
              "errors": [], "warnings": []}
    try:
        analyze(args, report)
    except sp.CalledProcessError as exc:
        report["errors"].append(f"{exc.cmd[0]} failed\n{(exc.stderr or b'').decode(errors='replace')[-800:]}")
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        report["errors"].append(str(exc))
    report["technical_pass"] = not report["errors"]
    with (args.out/"report.json").open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False, allow_nan=False)
    print("Technical checks " + ("passed" if report["technical_pass"] else "failed"),
          f"· {len(report.get('review', []))} flagged for visual review · {args.out/'report.json'}")
    for message in report["errors"] + report["warnings"]:
        print(message, file=sys.stderr)
    return int(not report["technical_pass"])


if __name__ == "__main__":
    sys.exit(main())
