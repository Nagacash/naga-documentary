<p align="center">
  <img src="docs/hero.jpg" alt="Generated stills: a film camera under gold light, a gold node network, film reels, and an editing desk" width="100%">
</p>

<h1 align="center">naga-documentary</h1>

<p align="center">
  A Claude Code skill for narrated documentary and explainer animation.<br>
  Give it a script and images. It picks a visual style per section, renders a card-based video, and adds a voiceover.
</p>

---

## What it does

- **Splits a script into sections** and routes each one to a style (map board, evidence board, paper press, vintage insert, explainer, cel-vector).
- **Builds a materials sheet.** Every image is marked HAVE, SUPPLY (you upload) or GENERATE, with exact file names.
- **Adds the voiceover** with ElevenLabs and uses its word timings to set scene times.
- **Generates images** with Higgsfield, only when you ask for AI-generated content.
- **Renders a 1920×1080, 30 fps MP4** from one JSON project file. It has a kinetic line-by-line text reveal, accent strings and circles, a single camera path, and an optional colour theme.

Stills come first. You check the layout on a few frames before the full render.

## Example

A 50-second test video made with this skill: a voiceover, cards with timed reveals, and AI-generated images (Higgsfield) on a dark theme with a gold accent.

[Watch the example (MP4, 960×540, 1.2 MB)](docs/example-naga-ai-content.mp4)

## Quick start

You need: **Python 3.12**, **ffmpeg**, and an **ElevenLabs API key** (for the voiceover). A **Higgsfield key** is only needed for AI-generated images.

### 1. Install the skill

```bash
git clone https://github.com/Nagacash/naga-documentary.git ~/.claude/skills/naga-documentary
```

Then start a new Claude Code session. Claude loads the skill from `SKILL.md`.

### 2. Set up the render environment (once)

```bash
SKILL=~/.claude/skills/naga-documentary
cd "$SKILL"
python3.12 -m venv .venv
.venv/bin/pip install --only-binary=:all: numpy opencv-python-headless pillow
```

### 3. Add your API keys

Put these in `~/.zshrc` (or your shell profile), then open a new terminal. Never put keys in a project file or in chat.

```bash
export ELEVENLABS_API_KEY="your-key"
export HIGGSFIELD_API_KEY="your-key"   # only if you want AI-generated images
```

### 4. Make a project folder

Create a folder for the video, for example `~/Videos/my-video/`:

```bash
SKILL=~/.claude/skills/naga-documentary
mkdir -p ~/Videos/my-video/assets
cp "$SKILL/templates/project_example.json" ~/Videos/my-video/project.json
cp "$SKILL/templates/example-assets/placeholder.jpg" ~/Videos/my-video/assets/
```

Then add:

- `script.txt`: the narration.
- `assets/`: your own images and logo. Use only images you have the rights to. The template uses `placeholder.jpg` until you replace it.
- `project.json`: edit the scenes, cards and map. Change the `"path"` entries to your own files in `assets/`.

Paths in `project.json` are relative to that file. Fonts come from the skill folder if the project has none.

### 5. Generate the voiceover

```bash
cd ~/Videos/my-video
"$SKILL/.venv/bin/python" "$SKILL/scripts/eleven_tts.py" script.txt work --cues "Start with,camera move"
```

The command prints the start time of each cue in seconds. Use those as the `t` values in `project.json`.

Set `"voice": "work/voice_el.mp3"` in `project.json` so the render uses this file.

### 6. Check the layout with stills

```bash
"$SKILL/.venv/bin/python" "$SKILL/scripts/render_cards.py" project.json --stills 2,8,17,35,47
```

Open the PNGs in `work/`. Check that text isn't clipped, cards don't overlap, and circles sit on the right words. Fix `project.json` and run this again until the stills look right.

### 7. Render the full video

```bash
"$SKILL/.venv/bin/python" "$SKILL/scripts/render_cards.py" project.json
```

This takes several minutes. The MP4 is written to the `output` path set in `project.json`. Watch the whole video before you publish it, because stills only check the layout.

### Optional: AI-generated images

