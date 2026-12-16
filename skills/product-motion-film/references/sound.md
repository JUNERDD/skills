# Sound, captions, and recutting

## Choose the listening perspective

For muted placements, first verify that the entire message survives without sound. Where audio adds value, start with sounds inherent to the product or the rhythm of its use. Consider continuous ambience, a single Foley sound, narration, an original musical phrase, or a combination. Avoid defaulting to electronic drums, a piano opening, a male English voice, or dense notification sounds.

- **Narration.** Let one speaker's continuous thought introduce each successive action naturally. Alternate benefits with concrete capabilities. Avoid reading aloud every number, button, and price already visible. Record or generate whole paragraphs with consistent speaker, distance, emotion, and breathing. Preserve room between sentences. Leave visual peaks free of narration. Time an actual read before editing. Avoid speeding up the entire track to fit. Listen separately to terms, product names, acronyms, numbers, and switches between Chinese and English. Use voices you have rights to. Keep external services within authorized limits and exclude private materials.
- **Score.** Test a phrase with a build, a change, and a resolution. Decide which sound owns each beat. Remove a layer under dense explanation. Leave room before an important result or spoken brand name. Connect opening and closing impacts through timbre, key, and decay. Equal BPM can yield different accents. Check how downbeats, weak beats, syncopation, rests, and peak screen velocities relate.
- **Foley.** Short sounds can mark presses, collisions, landings, surface friction, and key light effects. Anchor each sound to an event. Avoid sonifying an entire cursor path. Reserve whooshes for real traversals of space. Mute one stem for an A/B check and remove it if the message becomes clearer. Avoid adding a chime to every character, icon, and transition.
- **Mix.** Retain separate voice, music, and effects stems plus a master, typically at 48 kHz. Automate gain by phrase or emphasis, use short fades at seams, and check mono, headphones, and small speakers. Follow the channel's integrated loudness and true-peak requirements. Remeasure after final encoding, including AAC. Without a specified target, audition around −16 to −14 LUFS-I with 1–2 dB of true-peak headroom. Let the content and explicit specifications guide the mix. Listen to judge arrangement and feel. Record sources and rights status. Flag unverified permissions.

## Verify cause and sound together

Give important events one source of timing. A contact on zero-based frame `f` occurs at `f / fps` seconds. At sample rate `R`, its nominal sample is `round(f * R / fps)`. Compute each event from the origin. Keep intentional offsets and the measured onset of the actual sound separate. A slow attack may need a lead. A peak can arrive after contact even when the attack is correct.

For a useful check, mark one precise action near the start, one in the middle, one late in the film and each major handoff. Inspect the motion at contact and release. Solo its effect, locate the first perceptible transient, then listen to the original mix around it. Confirm the encoded mix has no cumulative shift at those points with a [waveform check](audit.md) when the original mix is available. Avoid claiming sample-accurate sync from a shared timeline alone. A global stream offset, an early trigger and a masked attack need different repairs.

Tie sound families to materials and actions. Related gestures can share pitch or texture without reusing a single effect on every cut. A quiet phrase may gain clarity by dropping an instrument or an unnecessary cue. Audition the change against both adjacent passages, including the first and last consonants.

## Keep text independent

1. Choose narration, in-product language, captions, and localized versions for the audience and channel. Preserve punctuation and pronunciation hints in the narration script. Group captions by meaning and breath. Time them to actual speech and standardize terminology. By default, remove trailing periods, dots, and commas from captions. Preserve question marks, internal punctuation, versions, decimals, and URLs. Preserve exact copy for verbatim checks, legal language, or user requests.
2. Pin captions to output coordinates. At actual playback size, leave safe space for platform controls, cutouts, and UI focal points. Avoid hard white bands or full-screen masks. Lay out the entire line before subtle vertical movement or changes to glyph brightness. Keep captions independent of generated text and completely still when needed. Check the [background around the letters](audit.md) as well as the ink. A faint second line, pointer or moving window edge can compete with the words despite adequate contrast. Check bright, dark, mixed-background, translucent, and long-line frames. If reading time is short, revise segmentation, wording, and holds first.
3. Give bilingual lines clear hierarchy. Rebalance color, baseline, and size for a single-language cut. Avoid empty rows. Skip duplicate burned-in captions when identical copy is already in the end frame. Keep all spoken dialogue in the independent SRT. A caption-free version retains product text and narrative titles.
4. Derive burned-in captions, subtitle files, and review markers from the same timeline. Check the final utterance and last frame in every version. Account for differences in line length, glyph coverage, and wrapping across single-language and bilingual cuts.

