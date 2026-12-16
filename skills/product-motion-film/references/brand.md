# Brand, typography and the subject of the shot

## Read the product before designing the frame

Use working screens, design tokens, source styles, a brand guide, packaging and first-party communications. Record the strongest evidence for the primary typeface, weights, tracking, casing, numerals, symbols, colors, dark and light variants. Distinguish the product's native platform typography from a marketing site's visual language. A fallback in a CSS stack is one possible match. Check the rendered face before calling it the actual face.

For an open commission, design one short typographic study internally. Place the same line in its final composition in two plausible treatments. Compare character, legibility, line fit and motion at normal speed. Honor a user's approved frame or earlier treatment for that role. Treat feedback about one scene as local unless the same cause affects other scenes.

## Assign each role independently

| Role | Primary evidence | Test |
| --- | --- | --- |
| Product name or wordmark | Approved vector artwork or brand lettering | Keep outline, clear space, proportions and contrast. Do not retype a custom mark. |
| Interface, controls and values | Actual screen at its operating scale | Match label width, weights, spacing, active state, icon baseline, numerals, line breaks, caret and selection. |
| Document, packaging or user content | What the person actually makes in this product | Keep an author's type or the correct editor view and any constraints on native formatting. |
| Narrative title or dramatic quote | Subject, voice, image, motion direction and the product's character | A deliberate companion face may fit this moment better. Test a change of rhythm or emphasis. Return to the product's own language on contact with the interface. |
| Explanatory type and captions | Brand typography plus reading conditions | Prefer a legible compatible cut, script-specific support, appropriate weight and comfortable tracking. Keep hierarchy consistent across playback sizes. |

A line of writing can retain the author's voice through a change of type when it moves from an editor into the world it describes. A tracking display might express performance through stable digits and changing units in one family. A physical product might need only its engraving. Match rhythm, proportions, stroke contrast and the movement of the subject. A single face or a deliberate pairing can both work. Choose from the shot and the brand.

## Bind emphasis to this product

- Take the hue from real controls, a signature material or an approved brand palette. Use the accent in the right places. Keep warning, success and selection colors tied to their actual states. A photo, sky or illustration can have its own palette.
- Derive caption highlights separately for dark and light surfaces. Use [the color and typography controls](studio.md) for the optional toolkit. When no defensible accent is available, use neutral readable type with no colored sweep.
- Test whether a highlight improves reading. A bright object, a strongly accented word, a cursor and a transition firing at once create several places to look. Simplify the less important elements. Keep colors inside the glyph shapes where the shot calls for restraint.
- Run a substitution check. Try an unrelated hue in the product token and verify that caption emphasis changes with it, that assets and real UI semantics remain intact, and that no old blue, glow, gradient or shadow leaks across films. Then restore the chosen product values.

## Make the render reproducible

Use local fonts permitted for the job. Record exact sources, license, file names, locale, weights, italic faces and substitutions. Match x-height, shape, counters, line metrics, punctuation and coverage when substituting. Avoid synthetic bold or slant where a real cut exists. Preserve any distribution restrictions.

Load before measuring or drawing. Probe the actual rendered faces for implicit system fallbacks. Mixed scripts can select another family even when the requested file loads. Check representative strings in every script including quotes, brackets, symbols, menu ellipses and numerals. Compare a clean-machine render and a caption-only rebuild. Inspect actual animated frames and the small viewing size. A successfully loaded font file cannot guarantee its glyphs were used for every run. Recheck clipping, text contrast and baseline placement after the type changes. If the lettering changes while a sentence stays on screen, use the [handoff checks](motion.md) and review the exposed word edges frame by frame.

## Evaluate a local style question

Revisit the exact frame, plus the entrance and exit in motion. Hold the wording, size, timing, camera and surrounding artwork constant when comparing faces. Ask which letterforms respond to the subject, whether the essential words remain readable, whether the text belongs to the interface or the story, and what the change does to the cut. Explain the strongest specific reason. Apply the preference to the affected role, preserve intentional contrasts elsewhere and check the full film again if the shared type system changes.
