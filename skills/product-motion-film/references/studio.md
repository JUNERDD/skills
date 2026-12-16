# Local frame-by-frame production toolkit

Use this toolkit for programmable shots, precise UI choreography, and multilingual recompositing. Keep an existing project or a better-suited workflow where appropriate and finish with the [technical review](audit.md). The toolkit contains rendering and review logic with **no prebuilt film**. Choose the concept first and write original scenes.

## Set up a project

Use Node.js 20+, Chrome or Chromium, FFmpeg with libx264, and ffprobe. Set `SKILL` to the absolute path of this skill's root directory. Work in a fresh directory with pinned dependencies and leave the product repository intact. A compatible local dependency copy can be reused. The renderer reads only project files and intercepts browser requests locally without a web server.

```sh
mkdir film-work && cp -R "$SKILL/assets/studio/." film-work/
cd film-work
npm ci --ignore-scripts --no-audit --no-fund
# For a nonstandard browser location, set CHROME to the executable's absolute path.
```

Create the two files below. Keep external assets inside the project, load them by relative path, and wait for decoding. Avoid symlinks tied to absolute paths on the original machine.

### film.json

The data illustrates fields only. Replace the frame size, events, and lines with the project's own. Use zero-based integer frames. Intervals include the start and exclude the end.

```json
{
  "stage": [1080, 1920], "fps": 30, "frames": 240,
  "mix": "mix.wav", "mode": "en", "languages": ["en", "en-GB"],
  "events": {"contact": 67, "result": 89},
  "chapters": [[0, "Setup"], [67, "Contact"], [89, "Result"]],
  "cues": [{"in": 89, "out": 165, "en": "Color matched", "en-GB": "Colour matched", "dark": false}],
  "titles": {"margin": 285, "size": 48, "secondary": 39, "sweep": false},
  "shutter": 0.36
}
```

- `stage` sets the design canvas and default output size. Compose landscape and portrait cuts separately. Use even pixel dimensions and integer fps. Match mix and picture durations. Use `--silent` to omit audio without a mix. Events, chapters, and captions are optional. Chapters start at zero and increase strictly.
- `mode` defaults to `clean`. For one language, use its cue key directly. The sample offers two English locales for separate exports. For bilingual delivery, use `dual` and set `languages` to the actual primary and secondary language keys in order, such as `["en","zh"]`. Provide matching text for both keys in every cue. Keep one semantic group per line. Overwide lines raise an error. Mark dark backgrounds with `dark`. Split cues and adjust color if the background changes mid-line. If the brand image already contains a line, add `"omit":["en"]` to that cue to suppress its burn-in only. Standalone subtitles retain the line. Adapt punctuation cleanup and typography in `titles.js` to the brief.
- `titles` accepts a `font` stack, primary `size`, `secondary` size, `margin` in pixels from the bottom edge to the lower line's center, and `maxWidth` as a width fraction. Set `light` and `dark` to pairs of colors. Use `sweep` to toggle emphasis within glyphs. See the color settings below. Single-language captions use the primary size and lower-line position and color. Adjust to brand and platform safe areas.

### Type by role

Select each role from [the product and shot evidence](brand.md). Bundle licensed files with the project and include the license. The renderer loads local faces before setup and measurement, including proofs and caption-only rebuilds. Replace the aliases, files, weights and text in this example with real project evidence.

```js
film.fonts = [
  {family: 'Product', file: 'fonts/Product-VF.ttf', weight: '100 900'},
  {family: 'Story', file: 'fonts/Story-Italic.woff2', style: 'italic', weight: '400'}
]
film.type = {
  interface: {family: 'Product', weight: 450, tracking: 0, sample: 'Filter by date'},
  narrative: {family: 'Story', weight: 400, style: 'italic', tracking: -.02, sample: 'The first sign of spring.'},
  caption: {family: 'Product', weight: 510, tracking: -.01}
}
```

