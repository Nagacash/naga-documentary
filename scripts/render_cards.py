#!/usr/bin/env python3
"""JSON-driven card renderer for naga-documentary.

Paper notes, image cards and stamps on a world-map board, one continuous camera
through scenes, a line-by-line kinetic text reveal, red strings and circles,
fades, and the voiceover mux. Everything about a video lives in its project JSON
(see templates/project_template.json). The drawing helpers come from board_engine.py.

Usage:
  python3 render_cards.py PROJECT.json                  # full render
  python3 render_cards.py PROJECT.json --stills 2,8,17  # PNG check frames only

Paths in the project file are relative to the project file.
"""
import argparse, json, math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board_engine as be  # noqa: E402

REVEAL_DUR = 0.5       # seconds per line (kinetic-typography: 400-600 ms, ease-out)
REVEAL_STAGGER = 0.08  # seconds between lines (60-100 ms)
EXTRA_ROWS = 400       # padding under each text layer so the slide stays inside the layer
FADE_OUT = 0.4

STATE = {}  # built once per process by build_state()

# Look of the board. Defaults are the original cream-paper look; a project's "theme"
# block overrides any of these (see templates/project_site.json for the dark site theme).
THEME = {
    "paper": (228, 218, 196),     # card fill (RGB)
    "rule": (205, 196, 176),      # ruled lines on the card
    "head_ink": (24, 20, 18),     # first line of a card
    "body_ink": (40, 36, 32),     # other lines
    "accent": (208, 49, 45),      # strings, circles, stamps (red by default)
    "board_dark": (40, 38, 20),   # map tint, dark end
    "board_light": (150, 150, 112),  # map tint, light end
    "board_base": (42, 40, 22),   # fill behind the map
    "edge": (38, 38, 24),         # colour outside the board (BGR order used by warpAffine)
}


# ---------- cards ----------
def paper_parts(lines, wworld, hworld, head_font, body_font):
    """Paper note split into a base (shadow, paper, rules) and one text layer per line."""
    R = be.R
    pw, ph = int(wworld * R), int(hworld * R)
    pad = int(50 * R)
    W_f, H_f = pw + 2 * pad, ph + 2 * pad
    c = Image.new("RGBA", (W_f, H_f), (0, 0, 0, 0))
    sh = Image.new("L", c.size, 0)
    ImageDraw.Draw(sh).rectangle([pad, pad + 16 * R, pad + pw, pad + ph + 16 * R], fill=130)
    c.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(14 * R)))
    p = Image.new("RGBA", (pw, ph), tuple(THEME["paper"]) + (255,))
    d = ImageDraw.Draw(p)
    for i in range(0, ph, int(26 * R)):
        d.line([(0, i), (pw, i)], fill=tuple(THEME["rule"]), width=2)
    c.alpha_composite(p, (pad, pad))
    base = np.array(c)[..., [2, 1, 0, 3]].copy()  # BGRA

    layers, y = [], 40 * R
    for k, (txt, sz) in enumerate(lines):
        lay = Image.new("RGBA", (W_f, H_f + EXTRA_ROWS), (0, 0, 0, 0))
        f = be.font(head_font if k == 0 else body_font, sz * R)
        ink = THEME["head_ink"] if k == 0 else THEME["body_ink"]
        ImageDraw.Draw(lay).text((pad + 36 * R, pad + y), txt, font=f, fill=tuple(ink) + (255,))
        band = (int(pad + y - 0.1 * sz * R), int(pad + y + sz * R * 1.7))
        layers.append((np.array(lay)[..., [2, 1, 0, 3]].copy(), band))
        y += sz * R * 1.7
    return base, layers


def composite_reveal(base, layers, t, t0):
    """Mask reveal: each line rises out of its own clipped band, one after another."""
    out = base.astype(np.float32).copy()
    for k, (lay, (y0, y1)) in enumerate(layers):
        p = be.ease(be.clamp((t - t0 - k * REVEAL_STAGGER) / REVEAL_DUR))
        if p <= 0:
            continue
        dy = int(round((1 - p) * (y1 - y0)))
        src = lay[y0 + dy:y1 + dy].astype(np.float32)
        a = src[..., 3:4] / 255
        out[y0:y1, :, :3] = out[y0:y1, :, :3] * (1 - a) + src[..., :3] * a
    return np.clip(out, 0, 255).astype(np.uint8)


