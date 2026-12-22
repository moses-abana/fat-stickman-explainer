#!/usr/bin/env python3
"""Render a stick-figure "A vs B" vertical explainer from a JSON spec.
  render.py spec.json --preview sheet.png     one still per scene, no audio
  render.py spec.json -o out.mp4 [--voice-model DIR] [--no-voice] [--no-music]
"""
import argparse, hashlib, json, math, os, re, subprocess, sys, time, wave
import cairo, numpy as np

W, H, S, FPS, SR = 360, 640, 3, 30, 24000
INK, PAPER, WHITE = "#1b1b1b", "#f1ece0", "#fbf9f2"
TONE = {"a": ("#8d8b86", "#5c5a56"), "b": ("#1fae5b", "#137a3f"), "n": ("#cfc8b8", "#a49d8e")}
FONT = "Poppins"

def rgb(c, a=1.0):
    c = {"a": TONE["a"][0], "b": TONE["b"][0], "ink": INK, "white": WHITE, "paper": PAPER,
         "muted": "#d8d1c0", "n": TONE["n"][0]}.get(c, c)
    return tuple(int(c[i:i+2], 16) / 255 for i in (1, 3, 5)) + (a,)

def paint(x, fill=None, line=INK, lw=2.2):
    if fill:
        x.set_source_rgba(*rgb(fill)); x.fill_preserve()
    if line:
        x.set_source_rgba(*rgb(line)); x.set_line_width(lw); x.stroke()
    x.new_path()

def rrect(x, l, t, w, h, r=6, **k):
    x.new_sub_path()
    for cx, cy, a0 in ((l+w-r, t+r, -90), (l+w-r, t+h-r, 0), (l+r, t+h-r, 90), (l+r, t+r, 180)):
        x.arc(cx, cy, r, math.radians(a0), math.radians(a0+90))
    x.close_path(); paint(x, **k)

def circle(x, cx, cy, r, **k):
    x.new_sub_path(); x.arc(cx, cy, r, 0, 2*math.pi); paint(x, **k)

def line(x, pts, color=INK, lw=2.2, dash=None):
    x.set_dash(dash or []); x.move_to(*pts[0])
    for p in pts[1:]: x.line_to(*p)
    paint(x, line=color, lw=lw); x.set_dash([])

def poly(x, pts, **k):
    x.move_to(*pts[0])
    for p in pts[1:]: x.line_to(*p)
    x.close_path(); paint(x, **k)

def limb(x, pts, color, lw=12):
    x.set_line_cap(cairo.LINE_CAP_ROUND); x.set_line_join(cairo.LINE_JOIN_ROUND)
    line(x, pts, INK, lw+4); line(x, pts, color, lw)

def text(x, s, cx, cy, size=22, color=INK, outline=None, ow=4, maxw=W-24):
    x.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    lines = str(s).split("\n")
    x.set_font_size(size)
    widest = max(x.text_extents(l).x_advance for l in lines)
    if widest > maxw: size *= maxw / widest; x.set_font_size(size)
    for i, l in enumerate(lines):
        px = cx - x.text_extents(l).x_advance / 2
        py = cy + (i - (len(lines)-1)/2) * size*1.18 + size*0.36
        x.move_to(px, py); x.text_path(l)
        if outline:
            x.set_line_join(cairo.LINE_JOIN_ROUND); x.set_source_rgba(*rgb(outline))
            x.set_line_width(ow); x.stroke_preserve()
        x.set_source_rgba(*rgb(color)); x.fill()

