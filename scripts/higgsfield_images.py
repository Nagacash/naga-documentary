#!/usr/bin/env python3
"""Generate still images with Higgsfield for naga-documentary (GENERATE rows).

The key is read from HIGGSFIELD_API_KEY (set it in ~/.zshrc). It is never printed.
Each request costs credits, so run this only for the rows the user agreed to generate.

Usage:
  python3 higgsfield_images.py PROMPTS.json OUTDIR

PROMPTS.json maps a file name (without extension) to a prompt:
  {"hf_film_reels": "Stack of vintage film reels on black, gold rim light, no text, no logos, no people"}

Writes OUTDIR/<name>.png. Requests run in parallel, then are polled until done.
Endpoint and auth per the Higgsfield quickstart: POST api.higgsfield.ai/higgsfield-ai/soul/v2/standard,
header "Authorization: Key KEY_ID:KEY_SECRET". Output is 4:3; crop or cover-fit in the renderer.
"""
import json, os, sys, time, urllib.request, uuid

API = "https://api.higgsfield.ai"
MODEL = "/higgsfield-ai/soul/v2/standard"


def call(url, body=None, key=None):
    headers = {"Authorization": f"Key {key}"}
    data = None
    if body is not None:
        headers.update({"Content-Type": "application/json", "Idempotency-Key": str(uuid.uuid4())})
        data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    key = os.environ.get("HIGGSFIELD_API_KEY", "")
    if not key:
        sys.exit("HIGGSFIELD_API_KEY is not set. Add it to ~/.zshrc and open a new shell.")
    prompts = json.load(open(sys.argv[1], encoding="utf-8"))
    outdir = sys.argv[2]
    os.makedirs(outdir, exist_ok=True)

    pending = {}
    for name, prompt in prompts.items():
        pending[name] = call(API + MODEL, {"prompt": prompt}, key)["status_url"]
        print("submitted", name)

    while pending:
        time.sleep(4)
        for name, url in list(pending.items()):
            d = call(url, key=key)
            if d.get("status") == "completed":
                path = os.path.join(outdir, f"{name}.png")
                urllib.request.urlretrieve(d["images"][0]["url"], path)
                print("saved", path)
                del pending[name]
            elif d.get("status") in ("failed", "nsfw", "canceled"):
                print("FAILED", name, d.get("status"))
                del pending[name]


if __name__ == "__main__":
    main()
