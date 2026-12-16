# Review exports and compare references

Run locally with Python 3.9+, NumPy, FFmpeg, and ffprobe. Choose a new output directory each time. These examples run from the skill root. Substitute actual file names, dimensions, frame rate, and edit length. Omit `--frames` if unknown.

```sh
python3 scripts/audit.py master.mp4 --size 1920x1080 --fps 60 --frames 3600 --out check-v1
python3 scripts/audit.py vertical.mp4 --size 1080x1920 --fps 30 --silent --out check-v2
python3 scripts/audit.py source.mov --reference --window 0.8 58.6 --out check-source
```

- Decode each delivery version in full. The script reads the first video and audio streams and checks orientation using rotation metadata. `--fps` accepts fractions such as `30000/1001`. When omitted, the script tests constant cadence against the file's average frame rate. Pass explicit targets when delivery specifications are known.
- Audio is expected by default. Use `--silent` for silent placements and loops. It permits a missing or silent track and still checks any track present. `--reference` allows silent or variable-frame-rate recordings and uses actual presentation timestamps. `--window` limits only rhythm statistics to a range in seconds from the first frame. Technical checks, audio measurements, and anomaly detection still cover the full film.
- By default, picture analysis excludes the bottom 15% for captions. Adjust `--bottom` when subtitles are absent, placed elsewhere, or important controls sit near the bottom. Use `0` for the full frame. Extracted images always show the full composition.

## Interpret the results

Exit code 2 indicates an argument, path, or dependency issue. For exit code 1, inspect `errors` in `report.json` first. Trace decode failures, specification mismatches, timestamp gaps, missing audio, or duration mismatches back to the source project. Delivery frames are checked against the target clock. Audio and picture start and end times may differ by up to one frame plus 1 ms. Exit code 0 means only that technical checks passed.

1. Inspect the opening, middle, and final frame in `overview.jpg`. Read every candidate in `review` and replay the surrounding action at `at_s`. `seams.jpg` contains up to eight nonoverlapping triplets. Each row shows the preceding, candidate, and following frame. `sheet_frames` lists zero-based frame numbers in image order.
2. `flat` indicates low contrast. Check for blank frames or accidental masks. `spike` indicates an abrupt change relative to neighboring frames. Check for flash cuts or jumping assets. `stall` indicates a near-stop within movement. Check for duplicate frames or clock interruptions. `quiet` marks at least 0.35 seconds of low change. Distinguish deliberate reading time from unintended pauses. A stable download panel at the end can be appropriate. Check localized empty cards, cropped text, motion feel, and story shot by shot.
3. In `audio`, examine integrated loudness `LUFS_I`, true peak `dBTP`, and loudness range `LRA`. The script measures these values. Listen to the actual export under target playback conditions. Check voice, contact sounds, and musical phrases against the action, especially seams in shorter edits. Record the reasoning behind each warning and visual candidate assessment.
4. Use the same crop fraction, comparable passages, and identical tools on both films. The long edge is scaled to 480 pixels, yielding 480 × 270 for 16:9. Grayscale frame differences accumulate by presentation time into 100 ms bins and are smoothed with weights 0.18, 0.64, and 0.18. In `rhythm`, values below 2 indicate low change. A value above 8 that is a local maximum within 0.2 seconds on either side marks a peak. Use peak spacing and the distribution of quiet intervals to find slow or crowded passages, then compare equivalent actions at normal speed. Brightness, framing, bitrate, frame rate, and captions affect the readings. Peaks cannot measure cut count or quality.

After correcting shared logic, recheck every call site. Recheck all affected exports, watch each at 1×, listen to each sound version, and identify anything you could not verify directly.

## Check stationary subjects at delivery resolution

Activity at thumbnail size can miss a moving edge or react to a typing cursor inside a fixed card. For each intended hold, follow [Stable windows and cards](holds.md) and run [check_holds.py](../scripts/check_holds.py) on the finished export. Track rigid features, including corners when visible. Inspect every failure or lost match in context. Recheck the clean master and captioned delivery after compositing.

## Verify that the export kept the mix in time

For a film with a separate source mix and named events on the picture timeline, run the following optional diagnostic. It needs the original mix used for that exact export. Use the plan's `mix` path or supply `--mix path/to/master.wav`. For a range export, set `--first` to the first source frame.

```sh
python3 scripts/check_sync.py cut/film.mp4 project/film.json --out sync.json
```

The script compares local 48 kHz mono waveforms near event frames by normalized cross-correlation. It searches up to 100 ms either way by default. Use `--search-ms` for a different limit. Positive lag means the decoded signal arrived later. Review every low-confidence, periodic, out-of-window or shifted result, including smaller offsets that matter to the action. Long quiet passages and steady tones can give ambiguous matches. Compare full-stream presentation timestamps separately with `audit.py`.

A perfect match can reproduce a mistimed edit perfectly. Inspect the visible contact and the isolated sound attack as described in [Sound and captions](sound.md). Listen for perceived timing, deliberate leads and masking in the exported mix. Keep the script's findings separate from that judgment.

## Inspect text against the underlying picture

For SDR cuts built by the toolkit, run the following check on the exact clean version, captioned version and map produced in one output directory. It uses FFmpeg and NumPy.

