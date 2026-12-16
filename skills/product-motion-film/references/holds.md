# Stable windows, cards and other rigid subjects

Use this pass whenever a shot contains a reading pause, typing, a menu choice, a waiting state or a stationary product. A viewer should be able to follow a moving detail without the surrounding object wobbling. Choose where to hold from the action and the shot design. A deliberate follow shot or a hand-held recording can require different staging.

## Stage the action

1. Mark the first settled frame, last settled frame and next departure. Include the time between a click and its response. Assign one owner to the screen-space movement of the subject. Decide which edge or hinge stays fixed during a genuine resize.
2. Compose deliberate changes of viewpoint as travel between poses. Stop the complete transform chain during a hold. Check camera, parent, pivot, local translation, rotation, scale, perspective, viewport, crop, layout bounds and any automatic tracking. Disable idle sine waves, recoil, lingering springs and overlapping slow pushes on the rigid group. Keep fractional coordinates consistent. Per-frame rounding of moving children can introduce steps.
3. Keep the action clock running. Animate the pressed control, selection, input, timer, indicator, highlight, chart, sound or other evidence independently. A card can hold steady as a row appears. Reserve room for text and counters. If a real menu grows, keep its attachment edge fixed and test its final outline after expansion.
4. Check handoffs. Share the projected shape, content rect, mask, border, shadow and matte between owners. A disappearing one-pixel rim can resemble motion. Match the incoming and outgoing position and velocity. End an active drag on the landing pose. Release camera travel only when attention moves again.
5. While the subject moves, keep interpolation continuous through intentional waypoints. Check screen velocity before, during and after the hold. Avoid a sudden brake, backward correction, catch-up burst or click-induced zoom. Protect the observed action timing and sound cues. Never freeze the whole frame to hide jitter.

For the [local studio](studio.md), define one track outside the draw loop. A row contains arrival time, departure time and the values to hold. Equal times define a waypoint. The example values describe one possible move.

```js
import {poseTrack} from './motion.js'

const cameraPose = poseTrack([
  [0, 0.35, 940, 485, 1, 0],
  [0.65, 0.65, 860, 440, 1.25, -0.018],
  [1.1, 2.7, 720, 405, 1.55, 0],
  [3.4, 4, 980, 490, 1, 0]
])

export function drawPanel(g, time, center, panel, contents) {
  const [x, y, scale, turn] = cameraPose(time)
  g.save()
  g.translate(960, 540)
  g.rotate(turn)
  g.scale(scale, scale)
  g.translate(-x, -y)
  panel(g)
  contents(g, time, center)
  g.restore()
}
```

Keep all shutter samples for a settled frame on the plateau. Sample discrete edits at exposure center. Keep a fixed backing surface if texture or glyph rasterization changes between otherwise identical poses.

## Prove the hold

- Project all four corners, or equivalent landmarks, through the final transform for **every frame** of the hold. Check positions and dimensions against the first frame. Include the neighboring transition frames in the visual review. A constant center can hide scale or rotation. A matching end frame can hide an excursion.
- At 1×, compare the same gesture before and after with a fixed screen guide. Inspect the full composition, then a native-pixel crop. Test the final encoded file on the delivery clock. Verify that the intended internal action still happens, the next transition has energy and sound still lands.
- If the coordinates move, trace the shared parent, layout and camera first. If only the pixels change, compare clean frames with the encoded version for resampling, inconsistent masks, subpixel text hinting, compression or color changes. Check the player for dropped frames or uneven pacing separately.

### Measure a decoded export

Use [check_holds.py](../scripts/check_holds.py) from the skill root with Python 3.9+, FFmpeg, ffprobe, NumPy and OpenCV (`opencv-python-headless` is sufficient). For each rigid object, select at least two distant non-overlapping, distinctive patches that constrain both axes. Prefer all four visible corners. For cropped views choose fixed labels, icons or texture attached to that object. Exclude moving controls, cursors, captions, specular highlights, blinking text and unrelated background. Use a separate entry for each nested surface. Use matching physical landmarks in a comparison and remeasure their coordinates if framing differs.

```json
{
  "size": [1920, 1080],
  "fps": 60,
  "holds": [
    {
      "name": "Window while typing",
      "frames": [66, 162],
      "anchors": {
        "top left": [308, 148, 96, 84],
        "top right": [1516, 148, 96, 84],
        "bottom left": [308, 794, 96, 84],
        "bottom right": [1516, 794, 96, 84]
      }
    }
  ]
}
```

Use displayed output pixels. Each box is `[x, y, width, height]` measured on the first held frame. Frame indices are zero-based with an exclusive end. Use a constant-frame-rate export and a fresh report path.

```sh
python3 scripts/check_holds.py cut/film.mp4 holds.json --out checks/holds.json
```

Each patch is matched to its initial appearance with a subpixel fit. The report records the largest displacement between any two tracked positions, the worst frame pair, adjacent jumps, end displacement and changes in distance between anchors. The default 0.25 output pixel tolerance is a diagnostic starting point for a clean digital hold. Source poses should be identical. Use repeated encodes of a known fixed surface to characterize measurement noise.

Exit 1 requires inspection. A failed match, weak detail, ambiguous repetition, obstruction or a search-boundary hit leaves the hold unverified. Inspect the flagged frames, use a stronger feature on the same rigid surface or increase `--radius` for a large baseline displacement. Document any unsupported interval. Avoid choosing a shorter interval to hide motion. Exit 2 indicates an invalid input or decode error. A pass covers the measured patches and frames only. Review the remaining film with the [whole-film procedure](whole-film.md).