- Each file needs a simple local alias, relative path and its real style and weight range. A fixed cut accepts one weight. The renderer checks those declared ranges. Verify the actual files and their axes independently. A role uses a numeric weight, style, tracking in em and a representative sample. Supply a sample in the actual script, including punctuation. Bundle matching companion fonts for additional scripts with the same requested weight and style, then supply their aliases in the role's `fallback` array.
- `caption` and `secondary` configure the burned-in lines. The primary role serves both when no secondary role is defined. All active caption strings are included in the check. Assign the role appropriate to a single-language export when changing scripts. The legacy `titles.font` and `titles.secondaryFont` CSS stacks remain available for platform-specific projects without role declarations. These stacks have no bundled-role check.
- Other names are project-defined. Apply them explicitly to the scene. For a simple single-family run, set `g.font` using the role's style, weight, pixel size and family, then set `g.letterSpacing` to `role.tracking * size + 'px'` for measuring and drawing. Canvas typography can differ from DOM text and can change at optical sizes. Use a real mark asset for custom lettering.
- Inspect `type-report.json`. Chromium reports actual font names and glyph counts in equivalent DOM samples. A missing file, undeclared weight or unexpected system fallback stops the render. Only use `allowSystemFallback: true` on a role when the platform face is a deliberate choice. Record the platform and inspect that part of the report. Probe results cannot certify every glyph drawn by a custom scene. Check the exported line at delivery scale.

### Product colors

Supply measured colors in opaque sRGB hex. The following variable names stand for the current project's samples. Set them in the project that generates `film.json`. When writing JSON by hand, replace each variable with its quoted hex value.

```js
film.brand = {accent: productAccent, onDark: darkThemeLink, onLight: lightThemeLink}
film.titles = {...film.titles, sweep: true, darkSurface: darkBackdrop, lightSurface: paleBackdrop}
```

Only `brand.accent` is needed for a single-color product. A cue's `sweepColor` has priority, followed by the matching `brand.onDark` or `brand.onLight`, then `brand.accent`. Legacy `titles.nightAccent` and `titles.accent` apply only in projects without a `brand` field. Set `brand` to `{}` and remove any cue-specific overrides for a neutral treatment. Without a selected accent, the sweep stays off. A cue may set `sweep: false` or its own `surface`. Avoid legacy accent settings when adapting a project. Pass an explicit accent to `ink` for in-product text only when consistent with the actual interface.

`captionColors(film, cue, index)` in `palette.js` estimates the contrast through the whole gradient, shifting toward white on dark surfaces or black on bright ones as needed. Index 1 is the lower or single line. Use `titles.minContrast` for the design target, initially 4.5. `titles.sweepWidth` limits the half-width of the moving region. If no surface is given, the estimate assumes #202020 or #f8f8f8. Supply the least favorable real surface and inspect the [result in motion](sound.md). Where no legible variant exists, change the composition, text polarity or backing.

### scene.js

Start with a blank composition. Implement `export async function setup(film,width)` and return the methods below. Use only time and loaded data so random access agrees with sequential rendering. Avoid system time, random numbers, asynchronous load order, and dependency on a previous frame. The example demonstrates the interface. Write original action and layout in `draw`.

```js
import {path, group} from './motion.js'
export async function setup(film,width) {
  const [W,H] = film.stage
  const at = film.events.contact / film.fps
  const travel = path([[0,0],[at*.8,.38],[at,1]])
  return {
    draw(g,s,t) {
      // Coordinate check only. Repaint every pixel.
      // s is the subframe time in seconds and t is the center time in seconds.
      g.fillStyle='#f3f3f3'
      g.fillRect(0,0,W,H)
      group(g,W*(.2+.6*travel(s)),H/2,1,1,()=>{
        g.fillStyle=t<at?'#525252':'#116344'
        g.fillRect(-24,-24,48,48)
      })
    },
    sharp(g,t) { /* Optionally draw the pointer and sharp foreground once after sampling. */ },
    samples(t,n) { return Math.abs(t-at)<.25 ? n : 1 }
  }
}
```