# ---- elements: each draws around (0,0); figures/buildings stand ON y=0, others are centred
def figure(x, e, t):
    main, dark = TONE[e.get("side", "n")]
    pose, mood = e.get("pose", "stand"), e.get("mood", "neutral")
    drop = 30 if pose in ("sit", "kneel") else 0
    hip, sh, head = -62+drop, -108+drop, -138+drop + math.sin(t*3)*0.8
    if pose == "sit":
        rrect(x, -26, -36, 52, 8, fill="muted"); line(x, [(-18, -28), (-22, 0)]); line(x, [(18, -28), (22, 0)])
        legs = [[(s*9, hip), (s*27, hip-4), (s*22, -5)] for s in (-1, 1)]
    elif pose == "kneel":
        legs = [[(-8, hip), (-30, -6), (-48, -5)], [(8, hip), (32, -36), (32, -5)]]
    else:
        legs = [[(s*9, hip), (s*13, -5)] for s in (-1, 1)]
    for l in legs:
        limb(x, l, dark, 11); rrect(x, l[-1][0]-9, -8, 18, 8, 4, fill=INK)
    poly(x, [(-20, sh), (20, sh), (15, hip+4), (-15, hip+4)], fill=main)
    if e.get("vest", False):
        for s in (-1, 1): line(x, [(s*9, sh), (s*9, hip+3)], WHITE, 3.5)
        line(x, [(-16, hip-14), (16, hip-14)], WHITE, 3.5)
    arms = {"stand": ([(-25, 25), (-27, 48)], [(25, 25), (27, 48)]),
            "hips":  ([(-35, 20), (-18, 40)], [(35, 20), (18, 40)]),
            "up":    ([(-35, 20), (-18, 40)], [(36, 4), (40, -38)]),
            "hold":  ([(-32, 24), (-38, 2)], [(32, 22), (15, 34)]),
            "sit":   ([(-28, 25), (-6, 36)], [(28, 25), (6, 36)]),
            "think": ([(-25, 25), (-27, 48)], [(32, 24), (8, 2)]),
            "kneel": ([(-34, 18), (-46, 34)], [(8, 30), (-34, 42)])}[pose]
    for s, a in zip((-1, 1), arms):
        pts = [(s*18, sh+6)] + [(px, sh+py) for px, py in a]
        limb(x, pts, main, 10); circle(x, *pts[-1], 6.5, fill=WHITE)
    circle(x, 0, head, 25, fill=WHITE, lw=2.6)
    for s in (-1, 1): circle(x, s*9, head-2, 2.6, fill=INK, line=None)
    for s in (-1, 1):
        if mood == "sad": line(x, [(s*15, head-7), (s*5, head-12)])
        if mood == "smirk": line(x, [(s*15, head-12), (s*5, head-8)])
    x.new_sub_path()
    if mood == "sad": x.arc(0, head+17, 8, math.radians(225), math.radians(315))
    elif mood == "neutral": x.move_to(-6, head+10); x.line_to(6, head+10)
    else: x.arc(0, head+4, 9, math.radians(40), math.radians(140))
    paint(x)

def draw_shape(x, e):
    """Custom prop: list of primitives in local coords. This is how new topics get new objects."""
    for p in e["items"]:
        k = dict(fill=p.get("fill"), line=p.get("line", INK), lw=p.get("lw", 2.2))
        if p["k"] == "rect": rrect(x, *p["at"], p.get("r", 3), **k)
        elif p["k"] == "circle": circle(x, *p["at"], **k)
        elif p["k"] == "poly": poly(x, p["pts"], **k)
        elif p["k"] == "line": line(x, p["pts"], p.get("line", INK), k["lw"], p.get("dash"))
        elif p["k"] == "text": text(x, p["text"], *p["at"], p.get("size", 14), p.get("fill", INK))