```sh
python3 scripts/check_captions.py cut/clean.mp4 cut/film.mp4 cut/caption-map.json --out ink.json
```

- Review every line and any skipped rows. The script compares up to 768 pixels sampled inside opaque glyphs on every settled frame. It measures relative luminance against the same positions in the clean picture. The default 4.5 target is a diagnostic setting. Change it with `--target` for the job. The method uses an sRGB display approximation on decoded BT.709 SDR exports.
- Each line reports the lowest fifth-percentile contrast, the worst frame and half-open review windows. Check both videos there. Look at the cue entrances and exits separately, including partially visible letters and fast sweeps. Thin text at a small output may leave too few opaque samples. Short cues may have no settled frames. Check those manually. A good result cannot certify readability, spelling or visual hierarchy.
- Check each line's separate `background.review_ranges`. A row label passing behind a caption can compete with it even if the stroke contrast passes. For each sampled point the script measures the clean picture's luma spread on a three-by-three grid with a radius near one fifth of the letter height. It flags frames where the 95th percentile exceeds `--detail-limit` (default 26 on a 0 to 255 scale). Review the full composition and the stationary strip in sequence. Intentional texture can trigger the same signal. A low reading can miss a small object between samples.
- If a bright edge or control crosses a caption, move the composition first, or change the timing or backing. If a light theme weakens the accent, set a conservative cue surface and derive a darker shade of the same product hue. Check all other scenes using that setting and remeasure the re-encoded result.

## Review hero shots in context

Use [review_heroes.py](../scripts/review_heroes.py) with your [scene notes](hero-shots.md) when checking passages with their neighbors. It builds an offline page from a local, browser-playable movie and a project JSON file. It uses the original movie at 1× with its own audio. No trim, retime or upload occurs. Pick the actual discoveries in this film. The example illustrates the data format only.

```json
{
  "shots": [{
    "name": "The second take",
    "range": [62, 233],
    "carry": "The selected breath identifies the same splice before and after the close-up.",
    "sound": "Listen for one inhale and an uninterrupted phrase. Leave the join free of extra Foley.",
    "beats": [
      [81, "The editor marks the repeated take."],
      [129, "At sample scale the two waveform edges meet."],
      [182, "The playhead passes the splice on the surviving take."],
      [212, "The next line begins without another breath."]
    ],
    "joins": [101, 161]
  }]
}
```

```sh
python3 scripts/review_heroes.py master.mp4 shots.json --out screening
```

Use a zero-based picture timeline with the first picture at time zero. Each half-open `range` includes the meaningful action before and after the reveal. Include at least three ordered `beats` from cause through discovery to result. Write the actual `carry` and `sound` decisions, including intentional silence. Optional `joins` identify the first frames on the new side of each seam. They produce strips of up to five adjacent frames from the movie. The page uses decoded presentation times, including for variable frame rates.

Open `screening/index.html` with the original movie in its relative location. Select a passage and play it from the start. Replay muted, then inspect the decoded stills and their frame numbers. Link to a passage with `#shot=1`, counting from one. The browser's playback boundaries and seeks are approximate. Confirm fine registration at native size from the source. The page contains your notes and extracted images. Keep private footage and reviews local. For different versions, use the paired player below. Review the complete export as well.

## Compare two versions or two products

Use the [whole-film review](whole-film.md) with the [local player](../assets/compare.html). Choose two local films or prefill it from complete audit reports. Use authorized material only and keep third-party reference films out of delivery packages. Set each action's own start and end, in seconds. The optional passages file contains an array such as the following.

```json
[
  {"name": "Selection lands", "reference": [7.2, 10.3], "candidate": [18.1, 21.5]},
  {"name": "Result becomes readable", "reference": [21.1, 24.7], "candidate": [33.2, 38.7]}
]
```

```sh
python3 scripts/compare_passes.py source-audit/report.json cut-audit/report.json \
  --reference-playback source-replay/playback.json --candidate-playback cut-replay/playback.json \
  --passages passages.json --media source.mp4 cut.mp4 --out comparison
```

Only the reports and a new output directory are required. Use the full duration without `--window`. With `--media`, open the generated `compare.html` beside its original relative paths. It references the files locally, keeps their individual running times and attenuates the louder side when both integrated levels are known. The original files remain unchanged. Use A, B or M for the left sound, right sound or mute. Replay each named passage and inspect the independent time displays. Link directly to a prepared passage by appending `#passage=1` to the page URL, counting from one. The shorter picture holds while the longer one finishes. Browser synchronization is approximate. Confirm exact offsets against the original frames and waveform.

Read `comparison.md` for ten-second bands, including the partial tail, and matched actions. Use `comparison.json` for downstream checks. A long quiet span counts only intervals flagged by the audit. Its duration can differ from the percentage of all low-change bins. Keep visual observations and the reason to change or retain a passage alongside these measurements.

For revisions, compare the cause, peak speed, and landing of the same action. When comparing a new film with available earlier work, also mute and mask the brand. Compare first impression, reveal order, how the subject moves, climax, and ending. If only color, typography, and music have changed while the choreography stays the same, rebuild the storyboard unless the user explicitly wants a consistent series.
