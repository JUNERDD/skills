#!/usr/bin/env python3
"""Compare two complete audit.py reports on independent clocks. Requires Python 3.9+."""
import argparse
import html
import json
import math
import os
from urllib.parse import quote
import re
from fractions import Fraction
from pathlib import Path
from statistics import median


SIDES = ("reference", "candidate")
NOTES = [
    "Times are seconds from each first frame. Ranges include the start and exclude the end. "
    "Only named passages pair actions. Ten-second rows describe each film separately.",
    "Change is the time-weighted mean of the audit's 100 ms grayscale differences. This rough proxy "
    "for visible movement also responds to cuts, lighting, text, and contrast. It cannot recover camera travel.",
    "Peaks come from the audit. The tightest group spans up to three consecutive peaks. "
    "Quiet and stall flags are visual review cues. None of these measures counts cuts or grades quality.",
    "Quiet spans count only sustained low change marked by the audit. Low-percent values in the audit also include short quiet bins.",
    "Browser counters describe playback conditions. Sparse audio samples cannot establish sync or replace listening.",
]
PROMPTS = [
    "Watch and listen to both exports at 1x, opening through final decay. Where does attention slip? "
    "Check the last partial band and whether the closing action has enough reading time.",
    "Align like actions at their triggers, keeping each film at its own speed. Follow the eye through acceleration, "
    "contact, feedback, and settling. Replay tight groups and stalls to distinguish emphasis from hesitation.",
    "Mute and inspect both sides of each transition. Does the outgoing object, gesture, or idea lead to the "
    "incoming result? Check whether a quiet span protects reading or interrupts momentum.",
    "Alternate soundtracks at normal speed. Check attacks, intentional leads, speech, and musical releases "
    "against visible events. Confirm suspect offsets using source frames and the waveform.",
]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(x, label, floor=-math.inf):
    require(type(x) in (int, float) and math.isfinite(x) and x >= floor, f"Invalid {label}")
    return x


def read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as exc:
        raise ValueError(f"{path} is not valid UTF-8 JSON. {exc}") from exc


def interval(pair, duration, label):
    require(isinstance(pair, list) and len(pair) == 2, f"{label} needs [start, end] in seconds")
    a, b = (number(x, label, 0) for x in pair)
    require(a < duration and a < b <= duration + .00001, f"{label} must increase within 0 to {duration} s")
    return [a, min(b, duration)]


def playback(path, duration, fps):
    if not path:
        return None
    data = read(path)
    keys = ("duration", "elapsed", "rate", "total", "dropped", "callbacks")
    info = {k: number(data[k], k, 0) for k in keys}
    require(min(info[k] for k in keys[:3]) > 0 and info["dropped"] <= info["total"]
            and all(type(info[k]) is int for k in keys[3:]), f"Invalid playback counters in {path}")
    require(abs(info["duration"] - duration) <= 1 / fps + .001,
            f"{path} duration disagrees with this film. Check the playback file.")
    if "callback_gaps_over_100ms" in data:
        info["callback_gaps_over_100ms"] = [interval(p, info["duration"], "callback gap")
                                             for p in data["callback_gaps_over_100ms"]]
    if "audio_peak_samples" in data:
        samples = data["audio_peak_samples"]
        require(isinstance(samples, list), "Invalid audio_peak_samples")
        prev = -1
        for t, peak in samples:
            require(prev <= number(t, "sample time", 0) <= info["duration"] + .001, "Invalid sample times")
            number(peak, "audio peak", 0)
            prev = t
        n = data["nonzero_samples"]
        require(type(n) is int and 0 <= n <= len(samples), "Invalid nonzero_samples")
        info.update(audio_samples=len(samples), nonzero_samples=n)
    return info


