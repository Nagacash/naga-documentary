#!/usr/bin/env python3
"""ElevenLabs voiceover with word timings, for naga-documentary.

The API key is read from ELEVENLABS_API_KEY (set it in ~/.zshrc). It is never printed.

Usage:
  python3 eleven_tts.py SCRIPT.txt OUTDIR [--voice VOICE_ID] [--cues "phrase one,phrase two"]

Writes OUTDIR/voice_el.mp3 and OUTDIR/alignment.json, and prints the start time
(seconds) of each cue phrase, so the project JSON can use them as scene times.
Default voice: George, warm storyteller (JBFqnCBsd6RMkjVDRZzb).
"""
import argparse, base64, json, os, sys, urllib.request

DEFAULT_VOICE = "JBFqnCBsd6RMkjVDRZzb"


def synthesize(text, voice, key):
    body = json.dumps({
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75,
                           "style": 0.3, "use_speaker_boost": True},
    }).encode()
    url = (f"https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps"
           "?output_format=mp3_44100_128")
    req = urllib.request.Request(url, data=body, headers={"xi-api-key": key,
                                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)


def cue_times(alignment, phrases):
    chars = "".join(alignment["characters"])
    starts = alignment["character_start_times_seconds"]
    out = {}
    for p in phrases:
        i = chars.find(p)
        out[p] = None if i < 0 else starts[i]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("outdir")
    ap.add_argument("--voice", default=DEFAULT_VOICE)
    ap.add_argument("--cues", default="")
    a = ap.parse_args()

    key = os.environ.get("ELEVENLABS_API_KEY", "")
    if not key:
        sys.exit("ELEVENLABS_API_KEY is not set. Add it to ~/.zshrc and open a new shell.")
    text = open(a.script, encoding="utf-8").read().strip()
    os.makedirs(a.outdir, exist_ok=True)

    d = synthesize(text, a.voice, key)
    open(os.path.join(a.outdir, "voice_el.mp3"), "wb").write(base64.b64decode(d["audio_base64"]))
    json.dump(d["alignment"], open(os.path.join(a.outdir, "alignment.json"), "w"))

    phrases = [p.strip() for p in a.cues.split(",") if p.strip()]
    for p, t in cue_times(d["alignment"], phrases).items():
        print(f"{p!r}: {'not found' if t is None else f'{t:.2f}s'}")
    print("voice:", os.path.join(a.outdir, "voice_el.mp3"))


if __name__ == "__main__":
    main()
