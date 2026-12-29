#!/usr/bin/env python3
"""Script -> voice -> music -> VideoStudio project -> film + reproduction manifest.

    python campaign/build_video.py campaign/stories/launch-16x9.story.json            # build the film
    python campaign/build_video.py <story> --preview                                  # one still per scene, no film
    python campaign/build_video.py <story> --music path/to/track.mp3                  # use your own music
    python campaign/build_video.py --verify campaign/out/launch-16x9.repro.json       # has anything changed since the film was made?

Run it with the SmartFamily stack up (source ~/.smartfamily/etc/host.env) and VideoStudio on SMART_VIDEO_URL.
Everything you would edit is in stories/*.story.json, music/*.json and brand.json. A story is a Story Studio storyboard
(hitl_storyboard/1), so VideoStudio's own story.import opens it too; `look`, `transition` and `music` are read by this builder.
If VideoStudio asks for a person's approval the build stops and says which one. It never approves for you."""
import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
API = os.environ.get("SMART_VIDEO_URL", "http://127.0.0.1:8766") + "/api/v1/plugins/smart_videostudio"
AUDIO = Path(os.environ.get("SMART_AUDIOSTUDIO", Path.home() / ".smartfamily/src/smart_audiostudio"))
HEAD: dict = {}
XF = .4                                                                      # seconds of each transition
sha = lambda b: hashlib.sha256(b).hexdigest()                                                    # noqa: E731


def stop_if_held(d):
    g = (d.get("governance") or d.get("error") or {}) if isinstance(d, dict) else {}
    if isinstance(g, dict) and g.get("status") == "approval_required":
        raise SystemExit(f"\nVideoStudio needs a person's approval: {g.get('reason')}\n  sfstack approvals list\n"
                         f"  sfstack approvals approve video-{g['approval_id']}\nthen run this command again (finished steps are reused).")


def call(method, path, body=None, raw=False):
    r = urllib.request.Request(API + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json", **HEAD}, method=method)
    try:
        d = urllib.request.urlopen(r, timeout=900).read()
    except urllib.error.HTTPError as e:
        t = e.read()
        try:
            j = json.loads(t)
        except ValueError:
            j = {}
        stop_if_held(j)
        stop_if_held(j.get("detail") if isinstance(j.get("detail"), dict) else {})
        raise SystemExit(f"{method} {path}: HTTP {e.code} {t[:600]!r}") from e
    return d if raw else json.loads(d)


def session():
    s = call("POST", "/session", {})
    HEAD.update({"x-studio-session": s["execution_id"], "x-studio-consent": s["token"]})


def upload(p: Path) -> str:
    d = json.loads(subprocess.check_output(["curl", "-s", *sum((["-H", f"{k}: {v}"] for k, v in HEAD.items()), []), "-F", f"file=@{p}", API + "/media"]))
    stop_if_held(d)
    if "media" not in d:
        raise SystemExit(f"import of {p.name} failed: {str(d)[:500]}")
    return d["media"]["id"]


def seconds(p: Path) -> float:
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))


# ------------------------------------------------------------------ pictures
K = lambda *k: {"keys": [list(x) for x in k]}                                                    # noqa: E731


