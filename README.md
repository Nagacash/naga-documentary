<p align="center">
  <img src="docs/hero.jpg" alt="Generated stills: a film camera under gold light, a gold node network, film reels, and an editing desk" width="100%">
</p>

<h1 align="center">naga-documentary</h1>

<p align="center">
  A skill for narrated documentary and explainer animation.<br>
  Give it a script and images. It picks a visual style per section, renders a card-based video, and adds a voiceover.
</p>

---

## What it does

- **Splits a script into sections** and routes each one to a style (map board, evidence board, paper press, vintage insert, explainer, cel-vector).
- **Builds a materials sheet.** Every image is marked HAVE, SUPPLY (you upload) or GENERATE, with exact file names.
- **Adds the voiceover** with ElevenLabs and uses its word timings to set scene times.
- **Generates images** with Higgsfield when you agree to it.
- **Renders a 1920×1080, 30 fps MP4** from one JSON project file. It has a kinetic line-by-line text reveal, accent strings and circles, a single camera path, and an optional colour theme.

Stills come first. You check the layout on a few frames before the full render.

## Example

A 50-second test video made with this skill: a voiceover, cards with timed reveals, and AI-generated images (Higgsfield) on a dark theme with a gold accent.

[Watch the example (MP4, 960×540, 1.2 MB)](docs/example-naga-ai-content.mp4)

## Pipeline

| Step | What happens | Command |
|---|---|---|
| 1. Voice and timing | ElevenLabs voiceover, word timings, cue times | `scripts/eleven_tts.py` |
| 2. Route | Each section gets a style (see `references/style-router.md`) | — |
| 3. Materials | Shot list to HAVE / SUPPLY / GENERATE sheet | `scripts/materials_sheet.py` |
| 4. AI images (only if you want AI-generated content) | Generate the GENERATE rows with Higgsfield | `scripts/higgsfield_images.py` |
| 5. Project file | Scenes, cards, strings, circles, theme | `templates/project_example.json` |
| 6. Stills | Check the layout before rendering | `scripts/render_cards.py --stills` |
| 7. Full render | Renders in parallel, then muxes the voice | `scripts/render_cards.py` |

## Install as a Claude Code skill

Clone the repo into your personal skills folder:

```bash
git clone https://github.com/Nagacash/naga-documentary.git ~/.claude/skills/naga-documentary
```

Then start a new Claude Code session. The skill loads from `SKILL.md`. Ask for a documentary or explainer animation, for example "make a documentary animation from this script".

To update later:

```bash
git -C ~/.claude/skills/naga-documentary pull
```

Rendering needs the Setup steps below (Python 3.12 venv and `ffmpeg`). The skill can't run without them.

## Setup

Render dependencies need Python 3.12. OpenCV wheels are not available for 3.14 yet.

```bash
python3.12 -m venv .venv
.venv/bin/pip install --only-binary=:all: numpy opencv-python-headless pillow
```

Keys go in your shell profile, never in the project:

```bash
export ELEVENLABS_API_KEY="..."
export HIGGSFIELD_API_KEY="..."   # only if you generate AI images
```

`ffmpeg` must be on your PATH.

## Usage

```bash
# voice and cue times
.venv/bin/python scripts/eleven_tts.py SCRIPT.txt PROJECT/work --cues "Start with,camera move"

# AI-generated images, only if you want them (costs credits)
.venv/bin/python scripts/higgsfield_images.py PROMPTS.json PROJECT/work/images

# stills, then full render
.venv/bin/python scripts/render_cards.py PROJECT/project.json --stills 2,8,17,35,47
.venv/bin/python scripts/render_cards.py PROJECT/project.json
```

Paths in the project file are relative to the file.

### Theme

Add a `theme` block to the project file to change the look. Every key is optional, and leaving it out gives the original cream-paper style.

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

An image card with `"border": 0` and a transparent PNG (for example a logo) is placed with no frame, so give the background transparency first.

## Repository layout

```
SKILL.md              the skill entry point and pipeline
references/           section-to-style router, style and engine guides
scripts/              render, TTS, image generation, materials sheet, audio
templates/            example project file
fonts/                Anton and Bungee (SIL OFL 1.1)
docs/                 README images
```

## Limits

- No photoreal people or AI video. Use a separate video tool for those.
- `board_engine.py` still has one hard-coded example timeline. New videos should use `render_cards.py`.
- The vintage, vox and cel modules are starter code. Each video needs its own scene functions.
- Stills check layout only. Watch the full MP4 before you publish it.

## Credits and licences

- **Engine code** is derived from the Kaz documentary plugin, licensed MIT. See [`LICENSE-kaz-documentary`](LICENSE-kaz-documentary) and [`NOTICE-kaz-documentary.md`](NOTICE-kaz-documentary.md).
- **Fonts:** Anton and Bungee, SIL Open Font License 1.1, from Google Fonts. Copied unmodified.
- **Voice:** ElevenLabs. Use it under your own ElevenLabs terms.
- **Images:** the hero image was generated with Higgsfield. The skill only calls Higgsfield when AI-generated content is wanted.
- **New additions** (renderer theme, image script, README and docs): MIT, see [`LICENSE`](LICENSE).

---

Designed by [Naga Codex](https://nagacodex.cloud).