- `g` is a Canvas 2D context scaled uniformly to the stage. The renderer stops on browser console errors, including shader compilation failures that can otherwise silently omit a layer. For real geometry and lighting, import `three` and `three/addons/...` and composite `renderer.domElement`. For captured UI slices, first call `await img.decode()`. Explicitly load bundled fonts. A synchronous `draw` must cover every pixel. At cuts, use center time to choose the scene so the shutter cannot blend in the previous shot.
- `motion.js` provides `path([[seconds,value,optionalSlope],...])`, `group(g,x,y,scale,alpha,draw)`, `box(g,x,y,w,h,r,fill)`, `ease(t,a,b)`, and `phase(t,a,b)`. Optional `damp(u)`, `press(t,hit)`, `reveal(elapsedSeconds)`, and `focus(elapsedSeconds)` support local damping, presses, rapid expansion, and focusing. Set fresh control points for each film.
- For a multi-axis camera or container, create `poseTrack([[arrive,depart,...values],...])` once and sample it at shutter time. A positive span holds every channel exactly. Keep children on their own clocks. See [Stable windows and cards](holds.md) for a working example and decoded-frame checks.
- `roll(g,from,to,u,x,y,pitch,width)` animates one cell. Set the font before calling `ink(g,text,maxWidth,locale,granularity)`. Call the resulting drawing function with `(g,x,y,progress,baseColor,accentColor)` to get the insertion position. Use it for a single left-to-right line. Pass `null` for the accent to disable emphasis. Choose `word` for joined scripts. Prefer native rendering for bidirectional, vertical, and complex text.
- `shutter` sets the sampling width in frames. Disable multisampling with `--samples 1`. Increase sampling selectively for fast motion. Watch for ghosting in slower shots. Project pages can access only resources within the copied project directory.

## Render and verify

Run from the project root. Frame numbers match the example. Use a fresh directory each time. Test small previews before delivering at target resolution. Supply a full-length mix for sound films or generate one with `mix.py` following [Assemble stems from action frames](sound.md).

```sh
node render.mjs proof --width 540 --proof 0,66,67,68,89,120,239
node render.mjs cut --range 36:150 --width 540 --samples 1
node render.mjs master --samples 4
node render.mjs translated --reuse master/clean.mp4 --mode en-GB
node playback.mjs master/film.mp4 replay
python3 "$SKILL/scripts/check_captions.py" master/clean.mp4 master/film.mp4 master/caption-map.json --out ink.json
python3 "$SKILL/scripts/audit.py" master/film.mp4 --fps 30 --frames 240 --size 1080x1920 --out check
```

`--proof` needs no audio. A range export trims the mix to the same frames and rebases captions to local time. For caption-only changes, point `--reuse` at the clean version of the identical edit to reuse its audio. Verify frame count, dimensions, timing, and scenes first. Clean mode writes `clean.mp4`. Burned-in versions also include `film.mp4`, `film.srt` and `caption-map.json`. Keep that map with the exact export. It describes sampled stroke interiors, so font, size, position, language and timing changes require a new map. Open `review.html` beside the MP4 files for local frame stepping, caption toggling, and chapter loops. Browser seeking is approximate. Confirm exact frames against the original file.

For a silent, caption-free film, use the following commands. For silent captions, keep `--silent` and select the target language mode.

```sh
node render.mjs loop --mode clean --silent
node playback.mjs loop/clean.mp4 replay-loop
python3 "$SKILL/scripts/audit.py" loop/clean.mp4 --silent --bottom 0 --out check-loop
```

`playback.mjs` plays the entire MP4 at 1×. It streams byte ranges to a headless browser over a temporary, random loopback URL. Only the requested file is served. System output is muted. The browser samples the decoded audio signal without recording the desktop. The output includes `playback.json`, an overview and a contact sheet per ten seconds. Callback counts may differ from decoded frame counts. Check load and retest drops before diagnosing file damage. Listen to the actual mix separately. See [full-film comparisons](audit.md) to compare different runtimes.

Include scene source, lockfile, authorized assets, reproducible stems, and exact commands in the project handoff. Exclude `node_modules`, caches, credentials, and unauthorized reference films. Extract to a separate location and rerender representative frames. Resolve missing fonts, close-up aliasing, caption clipping, and style drift before delivery.