class Scene:
    """One VideoStudio compositor scene. Text sits left on wide films and on top on square and tall ones."""
    def __init__(s, W, H, dur, bg, brand, name):
        s.W, s.H, s.d, s.b, s.c, s.name = W, H, dur, brand, brand["colors"], name
        s.n, s.out, s.k = {"bg": {"type": "Background", "params": {"color": bg}}}, "bg", 0
        s.wide = W > H * 1.2
        s.u = H * .40 if s.wide else W * .40                                 # half size of the picture area
        s.cx, s.cy = (W * .735, H * .5) if s.wide else (W * .5, H * (.60 if H > W * 1.2 else .67))
        if not s.wide and H <= W * 1.2:
            s.u = W * .30

    def add(s, node, tf=None):
        s.k += 1
        i = f"n{s.k}"
        s.n[i] = node
        if tf:
            s.n[i + "t"] = {"type": "Transform", "inputs": {"input": i}, "params": tf}
            i += "t"
        s.n[f"m{s.k}"] = {"type": "Merge", "inputs": {"background": s.out, "foreground": i}, "params": {"blend": "normal", "opacity": 1.0}}
        s.out = f"m{s.k}"

    def box(s, color, x, y, w, h, tf=None, shape="rect", r=.12):
        """Picture coordinates: -1..1 across the picture area."""
        s.add({"type": "Shape", "params": {"shape": shape, "x": (s.cx + x * s.u) / s.W, "y": (s.cy + y * s.u) / s.H, "w": w * s.u / s.W, "h": h * s.u / s.H, "color": color, "radius": r}}, tf)

    def label(s, t, x, y, size, color, tf=None, align="center", font=None):
        s.add({"type": "Text", "params": {"text": t, "x": (s.cx + x * s.u) / s.W, "y": (s.cy + y * s.u) / s.H, "size": size * s.u / s.H, "color": color, "font": font or s.b["font_body"],
                                          "shadow": False, "align": align, "max_width": .95, "max_lines": 2}}, tf)

    def dx(s, v):
        return v * s.u / s.W

    def dy(s, v):
        return v * s.u / s.H

    def head(s, text, color):
        tall = s.H > s.W * 1.2
        n = max(len(x) for x in text.split("\n"))
        px = min((s.W * .42 if s.wide else s.W * .86) / (n * (.74 if s.wide else .66)), s.H * (.115 if s.wide else .058 if tall else .092))
        x, y = (.065, .5) if s.wide else (.5, .20 if tall else .19)
        s.add({"type": "Text", "params": {"text": text, "x": x, "y": y, "size": px / s.H, "color": color, "font": s.b["font_head"], "shadow": False, "align": "left" if s.wide else "center",
                                          "max_width": .9, "max_lines": 4}}, {"opacity": K((0, 0, "out"), (.3, 1)), "y": K((0, .02, "out"), (.35, 0))})

    def comp(s):
        return {"width": s.W, "height": s.H, "fps": 30, "duration": s.d, "output": s.out, "nodes": s.n, "name": s.name}


show = lambda t: {"opacity": K((t, 0, "out"), (t + .25, 1))}                                     # noqa: E731


def loop(dur, period, fn):
    keys, t = [], 0.0
    while t < dur + period:
        keys += fn(t)
        t += period
    return K(*keys)


def router(s, y, lights, body=None, blink=False):
    c = s.c
    for x in (-.62, .62):
        s.box(c["ink"] if body is None else body, x, y - .34, .055, .56, r=.4)
    s.box(body or c["ink"], 0, y, 1.7, .40, r=.18)
    for i, col in enumerate(lights):
        s.box(col, -.52 + i * .26, y, .15, .055, r=.45)
    if blink:
        for off, i in ((0, 1), (.45, 3)):
            s.box(c["amber"], -.52 + i * .26, y, .15, .055, {"opacity": loop(s.d, .9, lambda t, o=off: [(t + o, 1, "hold"), (t + o + .42, 0, "hold")])}, r=.45)


def icon(s, kind, x, y):
    c = s.c
    if kind == "router":
        for dx in (-.20, .20):
            s.box(c["ink"], x + dx, y - .12, .03, .28, r=.4)
        s.box(c["ink"], x, y + .08, .62, .18, r=.2)
        for i in range(3):
            s.box(c["mint"], x - .16 + i * .16, y + .08, .08, .04, r=.45)
    elif kind == "switch":
        s.box(c["ink"], x, y + .04, .74, .26, r=.12)
        for r in range(2):
            for i in range(6):
                s.box(c["mint"] if (r + i) % 3 else c["grey"], x - .275 + i * .11, y - .02 + r * .11, .07, .06, r=.2)
    elif kind == "server":
        for r in range(3):
            s.box(c["ink"], x, y - .16 + r * .18, .58, .15, r=.16)
            s.box(c["mint"], x - .21, y - .16 + r * .18, .05, .05, shape="ellipse")
            s.box(c["grey"], x + .08, y - .16 + r * .18, .30, .03, r=.5)
    else:
        for dx, dy, d in ((-.16, .02, .28), (.02, -.08, .38), (.19, .03, .26)):
            s.box(c["ink"], x + dx, y + dy, d, d, shape="ellipse")
        s.box(c["ink"], x + .01, y + .08, .56, .18, r=.5)
        s.box(c["mint"], x + .01, y + .08, .26, .05, r=.5)


