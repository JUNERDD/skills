#!/usr/bin/env python3
"""Look for export shifts relative to the final source mix near named picture events."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess as sp
import sys

import numpy as np

RATE = 48000


def decode(path, offset, duration):
    command = ["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-protocol_whitelist", "file,pipe",
               "-i", str(path.resolve()), "-ss", str(offset), "-t", str(duration), "-map", "0:a:0",
               "-vn", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "pipe:1"]
    return np.frombuffer(sp.check_output(command), dtype="<f4")


def match(source, final, center, radius):
    half = round(RATE * .14)
    a = max(0, center-half)
    b = min(len(source), center+half)
    lo, hi = max(-a, -radius), min(radius, len(final)-b)
    if b-a < 100 or hi <= lo:
        return {"review": "Insufficient overlap"}
    x, y = source[a:b].astype(float), final[a+lo:b+hi].astype(float)
    x -= x.mean()
    energy = np.sum(x*x)
    if energy / len(x) < 1e-9:
        return {"review": "Source window is nearly silent"}
    n = 1 << (len(x)+len(y)-2).bit_length()
    corr = np.fft.irfft(np.fft.rfft(x[::-1], n)*np.fft.rfft(y, n), n)[len(x)-1:len(y)]
    def sliding(v):
        partial = np.cumsum(np.r_[0., v])
        return partial[len(x):]-partial[:-len(x)]
    norm = np.maximum(0., sliding(y*y)-sliding(y)**2/len(x))
    similarity = corr / np.sqrt(np.maximum(energy*norm, 1e-16))
    best = int(np.argmax(similarity))
    lag = best + lo
    score = float(similarity[best])
    result = {"lag_samples": lag, "lag_ms": round(lag*1000/RATE, 3), "correlation": round(score, 5)}
    outside = np.abs(np.arange(len(similarity))-best) > .002*RATE
    if score < .75:
        result["review"] = "Low similarity. Verify the mix, rendering and edit"
    elif np.any(outside) and similarity[outside].max() >= score-.018:
        result["review"] = "Ambiguous match. Choose a more distinctive transient"
    elif abs(lag) == radius:
        result["review"] = "At search boundary. Extend the search"
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("film", type=Path)
    p.add_argument("plan", type=Path, help="film.json with fps, frames, mix and named event frames")
    p.add_argument("--mix", type=Path, help="Override the file named in film.json")
    p.add_argument("--first", type=int, default=0, help="First source frame when reviewing an excerpt")
    p.add_argument("--search-ms", type=float, default=100)
    p.add_argument("--out", type=Path, required=True, help="A new JSON file")
    opt = p.parse_args()
    if opt.out.exists() or not (1 <= opt.search_ms <= 2000) or opt.first < 0:
        p.error("Use a fresh output, nonnegative first frame and search distance of 1 to 2000 ms")
    plan = json.loads(opt.plan.read_text(encoding="utf-8"))
    path = opt.mix or opt.plan.parent / plan["mix"]
    if path.resolve() == opt.film.resolve():
        p.error("Supply the original, separate mix for this edit")
    fps = plan["fps"]
    probe = ["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe", "-select_streams", "v:0",
             "-show_entries", "stream=avg_frame_rate,nb_frames", "-of", "json", str(opt.film.resolve())]
    video = json.loads(sp.check_output(probe))["streams"][0]
    frames = int(video["nb_frames"])
    if Fraction(video["avg_frame_rate"]) != fps or not (0 < frames <= plan["frames"]-opt.first):
        p.error("The frame rate or length does not match the plan")
    duration = frames / fps
    source = decode(path, opt.first/fps, duration)
    final = decode(opt.film, 0, duration)
    if any(abs(len(v)-duration*RATE) > RATE/fps+1 or not np.isfinite(v).all() for v in (source, final)):
        p.error("Check stream lengths and sample values before matching")
    findings = []
    for name, frame in plan["events"].items():
        if type(frame) is not int or not 0 <= frame < plan["frames"]:
            p.error(f"Invalid event frame for {name}")
        if not opt.first <= frame < opt.first+frames:
            continue
        position = (frame-opt.first)/fps
        item = match(source, final, round(position*RATE), round(opt.search_ms*RATE/1000))
        if "review" not in item and abs(item["lag_samples"]) > RATE/fps:
            item["review"] = "Shift exceeds one frame"
        findings.append({"event": name, "source_frame": frame, "local_s": round(position, 5), **item})
    if not findings:
        p.error("No event in this range. Add named picture events to the plan")
    data = {"film": opt.film.name, "mix": path.name, "fps": fps, "sample_rate": RATE,
            "search_ms": opt.search_ms, "events": findings,
            "method": "Local normalized correlation of decoded mono audio against the source mix. "
                      "Positive lag means the decoded sound is later. Check PTS separately. "
                      "This cannot verify creative timing, effect placement or audibility."}
    opt.out.parent.mkdir(exist_ok=True, parents=True)
    with opt.out.open("x", encoding="utf-8") as report:
        json.dump(data, report, indent=2, allow_nan=False)
        report.write("\n")
    flags = [v for v in findings if "review" in v]
    print(f"{len(findings)} event windows, {len(flags)} for review.")
    for item in flags:
        print(item["event"], item["review"])


if __name__ == "__main__":
    try:
        main()
    except (OSError, sp.CalledProcessError, TypeError, IndexError, ValueError, KeyError, ArithmeticError) as exc:
        sys.exit(f"Audio comparison failed. {exc}")
