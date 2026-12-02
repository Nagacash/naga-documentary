# Style router

Pick one style per section (15–60 s). Read the section's text, then match the first row that fits. Give the reason in one line.

| Section content | Style | Engine | Why this one |
|---|---|---|---|
| Events across places, routes, movement, borders | `map_board` | `board_engine.py`, Map Board surface | Pins, strings and a route show where things happened |
| Place-level reveal, "from space", geography, terrain, a city's layout | `satellite` | `board_engine.py`, satellite image as the surface | Real imagery reads as authentic; zoom from orbit to street |
| People, relationships, who knew whom, conspiracies, crime | `evidence_board` | `board_engine.py`, Chalk Case Board or Scrapbook Dossier | Connections are the story |
| News, politics, a treaty, a decree, a headline | `paper_press` | `board_engine.py`, Paper Press | The document is the evidence |
| Dramatic action with no photo (attack, chase, turning point) | `vintage_2d` | `vintage_engine.py` | Silent-film look covers missing footage; keep non-graphic |
| Complex idea, system, cause and effect, "why", statistics | `vox_explainer` | `cartoon_kit.py` (draw scene functions) | Flat 2D motion graphics make abstract ideas simple |
| Life story, a person's childhood to present, backstory | `cel_biography` | `cel_kit.py` (draw scene functions) | Cut-out character drama with chapter cards |
| Modern turn, numbers today, the "now" | `closing_digital` | `board_engine.py`, Digital Coda | Counters and particles mark the present |

## Tie-breaks

1. Real photos exist for most beats → `evidence_board` or `paper_press`.
2. Map and movement dominate → `map_board`. Use `satellite` only if the user supplies imagery or the place needs its real look.
3. No image at all and the beat is an action → `vintage_2d`. No image and the beat is an idea → `vox_explainer`.
4. Two styles fit equally → pick the one the user's references use. If none, prefer the one with fewer assets to supply.

## Switching

- Change style only at section boundaries.
- Map → satellite: iris wipe on a shared place name.
- Board → vintage: iris in and out, as in the Sarajevo example.
- Any style → vox or cel: dip-to-black, then a chapter card.

## Overrides

The user can name a style for a section. Follow it, then note in the plan that it was a user choice.