def rack(s, blink=False, rows=4):
    c = s.c
    s.box("#0B1D18", 0, -.505 + rows * .16625, 1.36, .08 + rows * .33, r=.05)
    for r in range(rows):
        y = -.34 + r * .33
        s.box(c["deep"], 0, y, 1.22, .26, r=.12)
        for i in range(7):
            s.box(c["grey"] if blink else c["mint"], -.48 + i * .13, y, .085, .07, r=.25)
        s.box(c["mint"] if not blink else c["grey"], .50, y, .07, .07, shape="ellipse")
    if blink:
        for off, r, i in ((0, 0, 2), (.45, 2, 4)):
            s.box(c["amber"], -.48 + i * .13, -.34 + r * .33, .085, .07, {"opacity": loop(s.d, .9, lambda t, o=off: [(t + o, 1, "hold"), (t + o + .42, 0, "hold")])}, r=.25)


def device(s, kind, x, y, k=1.0, tf=None):
    c = s.c
    w, h = {"tv": (.52, .34), "phone": (.20, .36), "speaker": (.24, .32), "laptop": (.46, .30)}[kind]
    s.box(c["ink"], x, y, w * k, h * k, tf, r=.16)
    if kind == "speaker":
        s.box(c["grey"], x, y, .13 * k, .13 * k, tf, "ellipse")
    else:
        s.box(c["paper"], x, y, (w - .07) * k, (h - .08) * k, tf, r=.12)