def analyze(path, replay, side, pairs):
    data = read(path)
    video, rhythm = data["video"], data["rhythm"]
    duration = number(video["duration_s"], "duration", 0)
    require(duration > 0 and type(video["frames"]) is int and video["frames"] > 0, "Invalid video length")
    rate = str(video["avg_fps"])
    fps = video["frames"] / duration if rate in ("0/0", "N/A") else float(Fraction(rate))
    require(math.isfinite(fps) and fps > 0, "Invalid frame rate")
    require(isinstance(data["source"], str) and isinstance(video["size"], str)
            and type(data["technical_pass"]) is bool, "Invalid audit metadata")
    for key in ("errors", "warnings"):
        require(isinstance(data[key], list) and all(isinstance(item, str) for item in data[key]),
                f"Expected an array of {key} in {path}")
    crop = number(data["ignore_bottom"], "ignore_bottom", 0)
    require(crop < 1, "Invalid crop")
    activity = rhythm["activity_per_100ms"]
    require(rhythm["window_s"] == [0, duration] and isinstance(activity, list) and activity
            and -.00001 <= len(activity) - duration * 10 < 1.00001,
            "Need a complete audit with 100 ms bins. Rerun audit.py without --window.")
    for x in activity:
        number(x, "activity bin", 0)
    peaks = rhythm["peak_bins_s"]
    require(isinstance(peaks, list) and all(number(t, "peak", 0) < duration for t in peaks)
            and all(a < b for a, b in zip(peaks, peaks[1:])), "Check peak times and order")
    flags = {kind: [] for kind in ("quiet", "stall", "spike", "flat")}
    require(isinstance(data["review"], list), "Invalid review list")
    for mark in data["review"]:
        flags[mark["type"]].append(interval([mark["at_s"], mark["end_s"]], duration, mark["type"]))
    mix = data["audio"]
    if mix is not None:
        mix = {k: None if mix[k] is None else number(mix[k], k) for k in ("LUFS_I", "dBTP", "LRA")}

    def span(a, b):
        # Weight boundary bins by their overlap with this interval, including the tail.
        lo, hi = a * 10, b * 10
        change = sum(activity[i] * (min(hi, i + 1) - max(lo, i))
                     for i in range(math.floor(lo), min(len(activity), math.ceil(hi))))
        points = [t for t in peaks if a <= t < b]
        spacing = [q - p for p, q in zip(points, points[1:])]
        n = min(3, len(points))
        group = min((points[i:i+n] for i in range(len(points)-n+1)),
                    key=lambda ts: ts[-1] - ts[0]) if n > 1 else []
        quiet = [[max(a, p), min(b, q)] for p, q in flags["quiet"] if p < b and q > a]
        held = sum(q-p for p, q in quiet)
        return {"range_s": [a, b], "mean_change_100ms": round(change / (hi - lo), 3),
                "peaks": len(points), "median_peak_gap_s": round(median(spacing), 4) if spacing else None,
                "tightest_peaks_s": group, "quiet_s": round(held, 5),
                "quiet_percent": round(100 * held / (b-a), 2), "peaks_per_10s": round(10 * len(points) / (b-a), 2),
                "longest_quiet_s": max(quiet, key=lambda pq: pq[1]-pq[0], default=[]),
                "stalls_s": [p for p, _ in flags["stall"] if a <= p < b]}

    for pair in pairs:
        pair[side] = span(*interval(pair[side], duration, f"{pair['name']} / {side}"))
    return {"source": data["source"], "video": {"size": video["size"], "duration_s": duration,
            "frames": video["frames"], "fps": round(fps, 6)}, "ignore_bottom": crop, "audio": mix,
            "technical_pass": data["technical_pass"], "errors": data["errors"], "warnings": data["warnings"],
            "playback": playback(replay, duration, fps), "flags_s": flags, "whole": span(0, duration),
            "bands": [span(t, min(duration, t+10)) for t in range(0, math.ceil(duration), 10)]}


def label(s):
    return re.sub(r"([\\|`*_\[\]])", r"\\\1", html.escape(" ".join(s.split())))


def markdown(result):
    lines = ["# Film comparison", "", *("- " + s for s in result["notes"])]
    header = ["", "| Film / passage | Seconds | Change | Peaks | Median gap | Tightest peaks | Quiet total | Longest quiet | Stalls |",
              "|---|---|---:|---:|---:|---|---:|---|---|"]

    def times(values):
        return ", ".join(f"{t:g}" for t in values[:3]) + (" ..." if len(values) > 3 else "") or "-"

    def bounds(values):
        return " to ".join(f"{t:g}" for t in values) or "-"

    def row(name, s):
        lines.append(f"| {name} | {bounds(s['range_s'])} | {s['mean_change_100ms']:.2f} | {s['peaks']} "
                     f"| {s['median_peak_gap_s'] or '-'} | {times(s['tightest_peaks_s'])} "
                     f"| {s['quiet_s']:g} | {bounds(s['longest_quiet_s'])} | {times(s['stalls_s'])} |")

    for side in SIDES:
        film = result[side]
        v, m, p = film["video"], film["audio"], film["playback"]
        lines.extend(["", f"## {side.title()} / {label(film['source'])}", "",
                      f"- {v['duration_s']:g} s, {v['frames']} frames, {v['fps']:g} fps, {label(v['size'])}. "
                      f"Bottom excluded {film['ignore_bottom']:.1%}. Technical checks "
                      + ("passed." if film["technical_pass"] else "failed.")])
        lines.extend("- " + label(w) for w in film["errors"] + film["warnings"])
        whole = film["whole"]
        lines.append(f"- Average {whole['peaks_per_10s']:g} peaks per 10 s. "
                     f"Quiet spans occupy {whole['quiet_percent']:g}% of the film.")
        if m:
            levels = [(m["LUFS_I"], "LUFS-I"), (m["dBTP"], "dBTP"), (m["LRA"], "LU range")]
            lines.append("- Mix " + " / ".join(f"{x if x is not None else 'unavailable'} {u}" for x,u in levels))
        else:
            lines.append("- No audio track.")
        if p:
            line = (f"- Playback {p['rate']:g}x in {p['elapsed']:g} s. Dropped {p['dropped']} of {p['total']} "
                    f"frames, {p['callbacks']} callbacks.")
            if "callback_gaps_over_100ms" in p:
                line += f" Callback gaps above 100 ms {len(p['callback_gaps_over_100ms'])}."
            if "audio_samples" in p:
                line += f" Nonzero audio samples {p['nonzero_samples']}/{p['audio_samples']}."
            lines.append(line)
        else:
            lines.append("- No playback log supplied.")
        lines.extend(header)
        row("Whole film", film["whole"])
        for band in film["bands"]:
            row(side.title(), band)
    if result["passages"]:
        lines.extend(["", "## Paired passages", *header])
        for pair in result["passages"]:
            for side in SIDES:
                row(f"{label(pair['name'])} / {side}", pair[side])
    return "\n".join(lines + ["", "## Review at normal speed", "", *("- " + p for p in PROMPTS), ""])