## Decide when to change audio

| Picture change | Audio treatment |
|---|---|
| Skin, layout, or caption language only, with action timing preserved | Lock the mix, reuse the audio stream where possible, and verify its hash. Replace the voice if the spoken language must change. |
| Speed or click landing moves within a fixed-length shot | Reposition the relevant effects. Recheck spoken stresses, captions, and musical transients. Leave unrelated tracks in place. |
| A passage is removed, reordered, or retimed | Recut dialogue by meaning. Join music on complete phrases and rearrange if needed. Retrigger Foley from the revised event list. Recalculate captions, chapters, ending, short cuts, and samples. |
| A short spot is drawn from the main film | Choose the single point to prove and design bridges for missing context. Music can run continuously while voice and action sounds are edited separately. Avoid uniform time compression. |

Use one edit frame axis throughout. Convert each boundary with `sample(f) = round(f × sampleRate / fps)`. Subtract adjacent boundaries to avoid cumulative rounding drift. After export, listen to the first impact, at least a sentence on either side of each jump, the spoken brand, and the final decay. Then watch and listen to the whole film at normal speed.

## Choose a sweep color for each film

- Start with the product's link, selected state or other approved accent, preferably from measured interface colors. Keep the hue recognizable. A violet link may need a lighter violet on charcoal footage and a deeper violet on an ivory surface. Do not inherit a hue from a reference film or from another brand's demo.
- Check the actual strip behind the text at entrance, strongest emphasis and exit. Move unrelated labels, cursors, moving nodes and bright highlights away from the baseline. Where the surface contains mixed values, reserve space, cut the cue at a theme change or use a locally graded backing. Hold a stable polarity across a line. Avoid a per-frame color switch that flickers with the background.
- Test the base, accent and intermediate colors on encoded frames. Inspect a small-screen view at normal speed. The toolkit's ratio estimate uses the supplied surface and ideal solid sRGB ink. It cannot account for a bright object moving behind a letter, fades, thin antialiasing or compression. Keep text readable without the sweep. When a product has no suitable accent, leave it neutral.
- To check portability, substitute a markedly different accent, rebuild one bright and one dark cue, then remove the accent. Confirm that the highlight follows the product, that the unbranded result is neutral, and that the mix and underlying shot timings stay unchanged.

## Assemble stems from action frames

With the [local production toolkit](studio.md) and prepared voice, music, and effects, run `python3 mix.py` from the project root. It needs NumPy and FFmpeg. Merge the following fields into `film.json`, preserving existing events used by the picture. This example covers 240 frames at 30 fps. Replace the events and local media files with the project's own. Supply at least eight seconds of music. Voice and click clips use their own lengths. Keep only the tracks the film needs.

```json
{
  "mix": "sound-v1/mix.wav",
  "events": {"touch": 67, "line": 89, "tail": 181},
  "audio": {
    "voice": {"clips":[{"file":"media/line.wav","at":"line","out_ms":12}]},
    "music": {"clips":[{"file":"media/music.wav","end":240,"out_ms":160}],
              "gain":[[0,-5],[78,-5],["line",-11],["tail",-11],[194,-5]]},
    "fx": {"clips":[{"file":"media/touch.wav","at":"touch","db":-4}]}
  }
}
```

`at` sets the timeline start and `end` the exclusive end. Either accepts an event name or frame number. Omit `at` to start at zero. Omit `end` to play to the source's end. Trim overlong clips explicitly. `trim_s` removes seconds from the start of the source, `offset_ms` advances or delays the onset, and `in_ms` and `out_ms` set fades. `db` controls clip gain. Supply track `gain` as chronological pairs of frames and dB values for smooth interpolation. Use letters, digits, hyphens, or underscores for names.

Write each mix to a new directory. Retain the stems and a 48 kHz stereo floating-point master. If needed, the mixer attenuates the master uniformly to a sample peak of −2 dBFS. Check encoded true peak and loudness separately. Supply your own score and narration. After changing event frames, rerender sound and picture, then listen again.