def draw(look, W, H, dur, brand, text, name, rows=None):
    c = brand["colors"]
    dark = look in ("blink", "contain", "end", "rack", "rackend")
    s = Scene(W, H, dur, c["deep"] if dark else c["paper"], brand, name)
    if look == "router":
        for k, x in (("tv", -.72), ("phone", -.18), ("speaker", .24), ("laptop", .74)):
            device(s, k, x, .62)
        for i, x in enumerate((-.72, .24, .74)):
            t0 = i * .35
            s.box(c["amber"], x, .36, .085, .085, {"y": loop(dur, 1.1, lambda t, o=t0: [(t + o, 0, "linear"), (t + o + .8, s.dy(-1.05)), (t + o + .81, 0, "hold")]),
                                                   "opacity": loop(dur, 1.1, lambda t, o=t0: [(t + o, 1, "hold"), (t + o + .8, 0, "hold")])}, "ellipse")
        router(s, -.18, [c["mint"]] * 5)
    elif look == "places":
        for i, (kind, x, y, tag) in enumerate((("router", -.48, -.46, "Router"), ("switch", .48, -.46, "Switch"), ("server", -.48, .50, "Server"), ("cloud", .48, .50, "Hosting"))):
            icon(s, kind, x, y)
            s.label(tag, x, y + .38, .115, c["ink"])
        for i, (x, y) in enumerate(((-.48, -.46), (.48, -.46), (-.48, .50), (.48, .50))):      # moving layers last: what lies below is drawn once
            s.box(c["amber"], x + .30, y - .30, .13, .13, {"opacity": loop(dur, 1.6, lambda t, o=i * .4: [(t + o, 1, "hold"), (t + o + .8, 0, "hold")])}, "ellipse")
    elif look == "rack":
        rack(s, True)
        s.box(c["white"], .34, -.86, .62, .30, show(.9), r=.3)
        s.label("…", .34, -.89, .26, c["ink"], show(.9), font=brand["font_head"])
    elif look == "blink":
        router(s, .18, [c["grey"]] * 5, "#0B1D18", True)
        s.box(c["white"], .34, -.62, .62, .36, show(.9), r=.3)
        s.label("…", .34, -.66, .30, c["ink"], show(.9), font=brand["font_head"])
    elif look == "coverage":
        for i, (k, x, y, tag) in enumerate((("tv", -.50, -.48, "AI"), ("speaker", .50, -.48, "AI"), ("phone", -.50, .42, "AI"), ("laptop", .50, .42, "none"))):
            device(s, k, x, y, 1.45)
            t = .7 + i * .45
            s.box(c["mint"] if tag == "AI" else c["grey"], x + .30, y - .30, .34, .17, show(t), r=.5)
            s.label(tag, x + .30, y - .30, .105, c["ink"], show(t), font=brand["font_head"])
    elif look == "measure":
        s.box(c["ink"], .03, .03, 1.76, 1.60, r=.05)
        s.box(c["white"], 0, 0, 1.70, 1.54, r=.05)
        for i, (a, b2, col) in enumerate(rows or (("TV", "allowed", "mint"), ("Phone", "allowed", "mint"), ("Speaker", "paused", "amber"), ("Toy", "blocked", "red"))):
            y, t = -.54 + i * .36, .5 + i * .45
            s.label(a, -.72, y, .125, c["ink"], show(t), "left")
            s.box(c[col], .46, y, .60, .20, show(t), r=.5)
            s.label(b2, .46, y, .10, c["ink"] if col != "red" else c["white"], show(t), font=brand["font_head"])
    elif look == "contain":
        s.box(c["paper"], 0, .52, 1.9, .05, r=.5)
        s.box(c["amber"], -.70, .30, .30, .30, {"x": K((.2, s.dx(-.5), "linear"), (1.3, s.dx(.42), "out"), (1.45, s.dx(.38)))}, "ellipse")
        s.box("#0B1D18", .40, .10, .16, .86, r=.1)
        s.box(c["red"], .06, -.02, .84, .13, {"rotation": K((.5, 62, "in"), (1.2, 0), (1.32, 5), (1.45, 0)), "anchor_x": (s.cx + .40 * s.u) / W, "anchor_y": (s.cy - .02 * s.u) / H}, r=.2)
        s.box(c["mint"], .40, -.24, .07, .07, shape="ellipse")
        s.box(c["white"], .0, -.72, .98, .26, show(1.5), r=.5)
        s.label("Limit reached", .0, -.72, .115, c["ink"], show(1.5), font=brand["font_head"])
    elif look == "pieces":
        for i in range(6):
            x, y, have = -.60 + i % 3 * .60, -.30 + i // 3 * .60, i in (0, 1, 3, 5)
            s.box(c["ink"], x, y, .50, .50, r=.14)
            if have:
                s.box(c["mint"], x, y, .43, .43, show(.5 + i * .25), r=.12)
            else:
                s.box(c["paper"], x, y, .43, .43, r=.12)
                s.label("?", x, y, .26, c["ink"], show(2.0), font=brand["font_head"])
    elif look == "code":
        s.box(c["ink"], 0, 0, 1.80, 1.36, r=.05)
        for i, col in enumerate(("red", "amber", "mint")):
            s.box(c[col], -.76 + i * .12, -.54, .07, .07, shape="ellipse")
        for i, (w, x, col) in enumerate(((.62, 0, "mint"), (.95, .12, "grey"), (.74, .12, "grey"), (.50, .24, "amber"), (.84, .12, "grey"))):
            s.box(c[col], -.78 + x + w / 2, -.30 + i * .17, w, .055, show(.3 + i * .2), r=.5)
        s.box(c["amber"], .50, .50, .62, .20, show(1.5), r=.5)
        s.label("PREVIEW", .50, .50, .10, c["ink"], show(1.5), font=brand["font_head"])
    elif look == "form":
        s.box(c["ink"], .03, .03, 1.50, 1.70, r=.05)
        s.box(c["white"], 0, 0, 1.44, 1.64, r=.05)
        for i, w in enumerate((1.0, .82, .92)):
            y, t = -.52 + i * .27, .4 + i * .35
            s.box(c["paper"], -.52, y, .16, .16, r=.2)
            s.box(c["mint"], -.52, y, .16, .16, show(t), r=.2)
            s.box(c["grey"], -.34 + w / 2 * .85, y, w * .85, .06, r=.5)
        s.box(c["ink"], -.10, .34, .98, .015)
        s.label("Your name", -.10, .24, .15, c["deep"], show(1.5), font="Inter")
        s.box(c["mint"], 0, .60, .78, .24, show(1.9), r=.4)
        s.label("Sign", 0, .60, .125, c["ink"], show(1.9), font=brand["font_head"])
    else:
        if look == "rackend":
            rack(s, rows=4 if s.wide else 2)                                 # leaves room for the link below
        else:
            router(s, .0 if s.wide else -.12, [c["mint"]] * 5, "#0B1D18")
        px = min(s.W * (.44 if s.wide else .86) / (len(brand["link"]) * .66), s.H * .052)
        x, y = (.065, .735) if s.wide else (.5, .84)
        for t, yy, z, col, f in ((brand["link"], y, px, c["amber"], brand["font_head"]), (brand["organiser"], y + .075 * (1 if s.wide else .6 if s.H > s.W * 1.2 else .8), px * (.55 if s.H != s.W else .7), c["paper"], brand["font_body"])):
            s.add({"type": "Text", "params": {"text": t, "x": x, "y": yy, "size": z / s.H, "color": col, "font": f, "shadow": False, "align": "left" if s.wide else "center", "max_width": .92, "max_lines": 1}}, show(.5))
    s.head(text, c["paper"] if dark else c["ink"])
    return s.comp()


