---
name: versus-explainer
description: Make a vertical stick-figure "how A vs B people do X" explainer video (flat 2D motion graphics, voiceover, one-word captions, music, sound effects) on any topic, rendered locally with code. Use whenever the user wants a short/reel/TikTok in this style, a "poor vs rich", "amateur vs pro", "beginner vs expert" or "what most people do vs what works" video, a stick-figure explainer, or "the same video but about [another topic]", even if they don't name the format.
---

# Versus explainer

A 60-120 s vertical (1080x1920) story video: one character does the common thing and fails,
a second starts from the same place and succeeds through concrete steps. No video model, no paid API.

## Workflow
1. Get the topic. Ask only if none was given. Default: English, 90 s.
2. Read `references/story.md` and write the narration first, one line per scene. Show the user the
   script if they want to approve it; otherwise continue.
3. Read `references/spec.md`, then write `spec.json` (start from `assets/example.json`).
4. `bash scripts/setup.sh` (once per machine).
5. `python scripts/render.py spec.json --preview sheet.png`. **Look at the sheet.** Fix overlaps,
   off-screen items, empty scenes and missing-word warnings. Each still shows the END of a scene.
6. `python scripts/render.py spec.json -o video.mp4`. A 90 s video takes a few minutes. If the shell
   has a time limit, add `--budget 200` and rerun until it stops printing PARTIAL (scenes are cached).
7. Extract a few frames from the MP4 and check caption sync and layout. Deliver the MP4 and spec.json.

## Style rules (what makes it feel like the reference)
- Cream background, black outlines, grey = side A, green = side B. No other accent colours.
- Every noun the voice mentions appears on screen at the moment it is said (`"at": "word"`).
- A new picture every 2-4 s: one scene per sentence, 1-4 elements that arrive one after another.
- Numbers are huge. Labels are 1-3 words. Never put the narration sentence on screen.
- Persistent side badge, so a viewer joining midway knows whose story it is.
- Draw topic-specific objects with `shape` rather than substituting an unrelated built-in.

## Honesty
The stories are illustrations. Don't present invented earnings or outcomes as real events, and for
health, money or legal topics keep claims accurate and check figures. Suggest "illustrative example"
in the post caption when numbers are made up.

## Matching a different reference video
To copy the structure of another video, first break it down with rea-video
(https://github.com/JuneYaooo/rea-video, Apache-2.0): `rea-video decompose ref.mp4 -o out/ref`, then
look at frames yourself: without a vision model it can label flat vector art as "3D render".
Reuse structure and pacing, not the original's script, music or artwork.

## Limits
Characters are simple rigs (poses, not walk cycles). Word timing is estimated within each sentence.
The bundled voice is best in English; for other languages change `voice`/`lang` and use a font with
those glyphs (`FONT` in render.py). Captions split on spaces, so Chinese/Japanese need spaces added.
