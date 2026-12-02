---
name: naga-documentary
description: One skill for narrated documentary and explainer animation that mixes styles per scene. Takes a script (or a voiceover) plus images and a logo, decides per section between map board, satellite, evidence board, paper press, vintage silent-film inserts, Vox-style 2D explainer and cel-vector biography, then renders a JSON-driven card video with a kinetic line-by-line text reveal, red strings and circles, scene camera moves, and the voiceover. Use when the user says "documentary animation", "evidence board", "vintage documentary", "Vox style", "map animation", "satellite animation", "animated explainer from this script", or "make it like the viral documentary plugin".
---

# Naga Documentary

One entry point. The user gives a script and assets. This skill chooses styles per section, builds a materials list, renders a sample, then the full video. Detail lives in `references/`. Engines live in `scripts/`. A worked project lives in `templates/project_example.json`.

## What the user gets

- A section plan: each part of the script, its style, and the reason.
- A materials sheet: every image needed, marked HAVE, SUPPLY (user uploads) or GENERATE, with exact file names.
- Voiceover (ElevenLabs, with word timings) or a voice file the user supplies.
- A 1920x1080, 30 fps MP4 with the voice, plus stills to review first.

## Hard rules

- **Real people and archive photos come from the user.** Never download them. Public-domain sources (Wikimedia Commons, Library of Congress, NASA Earth Observatory, USGS) are fine. Check and log each licence in the project's `NOTICE.md`.
- **Logos and brand marks** are used only when the user supplies them. Never recreate a real outlet's masthead.
- **Violence stays non-graphic.** Flash, smoke, an intertitle. No blood or wounds.
- **Red is for meaning only** (circles, strings, stamps, key labels). One accent colour.
- **Stills before full render, every time.**
- **Attribution.** The bundled Kaz engines are MIT. Keep `LICENSE-kaz-documentary` and `NOTICE-kaz-documentary.md` with them. Fonts are OFL. Record each font's licence in `NOTICE.md`.
- **Keys stay out of chat.** The ElevenLabs key lives in `~/.zshrc` as `ELEVENLABS_API_KEY`, and the Higgsfield key as `HIGGSFIELD_API_KEY`. Never print them. If a user pastes a key into chat, tell them to rotate it.
- **AI images are opt-in.** Use Higgsfield only when the user asks for AI-generated content. Each request costs credits, so confirm the prompts and count first.

## Setup (once per machine)

Render dependencies live in a venv on the external drive. Python 3.12 is needed (OpenCV wheels are not available for 3.14 yet). Use wheels only, or pip will try to compile OpenCV.

```bash
cd /Volumes/PortableSSD/CODING/naga-animations
/opt/homebrew/bin/python3.12 -m venv .venv-naga-doc
.venv-naga-doc/bin/pip install --only-binary=:all: numpy opencv-python-headless pillow
```

Run every script with `.venv-naga-doc/bin/python`. Do not rely on the system `python3`, which has no cv2.

## Pipeline

1. **Intake.** Ask only for what's missing: script, voice (ElevenLabs voice ID, or a file), image folder, logo file, website copy if the video promotes a site. Default to 16:9, 1080p, 30 fps and say so.
2. **Script polish (humanizer).** Before voiceover, run the script through `references/humanizer.md`. It removes AI-style wording (puffery, "nicht nur X, sondern Y", source-less "Experten" claims, closing summary lines) and keeps every fact, name and date. Show the user the changed lines when the script is in German or English prose they wrote themselves.
3. **Voice and timing.**
   ```bash
   python3 scripts/eleven_tts.py SCRIPT.txt PROJECT/work --cues "Start with,camera move,Credit packs"
   ```
   The cue times print as seconds. Use them as scene `t` values. Without an ElevenLabs key, use faster-whisper for word timestamps, or `scripts/align_timing.py` on the script, and say timing was estimated.
3. **Section and route.** Split the script into sections of 15–60 s on topic changes. Route each with `references/style-router.md`. Show the plan as a short table.
4. **Materials.** Write the shot list as JSON (schema in `scripts/materials_sheet.py`) and run:
   ```bash
   python3 scripts/materials_sheet.py shots.json PROJECT/assets -o materials.md
   ```
   Show the SUPPLY rows first, with exact file names. GENERATE rows go to step 4a only if the user wants AI-generated images. Otherwise ask the user to supply them.
   4a. **Generate images (only if the user wants AI-generated content).** Skip this step otherwise and use SUPPLY images or stock the user provides. If the user does want it, put the agreed prompts in a JSON file, keyed by file name, then run:
   ```bash
   .venv-naga-doc/bin/python scripts/higgsfield_images.py PROMPTS.json PROJECT/work/images
   ```
   Output is 4:3 PNG (about 1536×1152). Prompts should say "no text, no logos, no people" unless the user wants people. Look at each image before using it. The first test prompt that worked: "Cinematic dark film studio at night, a single warm gold spotlight on a vintage film camera on a black table, volumetric haze, deep teal shadows, premium moody look, no text, no logos, no people".