def make_card(spec, head_font, body_font):
    kind = spec.get("type", "paper")
    if kind == "paper":
        base, layers = paper_parts([tuple(l) for l in spec["lines"]], spec["w"], spec["h"],
                                   head_font, body_font)
        final = composite_reveal(base, layers, 1e9, 0)
        return dict(img=final, base=base, layers=layers)
    if kind == "image":
        return dict(img=be.make_card(spec["path"], spec["w"], border=spec.get("border", 14)))
    if kind == "stamp":
        return dict(img=be.make_stamp(spec["text"]))
    raise ValueError(f"unknown card type {kind!r}")


def camera_keys(scenes, dur):
    """Hold on each scene, then ease to the next. Keys are (t, x, y, zoom, rot)."""
    keys = []
    for i, s in enumerate(scenes):
        x, y = s["pos"]
        z = s.get("zoom", 1.35)
        keys.append((s["t"] + 0.9, x, y, z, 0))
        nxt = scenes[i + 1]["t"] if i + 1 < len(scenes) else dur
        keys.append((nxt - 0.5, x, y, z, 0))
    x0, y0 = scenes[0]["pos"]
    xe, ye = scenes[-1]["pos"]
    keys = sorted(keys)
    return [(0.0, x0, y0, scenes[0].get("zoom", 1.0), 0)] + keys + [(dur, xe, ye, scenes[-1].get("zoom", 1.0), 0)]


# ---------- per-process state ----------
def _font_path(base_dir, rel):
    """Project-relative font path; falls back to the fonts bundled with this skill."""
    p = os.path.join(base_dir, rel)
    if os.path.exists(p):
        return p
    bundled = os.path.join(HERE, "..", "fonts", os.path.basename(rel))
    if os.path.exists(bundled):
        return os.path.abspath(bundled)
    sys.exit(f"font not found: {rel} (looked in the project and in the skill's fonts/)")


def build_state(proj, base_dir):
    if STATE.get("ready"):
        return
    be.MONO = _font_path(base_dir, proj["fonts"]["body"])
    be.SERIF = _font_path(base_dir, proj["fonts"]["head"])  # stamps use the head face
    head_font, body_font = be.SERIF, be.MONO

    THEME.update({k: tuple(v) for k, v in proj.get("theme", {}).items()})
    be.RED = THEME["accent"]  # strings, circles and stamps in board_engine read this
    if "paper" in proj.get("theme", {}):
        be.CARD_PAPER = THEME["paper"]  # frame behind photo cards follows the theme

    W, H = proj.get("size", [1920, 1080])
    world = proj.get("world", [6000, 5000])
    be.WW, be.WH = world

    # map board background
    m_cfg = proj["map"]
    bg = np.zeros((world[1], world[0], 3), np.float32) + np.array(THEME["board_base"], np.float32)
    m = cv2.imread(os.path.join(base_dir, m_cfg["path"]), cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
    mw, mh = m_cfg["size"]
    m = cv2.resize(m, (mw, mh), interpolation=cv2.INTER_AREA)
    dark, light = np.array(THEME["board_dark"]), np.array(THEME["board_light"])
    tint = dark + (light - dark) * m[..., None]
    x0, y0 = m_cfg["at"]
    bg[y0:y0 + mh, x0:x0 + mw] = bg[y0:y0 + mh, x0:x0 + mw] * 0.35 + tint * 0.65
    STATE["bg"] = np.clip(bg, 0, 255).astype(np.uint8)

    STATE["cards"] = []
    for spec in proj["cards"]:
        spec = dict(spec)
        if "path" in spec:
            spec["path"] = os.path.join(base_dir, spec["path"])
        built = make_card(spec, head_font, body_font)
        built.update(c=tuple(spec.get("pos", [0, 0])), rot=spec.get("rot", 0),
                     t0=spec["t0"], t1=spec.get("t1"))
        STATE["cards"].append(built)

    STATE["lines"] = [(tuple(s["a"]), tuple(s["b"]), s["t0"], s.get("dur", 0.6), "string",
                       s.get("t1")) for s in proj.get("strings", [])]
    STATE["ells"] = [(tuple(e["c"]), e["rx"], e["ry"], e["t0"], e.get("dur", 0.5), e.get("t1"))
                     for e in proj.get("circles", [])]
    be.K = camera_keys(proj["scenes"], proj["duration"])
    STATE["fps"] = proj.get("fps", 30)
    STATE["size"] = (W, H)
    STATE["dur"] = proj["duration"]
    STATE["ready"] = True


def overlays(img, t, C):
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    d = ImageDraw.Draw(pil, "RGBA")
    z = C[2]
    red = be.RED  # the theme accent
    for A_, B_, t0, du, _kind, t_end in STATE["lines"]:
        if t < t0 or (t_end and t > t_end):
            continue
        u = be.ease((t - t0) / du)
        a = be.to_screen(A_, C)
        b0 = be.to_screen(B_, C)
        d.line([a, (a[0] + (b0[0] - a[0]) * u, a[1] + (b0[1] - a[1]) * u)],
               fill=red + (230,), width=max(2, int(4 * z)))
    for c, rx, ry, t0, du, t_end in STATE["ells"]:
        if t < t0 or (t_end and t > t_end):
            continue
        pts = be.wobble_ellipse(c, rx, ry, be.clamp((t - t0) / du), C, seed=int(t0))
        d.line([tuple(p) for p in pts], fill=red + (240,), width=max(3, int(5 * z)), joint="curve")
    return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)