Only do this if you want AI-generated content. Each image costs Higgsfield credits.

1. Write the prompts in a JSON file, keyed by file name:
   ```json
   {"hf_film_reels": "Stack of vintage film reels on black, gold rim light, no text, no logos, no people"}
   ```
2. Generate the images:
   ```bash
   "$SKILL/.venv/bin/python" "$SKILL/scripts/higgsfield_images.py" prompts.json assets
   ```
3. Use the PNGs in `project.json` as image cards.

### Asking Claude instead

You can also ask Claude directly, for example: *"Make a documentary animation from `~/Videos/my-video/script.txt`."* The skill then picks styles, writes a materials sheet and runs the steps above.

## Pipeline

| Step | What happens | Command |
|---|---|---|
| 0. Script polish | Removes AI-style wording, keeps the facts (see `references/humanizer.md`) | — |
| 1. Voice and timing | ElevenLabs voiceover, word timings, cue times | `scripts/eleven_tts.py` |
| 2. Route | Each section gets a style (see `references/style-router.md`) | — |
| 3. Materials | Shot list to HAVE / SUPPLY / GENERATE sheet | `scripts/materials_sheet.py` |
| 4. AI images (only if you want AI-generated content) | Generate the GENERATE rows with Higgsfield | `scripts/higgsfield_images.py` |
| 5. Project file | Scenes, cards, strings, circles, theme | `templates/project_example.json` |
| 6. Stills | Check the layout before rendering | `scripts/render_cards.py --stills` |
| 7. Full render | Renders in parallel, then muxes the voice | `scripts/render_cards.py` |

## Theme

Add a `theme` block to `project.json` to change the look. Every key is optional. Leaving it out gives the original cream-paper style.

```json
"theme": {
  "paper": [18, 20, 24],
  "rule": [30, 32, 38],
  "head_ink": [212, 175, 90],
  "body_ink": [232, 228, 218],
  "accent": [212, 175, 90],
  "board_dark": [8, 9, 11],
  "board_light": [46, 42, 32],
  "board_base": [8, 9, 11],
  "edge": [8, 9, 11]
}
```

An image card with `"border": 0` and a transparent PNG (for example a logo) is placed with no frame, so make the background transparent first.

## Updating

```bash
git -C ~/.claude/skills/naga-documentary pull
```

## Troubleshooting

- **`ModuleNotFoundError: No module named 'cv2'`**: you ran the script with the system Python. Use `"$SKILL/.venv/bin/python"`.
- **`ELEVENLABS_API_KEY is not set`**: add the key to your shell profile and open a new terminal.
- **`ffmpeg: command not found`**: install it (for example `brew install ffmpeg`).
- **Text clipped or cards overlapping in stills**: adjust `w`, `h` and `pos` for that card in `project.json`.

## Limits

- No photoreal people or AI video. Use a separate video tool for those.
- `board_engine.py` still has one hard-coded example timeline. New videos should use `render_cards.py`.
- The vintage, vox and cel modules are starter code. Each video needs its own scene functions.
- Stills check layout only. Watch the full MP4 before you publish it.

## Repository layout

```
SKILL.md              the skill entry point and pipeline
references/           section-to-style router, style and engine guides
scripts/              render, TTS, image generation, materials sheet, audio
templates/            example project file
fonts/                Anton and Bungee (SIL OFL 1.1)
docs/                 README images and example video
```

## Credits and licences

- **Engine code** is derived from the Kaz documentary plugin, licensed MIT. See [`LICENSE-kaz-documentary`](LICENSE-kaz-documentary) and [`NOTICE-kaz-documentary.md`](NOTICE-kaz-documentary.md).
- **Fonts:** Anton and Bungee, SIL Open Font License 1.1, from Google Fonts. Copied unmodified.
- **Voice:** ElevenLabs. Use it under your own ElevenLabs terms.
- **Images:** the hero image was generated with Higgsfield. The skill only calls Higgsfield when AI-generated content is wanted.
- **New additions** (renderer theme, image script, README and docs): MIT, see [`LICENSE`](LICENSE).

---

Designed by [Naga Codex](https://nagacodex.cloud).