5. **Project file.** Copy `templates/project_example.json` into the project and edit it. It holds:
   - `scenes`: one entry per section, with `t` (start time, from step 2), `pos` (world position) and `zoom`.
   - `cards`: `paper` notes (first line in the heavy display font, the rest in the body font), `image` cards (photos, logo) and `stamp`s. Each has `t0` (appears) and optional `t1` (fades out).
   - `strings` and `circles`: accent-coloured lines and hand-drawn circles, timed the same way.
   - `theme` (optional): colours for the board. Keys: `paper`, `rule`, `head_ink`, `body_ink`, `accent`, `board_dark`, `board_light`, `board_base`, `edge`, all `[R, G, B]`. Leave it out for the original cream-paper look. `test-naga-ai-content/work/project_site.json` shows a dark look with a gold accent. Use the logo's own colour as the accent.
   - `map`, `fonts`, `voice`, `output`, `work`.
   Paths are relative to the project file. Image cards can point at a logo or photo.
   - **Photo frames.** An image card with `"border": 0` and a PNG that has transparency (a logo cut-out) is placed with no frame. Make the black or white background of a logo transparent first, or it shows as a box on a dark board. Any other image gets a paper-coloured frame, which follows `theme.paper`.
6. **Stills check (required).**
   ```bash
   python3 scripts/render_cards.py PROJECT/project.json --stills 2,8,17,35,47
   ```
   Tile the PNGs and look at them. Check text is not clipped, cards don't overlap, the circles land on their words, and cards are inside the frame. Fix the JSON and re-run stills.
7. **Full render** (background; it takes several minutes):
   ```bash
   python3 scripts/render_cards.py PROJECT/project.json
   ```
   The renderer splits frames across CPU cores, concatenates them, and muxes the voice. Keep the project folder on the external drive if the user asks.
8. **Vintage, vox and cel sections.** Board styles are done by `render_cards.py`. For vintage inserts use `scripts/vintage_engine.py` (set `T0`/`T1`, redraw the scenes), then splice with `scripts/splice.sh`. For vox or cel sections start from `scripts/cartoon_kit.py` or `scripts/cel_kit.py`. They are starter kits, so draw the scene functions for the video.
9. **Sound (optional).** Write a cue JSON for whooshes and stamps, then `scripts/sound_bed.py` and `scripts/mix_and_mux.sh` (ducks the bed, −14 LUFS).
10. **QC and deliver.** Check frames at each style change and each circle. Send the MP4 with a short description and note any estimated timing.

## Motion and type

- **Reveal:** headline lines rise out of clipped bands, one after another. About 0.5 s per line, 80 ms apart, ease-out. This follows the `kinetic-typography` skill (installed globally): mask reveal, 60–100 ms line stagger, 400–600 ms per fragment. Avoid per-character splits on long copy.
- **Fonts:** a condensed display face for headings (Anton) and a chunky display face for body text (Bungee). Both are OFL, shipped in `fonts/`. Swap them in the project file's `fonts` block.
- **Camera:** one continuous move between scenes. Hold 0.9 s on a target, ease to the next. No hard cuts.

## Rules for switching styles

- One style per section. Change only at section boundaries, with an iris wipe or dip-to-black (8–12 frames).
- Inside a section, keep one continuous camera.
- No image and an action beat: `vintage_2d`. No image and an idea: `vox_explainer`. Do not fill with generic stock.

## Limits

- No photoreal people or AI video here. Use the AI video route in `naga-films`.
- The board engine (`board_engine.py`) is the shared drawing core. The project file changes the layout and the theme, not the engine. Its own `render` function still has the Sarajevo timeline hard-coded. Use `render_cards.py` for new videos.
- The vintage, vox and cel kits are starter code, not working styles. Expect to write the scene functions for each video.
- Stills show layout only. Watch the full MP4 before you call it done.
- The Infographics by Kaz kit is not bundled. It sits in `Plugins and Prompt/Infographics by Kaz.zip` for flat-vector infographic sections.