def draw(x, e, t):
    k, c = e["type"], e.get("color", e.get("side", "ink"))
    if k == "figure": figure(x, e, t)
    elif k == "shape": draw_shape(x, e)
    elif k == "text": text(x, e["text"], 0, 0, e.get("size", 26), c, e.get("outline"), maxw=e.get("maxw", W-24))
    elif k in ("tag", "badge", "stamp", "card"):
        size = e.get("size", 22); x.select_font_face(FONT, 0, cairo.FONT_WEIGHT_BOLD); x.set_font_size(size)
        lines = e["text"].split("\n")
        w = max(x.text_extents(l).x_advance for l in lines) + 22; h = len(lines)*size*1.18 + 10
        if k == "stamp": x.rotate(-0.17)
        fill = {"a": TONE["a"][0], "b": TONE["b"][0]}.get(e.get("side"), WHITE)
        if k == "tag": poly(x, [(-w/2-14, 0), (-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)], fill=fill)
        else: rrect(x, -w/2, -h/2, w, h, 6, fill=fill, lw=3 if k == "stamp" else 2.4)
        text(x, e["text"], 0, 0, size, WHITE if fill != WHITE else INK)
    elif k in ("check", "cross", "number"):
        circle(x, 0, 0, 16, fill={"check": "b", "number": e.get("side", "b")}.get(k, WHITE))
        if k == "check": line(x, [(-7, 0), (-2, 6), (8, -6)], WHITE, 3.5)
        elif k == "cross": line(x, [(-6, -6), (6, 6)], lw=3); line(x, [(6, -6), (-6, 6)], lw=3)
        else: text(x, e["text"], 0, 0, 17, WHITE)
    elif k == "phone":   # notes app: rows fill in one by one
        rrect(x, -80, -130, 160, 260, 18, fill=INK)
        rrect(x, -70, -114, 140, 232, 5, fill=WHITE, line=None)
        rrect(x, -70, -114, 140, 34, 3, fill="muted", line=None)
        text(x, e.get("title", "NOTES"), 0, -97, 16, maxw=130)
        rows = e.get("rows", [""]*7); step = min(30, 190/max(len(rows), 1))
        for i, r in enumerate(rows):
            if t < i*e.get("every", 0.18): break
            y = -64 + i*step
            circle(x, -56, y, 5, fill="muted", lw=1.5)
            if r: text(x, r, 8, y, 12, maxw=110)
            else: line(x, [(-42, y), (20 + (i*23) % 40, y)], "#8d8b86", 3)
    elif k == "clock":
        circle(x, 0, 0, 30, fill=WHITE, lw=3)
        for a, n in ((t*4, 22), (t*0.5, 14)): line(x, [(0, 0), (math.sin(a)*n, -math.cos(a)*n)], lw=3)
    elif k == "calendar":
        rrect(x, -50, -45, 100, 90, fill=WHITE); rrect(x, -50, -45, 100, 22, fill=e.get("side", "a"))
        text(x, e["text"], 0, 11, 24, maxw=88)
    elif k == "bulb":
        circle(x, 0, -4, 14, fill="#fff3b0"); rrect(x, -7, 9, 14, 12, fill="muted")
        for i in range(-3, 4):
            a = i*0.55; line(x, [(math.sin(a)*20, -4-math.cos(a)*20), (math.sin(a)*27, -4-math.cos(a)*27)])
    elif k == "shop":
        rrect(x, -50, -130, 100, 130, fill=WHITE); rrect(x, -38, -122, 76, 28, fill="white")
        if e.get("text"): text(x, e["text"], 0, -108, 13, maxw=68)
        for i in range(6): rrect(x, -54+i*18, -86, 18, 14, 1, fill="muted" if i % 2 else "white", lw=1.5)
        rrect(x, -40, -58, 36, 34, fill="#e3e8e2"); rrect(x, 10, -62, 28, 62, fill="#b9b1a0")
    elif k == "counter":
        rrect(x, -60, -68, 120, 68, fill=WHITE); rrect(x, -66, -78, 132, 12, fill="muted")
        x.new_sub_path(); x.arc(30, -80, 9, math.pi, 2*math.pi); x.close_path(); paint(x, fill="#b9b1a0")
    elif k == "money":
        for i in range(int(e.get("n", 1))):
            cx, cy = (i % 4)*46 - (min(int(e.get("n", 1)), 4)-1)*23, (i//4)*28
            rrect(x, cx-20, cy-12, 40, 24, 3, fill=TONE["b"][0]); circle(x, cx, cy, 8, fill=WHITE, lw=1)
            text(x, e.get("symbol", "$"), cx, cy, 11)
    elif k == "arrow":
        dx, dy = e["to"]; a = math.atan2(dy, dx); line(x, [(0, 0), (dx, dy)], c, 2.5, [6, 4])
        line(x, [(dx-10*math.cos(a-.5), dy-10*math.sin(a-.5)), (dx, dy), (dx-10*math.cos(a+.5), dy-10*math.sin(a+.5))], c, 2.5)
    else: sys.exit(f"unknown element type: {k}")

def background(x, kind):
    g = cairo.RadialGradient(W/2, H*.42, 40, W/2, H*.42, H*.7)
    g.add_color_stop_rgb(0, *rgb("#f7f3e9")[:3]); g.add_color_stop_rgb(1, *rgb("#e4ddcc")[:3])
    x.set_source(g); x.paint()
    if kind == "none": return
    if kind == "shelves":
        for l in (8, 190):
            for r in range(4):
                base = 285 + r*55
                line(x, [(l, base), (l+162, base)], "#c5bdab", 2)
                for i in range(5):
                    h = 22 + (i*7 + r*11) % 20
                    rrect(x, l+4+i*32, base-h, 27, h, 1, fill="#ebe5d6", line="#c5bdab", lw=1.3)
    if kind == "garage":
        poly(x, [(70, 255), (180, 185), (290, 255)], fill=WHITE); rrect(x, 85, 255, 190, 195, 1, fill=WHITE)
        for i in range(8): line(x, [(105, 300+i*19), (255, 300+i*19)], "#c5bdab", 1.5)
    line(x, [(0, 450), (W, 450)], INK, 1.8)

_BG = {}
def paint_bg(x, kind):
    if kind not in _BG:
        s, c = surface(); background(c, kind); _BG[kind] = s
    x.save(); x.identity_matrix(); x.set_source_surface(_BG[kind]); x.paint(); x.restore()

def ease_back(p): p = min(max(p, 0), 1) - 1; return 1 + p*p*(2.7*p + 1.7)

def frame(x, spec, sc, t):
    paint_bg(x, sc.get("bg", "none"))
    x.save(); z = 1 + 0.035*min(t/max(sc["dur"], .1), 1)          # slow push-in
    x.translate(W/2, H/2); x.scale(z, z); x.translate(-W/2, -H/2)
    for e in sc["elements"]:
        u = t - e["_t"]
        if u < 0 or t >= e.get("_end", 1e9): continue
        cols, rows = e.get("repeat", [1, 1]); dx, dy = e.get("gap", [40, 40])
        for n in range(cols*rows):
            v = u - n*e.get("stagger", 0.06)
            if v < 0: continue
            x.save(); px, py = e["x"] + (n % cols)*dx, e["y"] + (n//cols)*dy
            anim = e.get("anim", "pop"); p = min(v/0.28, 1); sc_ = e.get("scale", 1.0)
            if anim == "slide_left": px += (1-p)**3 * 300
            elif anim == "slide_right": px -= (1-p)**3 * 300
            if "move_to" in e:
                q = min(v/e.get("move_dur", 1.0), 1); q = q*q*(3-2*q)
                px += (e["move_to"][0]-e["x"])*q; py += (e["move_to"][1]-e["y"])*q
            x.translate(px, py)
            if anim == "pop": sc_ *= max(0.01, ease_back(v/0.28))
            elif anim == "drop": sc_ *= 1 + 1.6*(1 - min(v/0.16, 1))
            x.scale(sc_, sc_)
            alpha = e.get("alpha", 1.0) * (p if anim == "fade" else 1)
            if alpha >= 1: draw(x, e, v)
            else: x.push_group(); draw(x, e, v); x.pop_group_to_source(); x.paint_with_alpha(alpha)
            x.restore()
    x.restore()
    side, lab = sc.get("side"), spec["labels"]
    if side in ("a", "b") and sc.get("badge", True):
        x.select_font_face(FONT, 0, cairo.FONT_WEIGHT_BOLD); x.set_font_size(22); half = x.text_extents(lab[side]).x_advance/2 + 11
        x.save(); x.translate(half+14 if side == "a" else W-half-14, 52); draw(x, {"type": "badge", "side": side, "text": lab[side]}, 0); x.restore()
    if side == "both":
        for s, cx in (("a", 90), ("b", 270)): text(x, lab[s], cx, 140, 30, s, INK, 5, maxw=150)
        line(x, [(180, 165), (180, 450)], dash=[7, 5])
    for w, a, b in sc["words"]:
        if a <= t < b:
            x.save(); x.translate(W/2, 510); k = 0.85 + 0.15*ease_back((t-a)/0.12); x.scale(k, k)
            text(x, w.upper(), 0, 0, 27, WHITE, INK, 6, maxw=W-40); x.restore()

# ---- timing, voice, sound
def word_times(say, start, dur):
    ws = say.split()
    wt = [len(w) + 2 + (3 if w[-1] in ".?!" else 1.5 if w[-1] in ",;:" else 0) for w in ws]
    t, out = start, []
    for w, k in zip(ws, wt):
        d = dur*k/sum(wt); out.append([w, t, t+d]); t += d
    return out

def norm(w): return re.sub(r"[^\w$]", "", w.lower())

def resolve(spec):
    for i, sc in enumerate(spec["scenes"]):
        for e in sc["elements"]:
            for key, dst, dflt in (("at", "_t", 0), ("until", "_end", 1e9)):
                v = e.get(key, dflt)
                if isinstance(v, str):
                    hit = [a for w, a, _ in sc["words"] if norm(w) == norm(v)]
                    if not hit: print(f"warning: scene {i+1}: '{v}' is not a word in its 'say' line", file=sys.stderr)
                    v = hit[0] if hit else dflt
                e[dst] = v

def digest(obj): return hashlib.sha1(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:16]

def synth(spec, model_dir, voiced, cache):
    tts = None
    if voiced:
        try:
            from kokoro_onnx import Kokoro
            tts = Kokoro(os.path.join(model_dir, "kokoro-v1.0.int8.onnx"), os.path.join(model_dir, "voices-v1.0.bin"))
        except Exception as ex:
            sys.exit(f"voice unavailable ({ex}). See SKILL.md setup, or pass --no-voice.")
    tracks = []
    for sc in spec["scenes"]:
        say, lead = sc.get("say", ""), sc.get("lead", 0.08)
        spoken = re.sub(r"\$(\d[\d,]*(?:\.\d+)?)( thousand| million| billion| trillion)?", r"\1\2 dollars", say)   # voices read "$5" as "dollar 5"
        if tts and say:
            key = dict(voice=spec.get("voice", "am_michael"), speed=spec.get("speed", 1.1), lang=spec.get("lang", "en-us"))
            f = os.path.join(cache, "voice_" + digest([spoken, key]) + ".npy")
            if os.path.exists(f): a = np.load(f)
            else:
                a, sr = tts.create(spoken, **key); assert sr == SR; np.save(f, a)
            loud = np.flatnonzero(np.abs(a) > 0.01)
            a = a[max(loud[0]-500, 0):loud[-1]+1500] if len(loud) else a
        else:
            a = np.zeros(int(SR*(len(say.split())/2.9 if say else 1.5)))
        speech = len(a)/SR
        sc["dur"] = round((lead + speech + sc.get("hold", 0.25))*FPS)/FPS
        sc["words"] = word_times(say, lead, speech) if say else []
        buf = np.zeros(int(round(sc["dur"]*SR)), np.float32)
        i = int(lead*SR); n = min(len(a), len(buf)-i); buf[i:i+n] = a[:n]
        tracks.append(buf)
    return tracks

def sfx(kind):
    t = np.arange(int(SR*.25))/SR
    if kind == "pop": return np.sin(2*np.pi*(500*t + 1500*t*t))*np.exp(-t*30)*.18
    if kind == "drop": return (np.sin(2*np.pi*90*t) + .3*np.random.default_rng(1).standard_normal(len(t))*np.exp(-t*40))*np.exp(-t*18)*.45
    if kind == "ding": return (np.sin(2*np.pi*1320*t) + np.sin(2*np.pi*1980*t)*.5)*np.exp(-t*14)*.14
    return np.random.default_rng(2).standard_normal(len(t))*np.sin(np.pi*t/.25)**2*.05   # whoosh

def music(n, bpm=80):
    """Original soft loop: I-vi-IV-V plucks plus a kick. No third-party audio."""
    out = np.zeros(n, np.float32); beat = int(SR*60/bpm)
    chords = [(261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)]
    t = np.arange(beat)/SR
    for b in range(n//beat):
        ch = chords[(b//4) % 4]
        s = np.sin(2*np.pi*ch[b % 3]*t)*np.exp(-t*5)*.5 + np.sin(2*np.pi*ch[0]/2*t)*np.exp(-t*2)*.35
        if b % 2 == 0: s = s + np.sin(2*np.pi*(60*t + 3*(1-np.exp(-t*30))))*np.exp(-t*14)*.6
        out[b*beat:(b+1)*beat] = s*np.minimum(t*200, 1)
    return out*0.11

def surface():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W*S, H*S); x = cairo.Context(s); x.scale(S, S)
    return s, x

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("-o", "--out", default="out.mp4"); ap.add_argument("--preview")
    ap.add_argument("--voice-model", default=os.path.expanduser("~/.cache/kokoro"))
    ap.add_argument("--budget", type=float, default=0, help="stop after N seconds; run again to resume")
    ap.add_argument("--no-voice", action="store_true"); ap.add_argument("--no-music", action="store_true")
    A = ap.parse_args()
    t0 = time.time(); spec = json.load(open(A.spec))
    cache = A.out + ".cache"; os.makedirs(cache, exist_ok=True)
    tracks = synth(spec, A.voice_model, not (A.no_voice or A.preview), cache); resolve(spec)
    if A.preview:
        n = len(spec["scenes"]); cols = min(n, 5); rows = math.ceil(n/cols)
        sheet = cairo.ImageSurface(cairo.FORMAT_ARGB32, cols*270, rows*480); c = cairo.Context(sheet)
        for i, sc in enumerate(spec["scenes"]):
            s, x = surface(); frame(x, spec, sc, sc["dur"]-0.02)
            c.save(); c.translate(i % cols*270, i//cols*480); c.scale(.25, .25); c.set_source_surface(s); c.paint(); c.restore()
            c.save(); c.translate(i % cols*270, i//cols*480); text(c, str(i+1), 14, 468, 18); c.restore()
        sheet.write_to_png(A.preview); print(A.preview); return
    audio = np.concatenate(tracks); pos = 0.0
    def add(t, s):
        i = int(t*SR); m = min(len(s), len(audio)-i)
        if m > 0: audio[i:i+m] += s[:m]
    for sc in spec["scenes"]:
        add(pos, sfx("whoosh"))
        for e in sc["elements"]:
            if e["_t"] > 0 and e.get("sfx", True):
                add(pos+e["_t"], sfx({"stamp": "drop", "check": "ding"}.get(e["type"], "pop")))
        pos += sc["dur"]
    if not A.no_music: audio += music(len(audio))
    audio = np.clip(audio/max(1, np.abs(audio).max()/.97), -1, 1)
    # one video segment per scene, cached, so long renders can resume
    code = digest(open(__file__).read()); segs = []
    for n, sc in enumerate(spec["scenes"]):
        seg = os.path.join(cache, f"seg_{digest([code, spec['labels'], sc])}.mp4"); segs.append(seg)
        if os.path.exists(seg): continue
        if A.budget and time.time() - t0 > A.budget:
            print(f"PARTIAL: {n}/{len(spec['scenes'])} scenes done. Run the same command again."); return
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W*S}x{H*S}", "-r", str(FPS),
            "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-f", "mp4", seg + ".part"], stdin=subprocess.PIPE)
        s, x = surface()
        for i in range(round(sc["dur"]*FPS)):
            frame(x, spec, sc, i/FPS); s.flush(); ff.stdin.write(bytes(s.get_data()))
        ff.stdin.close()
        if ff.wait(): sys.exit("ffmpeg failed")
        os.replace(seg + ".part", seg)
    wav, lst = os.path.join(cache, "audio.wav"), os.path.join(cache, "list.txt")
    with wave.open(wav, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((audio*32767).astype(np.int16).tobytes())
    open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in segs))
    if subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-c:v", "copy",
            "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "48000", "-c:a", "aac", "-shortest", "-movflags", "+faststart", A.out]).returncode:
        sys.exit("ffmpeg failed")
    print(f"{A.out}: {pos:.1f}s, {len(spec['scenes'])} scenes")

main()