def render_frame(t):
    W, H = STATE["size"]
    C = be.cam(t)
    frame = cv2.warpAffine(STATE["bg"], be.world_M(C), (W, H), flags=cv2.INTER_LINEAR,
                           borderValue=tuple(THEME["edge"])).astype(np.float32)
    for cd in STATE["cards"]:
        if t < cd["t0"]:
            continue
        fade = 1.0
        if cd.get("t1") and t > cd["t1"]:
            fade = 1 - be.clamp((t - cd["t1"]) / FADE_OUT)
            if fade <= 0:
                continue
        u = (t - cd["t0"]) / 0.45
        sc = 1.12 - 0.12 * be.backout(u)
        dy = -60 * (1 - be.ease(u))
        im = cd["img"]
        if cd.get("layers"):
            reveal_end = cd["t0"] + REVEAL_DUR + REVEAL_STAGGER * (len(cd["layers"]) - 1)
            if t < reveal_end:
                im = composite_reveal(cd["base"], cd["layers"], t, cd["t0"])
        if u < 1 or fade < 1 or im is not cd["img"]:
            im = im.copy()
            im[..., 3] = (im[..., 3] * be.ss(min(u, 1) * 1.6) * fade).astype(np.uint8)
        be.blend(frame, im, be.card_M(dict(cd, img=im), C, sc, dy))
    frame = np.clip(frame, 0, 255).astype(np.uint8)
    frame = overlays(frame, t, C)
    f = frame.astype(np.float32)
    if t < 0.5:
        f *= t / 0.5
    return np.clip(f, 0, 255).astype(np.uint8)


def render_chunk(args):
    proj, base_dir, idx, f0, f1, work = args
    build_state(proj, base_dir)
    W, H = STATE["size"]
    fps = STATE["fps"]
    out = os.path.join(work, f"part_{idx:02d}.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
                           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264",
                           "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out],
                          stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        ff.stdin.write(render_frame(fi / fps).tobytes())
    ff.stdin.close()
    ff.wait()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--stills", default="", help="comma-separated seconds; writes PNGs instead of a video")
    a = ap.parse_args()

    proj_path = os.path.abspath(a.project)
    base_dir = os.path.dirname(proj_path)
    proj = json.load(open(proj_path, encoding="utf-8"))
    work = os.path.join(base_dir, proj.get("work", "work"))
    os.makedirs(work, exist_ok=True)

    if a.stills:
        build_state(proj, base_dir)
        for ts in [float(x) for x in a.stills.split(",")]:
            p = os.path.join(work, f"still_{ts:05.1f}.png")
            cv2.imwrite(p, render_frame(ts))
            print("wrote", p)
        return

    fps, dur = proj.get("fps", 30), proj["duration"]
    total = int(dur * fps)
    n = max(1, (os.cpu_count() or 2) - 1)
    step = math.ceil(total / n)
    jobs = [(proj, base_dir, i, i * step, min(total, (i + 1) * step), work)
            for i in range(n) if i * step < total]
    with Pool(len(jobs)) as pool:
        parts = pool.map(render_chunk, jobs)

    lst = os.path.join(work, "parts.txt")
    with open(lst, "w") as f:
        for pth in parts:
            f.write(f"file '{pth}'\n")
    video = os.path.join(work, "video_noaudio.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", video], check=True)

    out = os.path.join(base_dir, proj["output"])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    voice = os.path.join(base_dir, proj["voice"])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", voice,
                    "-filter_complex", "[1:a]apad=pad_dur=10[a]", "-map", "0:v", "-map", "[a]",
                    "-t", str(dur), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", out], check=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