def flat(k, a, b):
    """The one value a keyed setting has between a and b, or None when it moves."""
    before, inside, after = [x for x in k if x[0] <= a], [x for x in k if a < x[0] < b], [x for x in k if x[0] >= b]
    if before and not inside and (len(before[-1]) > 2 and before[-1][2] == "hold"):
        return before[-1][1]
    v = {x[1] for x in before[-1:] + inside + after[:1]}
    return v.pop() if len(v) == 1 else None


def split(c, most=9):
    """Cuts a scene where something starts or comes to rest. Each part then moves as little as possible, so VideoStudio draws the still layers once.
    `most` limits the parts per scene: every part is one more ffmpeg input, and about 40 of them at 1080p need more than 4 GB of memory."""
    keyed = [v["keys"] for n in c["nodes"].values() for v in n.get("params", {}).values() if isinstance(v, dict)]
    t = sorted({round(round(f([x[0] for x in k]) * 30) / 30, 4) for k in keyed if k[-1][0] < c["duration"] for f in (min, max)})
    cut = [0.0]
    for x in t:
        if x >= XF + .1 and x - cut[-1] >= .2 and x <= c["duration"] - XF - .1:
            cut.append(x)
    if len(cut) > most:                                                       # keep the start, the last rest (a long still) and an even choice between
        mid = cut[1:-1]
        cut = [cut[0], *sorted({mid[(k + 1) * len(mid) // (most - 1)] for k in range(most - 2)}), cut[-1]]
    out = []
    for a, b in zip(cut, [*cut[1:], c["duration"]]):
        n, alias = {}, {}
        for i, node in c["nodes"].items():
            node = json.loads(json.dumps(node))
            node["inputs"] = {k: alias.get(v, v) for k, v in node.get("inputs", {}).items()}
            if None in node["inputs"].values():                              # a layer that isn't visible in this part
                alias[i] = node["inputs"].get("background") if node["type"] == "Merge" else None
                continue
            if node["type"] == "Transform":
                for k, v in list(node["params"].items()):
                    if isinstance(v, dict):
                        f = flat(v["keys"], a, b)
                        node["params"][k] = f if f is not None else {"keys": [[round(x[0] - a, 4), *x[1:]] for x in v["keys"]]}
                pr = node["params"]
                if pr.get("opacity") == 0:
                    alias[i] = None
                    continue
                if pr.get("opacity", 1) == 1 and not any(isinstance(v, dict) or v for k, v in pr.items() if k in ("x", "y", "rotation")):
                    alias[i] = node["inputs"]["input"]
                    continue
            if not node["inputs"]:
                node.pop("inputs")
            n[i] = node
        out.append((a, b, {**c, "duration": round(b - a, 4), "nodes": n, "output": alias.get(c["output"], c["output"])}))
    return out


# ------------------------------------------------------------------ build
def load(p: Path):
    story, brand = json.loads(p.read_text()), json.loads((HERE / "brand.json").read_text())
    if story.get("checks"):
        raise SystemExit("this storyboard has open checks: " + "; ".join(story["checks"]))
    return story, brand


def inputs(p: Path, music: Path) -> dict:
    return {str(x.resolve().relative_to(HERE)) if x.resolve().is_relative_to(HERE) else str(x): sha(x.read_bytes()) for x in (p, HERE / "brand.json", music, Path(__file__))}


LEAD, GAP, LEAST = .35, .30, 2.2                                             # before the first word; between two scenes; shortest scene


def spoken(story, brand, work):
    """One narration for the whole film, said in one go by AudioStudio's flow engine (0.3.1 or later), and where every line falls.
    Returns (wav, [(start, end) per beat], [scene seconds]). Scenes change in the middle of the pause between two lines."""
    import soundfile as sf
    import numpy as np
    text = [b.get("voiceover", "").strip() for b in story["beats"]]
    if not all(text):
        raise SystemExit("every beat needs a voiceover, or set voice_engine to videostudio in brand.json")
    key = sha(json.dumps(text + [brand.get(k) for k in ("voice", "speed", "wave", "profile")] + [LEAD, GAP, LEAST]).encode()
              + b"".join(f.read_bytes() for f in sorted((Path(AUDIO) / "audiostudio" / "speech").glob("*.py"))))[:16]          # a new engine means a new take
    tmp = work / f"say-{key}"
    if not (tmp / "flow.json").exists():
        q = subprocess.run([sys.executable, "-W", "ignore", "-m", "audiostudio", "task", "run", "speech.flow_say", "text=" + "\n".join(text), f"voice={brand['voice']}", f"speed={brand['speed']}",
                            f"wave={brand.get('wave', 1.0)}", f"line_gap={GAP}", *([f"profile={brand['profile']}"] if brand.get("profile") else []), "--out", str(tmp)], cwd=AUDIO, capture_output=True, text=True)
        if q.returncode or not (tmp / "line.wav").exists():
            raise SystemExit("AudioStudio couldn't voice the script:\n" + (q.stdout + q.stderr)[-900:])
    y, sr = sf.read(tmp / "line.wav", dtype="float32")
    L = json.loads((tmp / "flow.json").read_text())["lines"]
    if len(L) != len(text):
        raise SystemExit("AudioStudio is older than 0.3.1: update it, then run this again")
    def rest(p, q):                                                         # the quietest 0.12 s around the change of line
        lo, hi, w = max(0, int((p["end"] - .25) * sr)), int((q["start"] + .3) * sr), int(.12 * sr)
        e = np.convolve(y[lo:hi] ** 2, np.ones(w), "valid")
        return (lo + int(np.argmin(e)) + w / 2) / sr
    cut = [0.0] + [rest(p, q) for p, q in zip(L, L[1:])] + [len(y) / sr]
    parts, at, spans, dur = [np.zeros(int(LEAD * sr), np.float32)], LEAD, [], []
    done = 0.0
    for i, (x, u, v) in enumerate(zip(L, cut, cut[1:])):
        spans.append((at + x["start"] - u, at + x["end"] - u))
        parts.append(y[int(u * sr):int(v * sr)])
        at += v - u
        end = max(at + (1.6 if i == len(L) - 1 else 0), done + LEAST)
        end = -(-end * 30 // 1) / 30                                          # whole frames
        parts.append(np.zeros(max(0, int(round(end * sr)) - sum(map(len, parts))), np.float32))
        at = end
        dur.append(round((end - done) * 30) / 30)
        done = end
    f = work / f"{story['id']}-{key}.wav"
    sf.write(f, np.concatenate(parts), sr)
    return f, spans, dur


def voices(story, brand, work):
    out = []
    for i, b in enumerate(story["beats"], 1):
        t = b.get("voiceover", "").strip()
        if not t:
            out.append(None)
            continue
        f = work / f"vo-{sha(json.dumps([t] + [brand.get(k) for k in ('voice_engine', 'voice', 'speed', 'wave', 'profile')]).encode())[:16]}.wav"
        if not f.exists():
            r = call("POST", "/voice/speak", {"text": t, "voice": brand["voice"], "character": "neutral", "tone": "rising", "env": "dry", "speed": brand["speed"]})
            f.write_bytes(call("GET", "/" + r["url"].lstrip("/"), raw=True))
        out.append(f)
    return out


def timing(story, vo):
    out = []
    for b, f in zip(story["beats"], vo):
        d = b.get("seconds", "auto")
        if d == "auto":
            d = max(2.4, (seconds(f) if f else 1.8) + .95 + (1.4 if b["kind"] == "end" else 0))
        out.append(round(float(d) * 30) / 30)
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("story", nargs="?", type=Path)
    a.add_argument("--music", type=Path)
    a.add_argument("--preview", action="store_true")
    a.add_argument("--verify", type=Path)
    a.add_argument("--out", type=Path, default=HERE / "out")
    a = a.parse_args()
    if a.verify:
        m = json.loads(a.verify.read_text())
        bad = [k for k, v in m["inputs"].items() if not (HERE / k).exists() or sha((HERE / k).read_bytes()) != v]
        f = a.verify.parent / m["film"]["file"]
        if not f.exists() or sha(f.read_bytes()) != m["film"]["sha256"]:
            bad.append(m["film"]["file"])
        print("unchanged: the film matches its script, music and builder" if not bad else "changed since the film was made: " + ", ".join(bad))
        sys.exit(bool(bad))
    story, brand = load(a.story)
    a.out.mkdir(parents=True, exist_ok=True)
    work = Path(os.environ.get("CAMPAIGN_WORK", Path(tempfile.gettempdir()) / "campaign-work"))
    work.mkdir(parents=True, exist_ok=True)
    session()
    imp = call("POST", "/projects", {"name": f"{story['title']} (script import check)", "width": story["width"], "height": story["height"], "fps": 30})["id"]
    if brand.get("voice_engine") == "flow":
        whole, spans, dur = spoken(story, brand, work)
        vo = [whole] * len(dur)
    else:
        whole, vo = None, voices(story, brand, work)
        dur = timing(story, vo)
    r = call("POST", "/skills/action/story.import/run", {"params": {"project_id": imp, "data": {**story, "beats": [{**b, "seconds": d} for b, d in zip(story["beats"], dur)]}}})
    stop_if_held(r)
    print("VideoStudio reads the script:", json.dumps((r.get("result") or r).get("report", list(r)))[:200])
    comps, start, t = {}, [], 0.0
    for i, (b, d) in enumerate(zip(story["beats"], dur), 1):
        comps[f"scene{i}"] = draw(b["look"], story["width"], story["height"], d, brand, b["on_screen"], f"{i:02d} {b['look']}", b.get("rows"))
        start.append(t)
        t = round(t + d, 4)
    if a.preview:
        from PIL import Image
        fr = [Image.open(io.BytesIO(call("POST", f"/comps/frame?t={d - .5}&scale=.4", {"comp": c}, raw=True))).convert("RGB") for c, d in zip(comps.values(), dur)]
        w, h = fr[0].size
        n = 3 if w > h else 6
        m = Image.new("RGB", (n * w, -(-len(fr) // n) * h))
        for i, f in enumerate(fr):
            m.paste(f, (i % n * w, i // n * h))
        m.save(a.out / f"{story['id']}-preview.png")
        return print("preview:", a.out / f"{story['id']}-preview.png", "length", t)
    music = a.music or HERE / "music" / f"{story['music']}.json"
    if music.suffix == ".json":
        track = work / f"music-{sha(music.read_bytes())[:16]}" / f"{music.stem}.mp3"
        if not track.exists():
            subprocess.run([sys.executable, "-W", "ignore", "-m", "audiostudio", "render", str(music.resolve()), "--out", str(track.parent)], cwd=AUDIO, check=True, stdout=subprocess.DEVNULL)
    else:
        track = music
    mix = work / f"{story['id']}-voice.wav"
    have = [(f, s) for f, s in zip(vo, start) if f]
    if whole:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(whole), "-af", f"aresample=48000,apad,atrim=0:{t}", str(mix)], check=True)
    elif have:                                                                # one narration file per film keeps imports few
        flt = "".join(f"[{i}]aresample=48000,adelay={int((s + .4) * 1000)}:all=1[a{i}];" for i, (_, s) in enumerate(have))
        subprocess.run(["ffmpeg", "-v", "error", "-y", *sum((["-i", str(f)] for f, _ in have), []), "-filter_complex",
                        flt + "".join(f"[a{i}]" for i in range(len(have))) + f"amix={len(have)}:normalize=0,apad,atrim=0:{t}[o]", "-map", "[o]", str(mix)], check=True)
    p = call("POST", "/projects", {"name": story["title"], "width": story["width"], "height": story["height"], "fps": 30})
    tl = call("GET", f"/projects/{p['id']}")["timeline"]
    tr = {x["role"]: x for x in tl["tracks"]}
    cuts = {}
    for i, (b, s) in enumerate(zip(story["beats"], start), 1):
        for j, (u, v, c) in enumerate(split(comps[f"scene{i}"], max(3, 24 // len(start)))):
            k = f"scene{i}" + "abcdefghijklmnop"[j]
            cuts[k] = {**c, "name": f"{c['name']} {j + 1}"}
            clip = dict(id=k, kind="comp", comp_id=k, src="", src_in=0.0, src_out=c["duration"], rec_in=round(s + u, 4), rec_out=round(s + v, 4), speed=1.0, name=cuts[k]["name"])
            if i > 1 and j == 0 and b["transition"] != "none":
                clip["transition_in"] = {"type": b["transition"], "dur": XF}
            elif j:                                                          # two frames: VideoStudio can't crossfade after a plain cut
                clip["transition_in"] = {"type": "fade", "dur": round(2 / 30, 4)}
            tr["base"]["clips"].append(clip)
    if have:
        tr["voiceover"]["clips"].append(dict(id="voice", kind="media", src="", media_id=upload(mix), src_in=0.0, src_out=t, rec_in=0.0, rec_out=t, speed=1.0, name="Narration"))
    ml = min(t, seconds(track))
    tr["music"]["clips"].append(dict(id="music", kind="media", src="", media_id=upload(track), src_in=0.0, src_out=round(ml, 4), rec_in=0.0, rec_out=round(ml, 4), speed=1.0,
                                     gain_db=story.get("music_gain_db", -8), duck=True, fade_out=1.6, name=track.stem))
    call("PATCH", f"/projects/{p['id']}", {"timeline": tl, "comps": cuts})
    j = call("POST", f"/projects/{p['id']}/render", {"preset": "h264_social"})
    stop_if_held(j)
    print(f"rendering {t:.1f}s ...", flush=True)
    t0 = time.time()
    while True:
        r = call("GET", f"/renders/{j['render']['id']}")
        if r["status"] not in ("running", "queued"):
            break
        time.sleep(4)
    if r["status"] != "done":
        raise SystemExit(f"render {r['status']}: {r.get('log')}")
    film = a.out / f"{story['id']}.mp4"
    film.write_bytes(call("GET", f"/renders/{r['id']}/download", raw=True))

    def srt(x):
        return f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(x % 1 * 1000):03d}"
    say = lambda v: re.sub(r"A\.I\.(?=\s+[A-Z]|$)", "AI.", v).replace("A.I.", "AI").replace("Eye-ay-so", "IAIso")                        # noqa: E731  spelling for the voice only
    when = spans if whole else [(x + .4, x + .4 + seconds(f)) if f else None for f, x in zip(vo, start)]
    (a.out / f"{story['id']}.srt").write_text("\n".join(f"{n}\n{srt(w[0])} --> {srt(w[1])}\n{say(b['voiceover'])}\n" for n, (b, w) in
                                                         enumerate(((b, w) for b, w in zip(story["beats"], when) if w), 1)))
    man = {"schema": "iaiso.campaign.repro/1", "story": story["id"], "made": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "command": f"python campaign/build_video.py campaign/stories/{a.story.name}"
           + (f" --music {a.music}" if a.music else ""), "inputs": inputs(a.story, music), "film": {"file": film.name, "sha256": sha(film.read_bytes()), "seconds": t, "size": [story["width"], story["height"]]},
           "scenes": [{"n": i, "start": s, "seconds": d, "look": b["look"], "transition": b["transition"], "comp_sha256": sha(json.dumps(comps[f"scene{i}"], sort_keys=True).encode())}
                      for i, (b, d, s) in enumerate(zip(story["beats"], dur, start), 1)],
           "audio": {"narration_sha256": sha(mix.read_bytes()) if have else None, "music_sha256": sha(track.read_bytes()), "voice": brand["voice"]},
           "studio": {"project": p["id"], "render": r["id"], "preset": "h264_social"}, "render_seconds": round(time.time() - t0),
           "ai": "Narration is a synthetic voice; music is generated by AudioStudio. The film is tagged as AI-generated.",
           "note": "The same inputs give the same script, timing, scenes and mix. The film's bytes can differ with another ffmpeg version."}
    (a.out / f"{story['id']}.repro.json").write_text(json.dumps(man, indent=1))
    print("film:", film, f"({t:.1f}s, rendered in {man['render_seconds']}s)")


if __name__ == "__main__":
    main()
