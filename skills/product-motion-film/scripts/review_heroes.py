#!/usr/bin/env python3
"""Build a local 1x screening page for selected passages and their handoffs."""
import argparse
import json
import math
import os
import subprocess as sp
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote

sys.dont_write_bytecode = True
from audit import ffmpeg, probe  # Reuse the same decoded presentation clock.


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_plan(plan, count):
    shots = plan.get("shots") if isinstance(plan, dict) else None
    require(isinstance(shots, list) and shots, "Supply a nonempty shots array")
    frames = set()
    for i, shot in enumerate(shots, 1):
        label = f"Passage {i}"
        require(isinstance(shot, dict), f"{label} must be an object")
        for key in ("name", "carry", "sound"):
            require(isinstance(shot.get(key), str) and shot[key].strip(), f"{label} needs {key}")
        span = shot.get("range")
        require(isinstance(span, list) and len(span) == 2 and all(type(f) is int for f in span)
                and 0 <= span[0] < span[1] <= count, f"{label} needs a valid [start, end) range")
        start, end = span
        beats = shot.get("beats")
        require(isinstance(beats, list) and len(beats) >= 3,
                f"{label} needs at least three beats covering the cause, discovery and result")
        prev = start - 1
        for pair in beats:
            require(isinstance(pair, list) and len(pair) == 2 and type(pair[0]) is int
                    and prev < pair[0] < end and isinstance(pair[1], str) and pair[1].strip(),
                    f"{label} needs increasing [frame, observation] pairs inside its range")
            prev = pair[0]
            frames.add(prev)
        joins = shot.get("joins", [])
        require(isinstance(joins, list) and all(type(f) is int and start < f < end for f in joins)
                and joins == sorted(set(joins)), f"{label} needs ordered, distinct interior joins")
        for f in joins:
            frames.update(range(max(0, f-2), min(count, f+3)))
    return shots, sorted(frames)


def build(movie, plan, out):
    require(movie.is_file(), "Choose a local movie")
    require(not out.exists(), "Choose a new output directory")
    _, pts, stop = probe(movie, "V:0")
    clock = [float(sec) for sec in pts] + [float(stop)]
    require(len(clock) > 1 and all(math.isfinite(t) for t in clock)
            and all(b > a for a, b in zip(clock, clock[1:])), "Check video presentation timestamps")
    require(abs(clock[0]) < .001, "Use a review export with the first picture at time zero")
    shots, frames = check_plan(plan, len(pts))
    page = (Path(__file__).resolve().parents[1] / "assets/hero-review.html").read_text(encoding="utf-8")
    media = quote(Path(os.path.relpath(movie, out)).as_posix(), safe="/")
    data = dict(title=movie.stem, media=media, shots=shots,
                clock=[round(t, 9) for t in clock], frames=frames)
    encoded = json.dumps(data, ensure_ascii=True, allow_nan=False).replace("<", "\\u003c")
    require(page.count("/*REVIEW*/null") == 1, "Check the screening page template")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        root = Path(tmp)
        for offset in range(0, len(frames), 256):
            batch = frames[offset:offset+256]
            select = "+".join(f"eq(n,{n})" for n in batch)
            filters = (f"select='{select}',scale=800:800:force_original_aspect_ratio=decrease:"
                       "force_divisible_by=2:flags=lanczos,setsar=1")
            sp.run(ffmpeg(movie) + ["-v", "error", "-map", "0:V:0", "-an", "-vf", filters,
                   "-fps_mode", "passthrough", "-frames:v", str(len(batch)), "-q:v", "2",
                   "-start_number", str(offset), "frame-%05d.jpg"], check=True, cwd=root)
        require(len(list(root.glob("frame-*.jpg"))) == len(frames), "Check extracted frame count")
        (root / "index.html").write_text(page.replace("/*REVIEW*/null", encoded), encoding="utf-8")
        out.mkdir()
        for file in root.iterdir():
            file.replace(out / file.name)
    unit = "passage" if len(shots) == 1 else "passages"
    print(f"{len(shots)} {unit}, {len(frames)} reference images. Open {out / 'index.html'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("movie", type=Path)
    ap.add_argument("plan", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    try:
        build(args.movie.resolve(), json.loads(args.plan.read_text(encoding="utf-8")), args.out.resolve())
    except sp.CalledProcessError as error:
        ap.error(error.stderr.decode(errors="replace") if error.stderr else str(error))
    except (OSError, ValueError, KeyError) as error:
        ap.error(str(error))


if __name__ == "__main__":
    main()
