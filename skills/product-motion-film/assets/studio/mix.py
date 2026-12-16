"""Assemble local stems from film.json on its video frame clock. Requires NumPy + FFmpeg."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import math
import re
import subprocess as sp

import numpy as np

RATE = 48000


def require(condition, message):
    if not condition:
        raise ValueError(message)


@lru_cache(maxsize=6)
def load(path):
    require(path.is_file(), f"Missing audio file {path}")
    raw = sp.check_output(["ffmpeg", "-nostdin", "-v", "error", "-xerror",
                           "-protocol_whitelist", "file,pipe", "-i", str(path), "-map", "0:a:0",
                           "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"])
    samples = np.frombuffer(raw, "<f4").reshape(-1, 2)
    require(len(samples) and np.isfinite(samples).all(), f"Empty or invalid audio {path}")
    return samples


def write(path, data):
    sp.run(["ffmpeg", "-v", "error", "-n", "-ar", str(RATE), "-ac", "2",
            "-f", "f32le", "-i", "pipe:0", "-c:a", "pcm_f32le", str(path)],
           input=data.astype("<f4", copy=False).tobytes(), check=True)


def assemble(film, staging):
    fps = film["fps"]
    events = film.get("events", {})
    require(fps > 0 and film["frames"] > 0, "Check frame rate and length")

    def sample(frame):
        if isinstance(frame, str):
            require(frame in events, f"Unknown event {frame}")
            frame = events[frame]
        require(isinstance(frame, int) and 0 <= frame <= film["frames"], f"Bad frame {frame}")
        return round(RATE * frame / fps)

    size = sample(film["frames"])
    dest = Path(film["mix"])
    require(dest.suffix.lower() == ".wav" and not dest.parent.exists() and
            Path.cwd().resolve() in dest.resolve().parents,
            "Set mix to a WAV inside a new directory, e.g. audio-v2/mix.wav")
    tracks = film["audio"]
    require(tracks, "No tracks")
    master = np.zeros((size, 2), np.float32)
    for name, track in tracks.items():
        require(re.fullmatch(r"[A-Za-z0-9_-]+", name) and name.lower() != dest.stem.lower(),
                f"Invalid or reserved track name {name}")
        require(track["clips"], f"No clips on {name}")
        lane = np.zeros_like(master)
        for clip in track["clips"]:
            path = Path(clip["file"]).resolve()
            require(Path.cwd().resolve() in path.parents, f"Copy audio into the project: {path.name}")
            src = load(path)
            start = sample(clip.get("at", 0)) + round(clip.get("offset_ms", 0)*RATE/1000)
            trim = round(clip.get("trim_s", 0)*RATE)
            require(0 <= start < size and 0 <= trim < len(src), f"Bad start or trim for {path.name}")
            count = sample(clip["end"])-start if "end" in clip else len(src)-trim
            require(0 < count <= len(src)-trim and start+count <= size,
                    f"Check length for {path.name}. Use end to trim explicitly or supply a longer clip.")
            chunk = src[trim:trim+count] * (10**(clip.get("db", 0)/20))
            for key, view in [("in_ms", chunk), ("out_ms", chunk[::-1])]:
                n = round(clip.get(key, 0)*RATE/1000)
                require(0 <= n <= count, f"Invalid {key} for {path.name}")
                if n:
                    view[:n] *= np.sin(np.linspace(0, np.pi/2, n))[:, None]**2
            lane[start:start+count] += chunk
        curve = track.get("gain", [[0, 0]])
        xs = [sample(t) for t, _ in curve]
        require(xs and all(a < b for a, b in zip(xs, xs[1:])), f"Order gain points on {name}")
        ys = [v for _, v in curve]
        for i in range(0, size, RATE):
            db = np.interp(np.arange(i, min(size, i+RATE)), xs, ys)
            lane[i:i+RATE] *= (10**(db/20))[:, None]
        require(np.isfinite(lane).all(), f"Non-finite samples on {name}")
        write(staging/(name+".wav"), lane)
        master += lane
    peak = float(np.max(np.abs(master)))
    require(peak > 0 and math.isfinite(peak), "No valid mix signal")
    gain = min(1, 10**(-2/20)/peak)
    write(staging/dest.name, master*gain)
    dest.parent.parent.mkdir(parents=True, exist_ok=True)
    dest.parent.mkdir(exist_ok=False)
    for file in staging.iterdir():
        file.rename(dest.parent/file.name)
    print(f"{dest} · {size} samples/channel · master gain {20*math.log10(gain):.2f} dB · check encoded true peak")


if __name__ == "__main__":
    with TemporaryDirectory(dir=".") as staging:
        assemble(json.loads(Path("film.json").read_text(encoding="utf-8")), Path(staging))