def player(result, paths, folder):
    template = Path(__file__).resolve().parent.parent/"assets"/"compare.html"
    page = template.read_text(encoding="utf-8")
    if not all(path.is_file() for path in paths):
        raise ValueError("--media requires both original files to exist")
    files = [quote(Path(os.path.relpath(p.resolve(), folder.resolve())).as_posix(), safe="/") for p in paths]
    values = [(result[s]["audio"] or {}).get("LUFS_I") for s in SIDES]
    gains = [1, 1]
    if all(v is not None for v in values):
        gains = [round(10**((min(values)-k)/20), 5) for k in values]
    settings = {"labels": [p.name for p in paths], "gains": gains,
                "title": f"{paths[0].stem} / {paths[1].stem}",
                "matched": all(v is not None for v in values)}
    passages = [{"name": p["name"], **{s: p[s]["range_s"] for s in SIDES}} for p in result["passages"]]
    for marker, content in [("/*LOCAL_FILES*/[]", files), ("/*PASSAGES*/[]", passages),
                            ("/*PLAYER_SETTINGS*/{}", settings)]:
        if page.count(marker) != 1:
            raise ValueError("Unexpected comparison player template")
        page = page.replace(marker, json.dumps(content).replace("<", "\\u003c"))
    return page


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for side in SIDES:
        p.add_argument(side, type=Path, help=f"Complete {side} report.json")
        p.add_argument(f"--{side}-playback", type=Path, help=f"Optional {side} playback.json")
    p.add_argument("--passages", type=Path, help="JSON array with a name and reference and candidate [start, end] seconds per item")
    p.add_argument("--media", nargs=2, type=Path, metavar=("REFERENCE_VIDEO","CANDIDATE_VIDEO"),
                   help="Build a local player with relative media paths, passage marks and level-matched playback")
    p.add_argument("--out", type=Path, required=True, help="New output directory")
    args = p.parse_args()
    try:
        pairs = read(args.passages) if args.passages else []
        require(isinstance(pairs, list), "Passages must be a JSON array")
        seen = set()
        for pair in pairs:
            require(isinstance(pair, dict) and set(pair) == {"name", *SIDES}
                    and isinstance(pair["name"], str) and pair["name"].strip(), "Check passage names and fields")
            key = pair["name"].strip().casefold()
            require(key not in seen, "Passage names must be distinct")
            seen.add(key)
        notes = list(NOTES)
        result = {"notes": notes, "review_prompts": PROMPTS, "passages": pairs}
        for side in SIDES:
            try:
                result[side] = analyze(getattr(args, side), getattr(args, side+"_playback"), side, pairs)
            except KeyError as exc:
                raise ValueError(f"Missing or unknown {side} field {exc}. Check the audit and playback files.") from exc
            log = result[side]["playback"]
            if log and abs(log["duration"] - log["elapsed"]) > max(.4, log["duration"] * .05):
                notes.insert(0, f"The {side} ran outside the expected wall time. Check stalls and replay before judging rhythm.")
            if log and log["rate"] != 1:
                notes.insert(0, f"The {side} playback log uses {log['rate']}x. Repeat at 1x for timing judgments.")
        if result["reference"]["ignore_bottom"] != result["candidate"]["ignore_bottom"]:
            notes.insert(0, "Crops differ. Rerun both audits with the same --bottom before comparing change levels.")
        if any(result["reference"]["video"][k] != result["candidate"]["video"][k] for k in ("fps", "size")):
            notes.insert(0, "Frame rate or dimensions differ. Treat change levels as approximate context.")
        page = player(result, args.media, args.out) if args.media else None
        content = markdown(result)
        raw = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)
        args.out.mkdir(parents=True, exist_ok=False)
        (args.out/"comparison.json").write_text(raw+"\n", encoding="utf-8")
        (args.out/"comparison.md").write_text(content, encoding="utf-8")
        if page:
            (args.out/"compare.html").write_text(page, encoding="utf-8")
        print(args.out/"comparison.md")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ArithmeticError) as exc:
        p.error(f"Cannot compare inputs or write output. {exc}")


if __name__ == "__main__":
    main()
