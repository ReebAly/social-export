#!/usr/bin/env python3
"""Build and check a Socials/ folder: one ready-to-post package per channel.

  social.py look  <video> --out <folder>      facts, shot list and a contact sheet
  social.py build <plan.json> [--only X,TikTok]   videos, covers and pictures
  social.py check <Socials folder>            files and text against channels.json

Needs ffmpeg, ffprobe and Pillow. Text is drawn with Pillow because many ffmpeg
builds have no drawtext filter.
"""
import argparse, json, re, shutil, subprocess, sys, tempfile
from itertools import combinations
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit('Pillow is missing. Install it with: python3 -m pip install --user "pillow>=10.1"')

CHANNELS = json.loads((Path(__file__).parent / "channels.json").read_text(encoding="utf-8"))["channels"]
WIDE, TALL, POST = (1920, 1080), (1080, 1920), (1080, 1350)


def run(cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode:
        sys.exit(f"{cmd[0]} failed:\n{r.stderr[-1500:]}")
    return r


def probe(path):
    d = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]).stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    if not v:
        sys.exit(f"{path} has no video in it")
    w, h = v["width"], v["height"]
    rot = next((abs(int(s.get("rotation", 0))) for s in v.get("side_data_list", []) if "rotation" in s), 0)
    if rot in (90, 270):
        w, h = h, w
    n, m = v["avg_frame_rate"].split("/")
    return dict(w=w, h=h, fps=float(n) / float(m or 1), dur=float(d["format"]["duration"]),
                mb=int(d["format"]["size"]) / 1e6, codec=v["codec_name"], pix=v.get("pix_fmt"),
                audio=any(s["codec_type"] == "audio" for s in d["streams"]))


def loudness(path):
    err = run(["ffmpeg", "-hide_banner", "-i", path, "-vn", "-af", "loudnorm=I=-14:TP=-1:LRA=20:print_format=json",
               "-f", "null", "-"]).stderr
    d = json.loads(err[err.rindex("{"):err.rindex("}") + 1])
    return {k: float(d[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")}


# ---------- look ----------

def look(video, out):
    out.mkdir(parents=True, exist_ok=True)
    p = probe(video)
    err = run(["ffmpeg", "-hide_banner", "-i", video, "-an", "-vf", "scale=320:-2,select='gt(scene,0.1)',showinfo",
               "-f", "null", "-"]).stderr
    cuts = [0.0] + [float(t) for t in re.findall(r"pts_time:([\d.]+)", err)]
    cuts = [t for i, t in enumerate(cuts) if i == 0 or t - cuts[i - 1] > 0.2]
    # A long take still needs to be looked at every few seconds.
    ends, times = cuts[1:] + [p["dur"]], []
    for a, b in zip(cuts, ends):
        # Start, end and every couple of seconds between, to show how the subject moves.
        n, e = max(2, round((b - a) / 2) + 1), min(0.08, (b - a) / 4)
        times += [a + e + (b - a - 2 * e) * i / (n - 1) for i in range(n)]
    times = times[:: max(1, -(-len(times) // 80))]
    cell = 360 if p["w"] >= p["h"] else 200
    cells = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, t in enumerate(times):
            f = Path(tmp) / f"{i}.png"
            run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", 1, "-vf", f"scale={cell}:-2", f])
            if f.exists():
                cells.append((t, Image.open(f).convert("RGB")))
        cw, ch = cells[0][1].size
        cols = 4 if cw > ch else 7
        sheet = Image.new("RGB", (cols * (cw + 6), -(-len(cells) // cols) * (ch + 28)), "#111")
        d, font = ImageDraw.Draw(sheet), ImageFont.load_default(16)
        for i, (t, im) in enumerate(cells):
            x, y = (i % cols) * (cw + 6), (i // cols) * (ch + 28)
            sheet.paste(im, (x, y + 22))
            d.text((x + 4, y + 2), f"{t:.2f}s", fill="white", font=font)
            for g in range(1, 10):  # tenths across, for reading off "x"
                gx = x + cw * g // 10
                d.line([(gx, y + 22), (gx, y + (34 if g != 5 else 44))], fill="#ff0" if g == 5 else "#fff")
        sheet.save(out / "contact-sheet.jpg", quality=88)
    lu = loudness(video) if p["audio"] else None
    print(f"{p['w']}x{p['h']}, {p['fps']:.2f} fps, {p['dur']:.2f} s, {p['mb']:.0f} MB, {p['codec']}")
    print(f"sound: {lu['input_i']:.1f} LUFS, peak {lu['input_tp']:.1f} dB" if lu else "sound: none")
    print("shots:", ", ".join(f"{a:.3f}-{b:.3f}" for a, b in zip(cuts, ends)))
    print("channels this length does not fit without a trim:",
          ", ".join(n for n, c in CHANNELS.items() if p["dur"] > c["max_seconds"]) or "none")
    print("sheet:", out / "contact-sheet.jpg")


# ---------- pictures ----------

def fill(im, size, x=0.5, y=0.5):
    """Scale to cover, then crop around the point x,y (0 to 1)."""
    w, h = size
    k = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * k)), max(h, round(im.height * k))), Image.LANCZOS)
    left = min(max(round(im.width * x - w / 2), 0), im.width - w)
    top = min(max(round(im.height * y - h / 2), 0), im.height - h)
    return im.crop((left, top, left + w, top + h))


def source_image(spec, video, tmp):
    if spec.get("image"):
        return Image.open(Path(spec["image"]).expanduser()).convert("RGB")
    if video is None:
        sys.exit("A picture needs an \"image\" when the plan has no source video")
    f = Path(tmp) / f"at-{spec['time']}.png"
    run(["ffmpeg", "-y", "-v", "error", "-ss", spec["time"], "-i", video, "-frames:v", 1, f])
    if not f.exists():
        sys.exit(f"There is no frame at {spec['time']} s")
    return Image.open(f).convert("RGB")


def load_font(path, size):
    for p in [path, "/System/Library/Fonts/Avenir Next.ttc", "/System/Library/Fonts/Helvetica.ttc",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]:
        if p and Path(p).expanduser().exists():
            return ImageFont.truetype(str(Path(p).expanduser()), size)
    return ImageFont.load_default(size)


def fit_text(path, text, width, size, most):
    """The biggest type that fits, trying one to `most` lines. "\\n" in the text decides instead."""
    def sized(lines):
        n = size
        while n > 20 and max(load_font(path, n).getlength(x) for x in lines) > width:
            n -= 2
        return n
    if "\n" in text:
        return text.split("\n"), sized(text.split("\n"))
    words, best = text.split(), None
    for n in range(1, min(most, len(words)) + 1):
        for cuts in combinations(range(1, len(words)), n - 1):
            e = [0, *cuts, len(words)]
            lines = [" ".join(words[a:b]) for a, b in zip(e, e[1:])]
            got = sized(lines)
            if best is None or got > best[1] * 1.15:
                best = lines, got
    return best


def add_title(im, c):
    """Title and subtitle over a soft dark band. Tall covers keep the text inside the
    centre 3:4 area, because profile grids crop to it."""
    if not c.get("title"):
        return im
    w, h = im.size
    tall = h > w
    rows = []  # text, font, colour, line height
    for text, font, width, size, most, colour in (
            (c["title"], c.get("font"), 0.86, 0.09 if tall else 0.17, 3 if tall else 1, c.get("colour", "white")),
            (c.get("subtitle"), c.get("subfont") or c.get("font"), 0.80, 0.03 if tall else 0.055, 2 if tall else 1,
             c.get("subcolour", "white"))):
        if text:
            lines, n = fit_text(font, text, w * width, int(h * size), most)
            f = load_font(font, n)
            rows += [(x, f, colour, int(n * 1.15)) for x in lines]
    total = sum(r[3] for r in rows)
    y = int(h * (0.17 if tall else 0.07)) if c.get("place") == "top" else int(h * (0.79 if tall else 0.93)) - total
    mid, reach = y + total / 2, total * 0.5 + h * 0.08
    band = Image.new("L", (1, h))
    for i in range(h):
        k = max(0.0, 1 - abs(i - mid) / reach)
        band.putpixel((0, i), int(170 * min(1, k * 1.6)))
    im = Image.composite(Image.new("RGB", im.size, "black"), im, band.resize(im.size))
    d = ImageDraw.Draw(im)
    for text, f, colour, line in rows:
        d.text((w / 2, y), text, font=f, fill=colour, anchor="ma")
        y += line
    return im


def save_jpg(im, path, max_mb=1.9):
    for q in (93, 88, 82, 75, 65):
        im.save(path, quality=q, optimize=True, subsampling=0 if q > 85 else 2)
        if path.stat().st_size < max_mb * 1e6:
            return


# ---------- video ----------

def steps(segs, key, default, t0=0.0):
    """A nested ffmpeg if() that holds one value per segment and can glide to "x_end"."""
    expr = str(default)
    for s in reversed(segs):
        a, b = s["from"] - t0, s["to"] - t0
        v0 = s.get(key, default)
        v1 = s.get(key + "_end", v0)
        val = f"{v0}" if v0 == v1 else f"({v0}+({v1 - v0:.5f})*clip((t-{a:.4f})/{b - a:.4f},0,1))"
        expr = f"if(between(t,{a:.4f},{b - 0.0001:.4f}),{val},{expr})"
    return expr


def snap(segs, fps):
    """Move each edge onto the nearest frame, less a quarter frame, so a typed 24.37
    for a cut at 24.3667 still changes the crop on the cut."""
    def f(t):
        return max(0.0, (round(t * fps) - 0.25) / fps)
    return [{**s, "from": f(s["from"]), "to": f(s["to"]) if s["to"] < 1e5 else s["to"]} for s in segs]


def tall_filter(p, tall, t0):
    """Each stretch either crops around x ("crop") or keeps the whole picture on a
    blurred backdrop ("fit"). Anything not listed is kept whole."""
    W, H = TALL
    segs = snap(tall.get("segments", []), p["fps"])
    if segs and segs[-1]["to"] > p["dur"] - 0.1:
        segs[-1]["to"] = p["dur"] + 1
    crops = [s for s in segs if s.get("mode", "crop") == "crop"]
    cover, whole = "force_original_aspect_ratio=increase", "force_original_aspect_ratio=decrease"
    fit = (f"split[b][f];[b]scale=270:480:{cover},crop=270:480,gblur=sigma=45,eq=brightness=-0.16,scale={W}:{H}[bb];"
           f"[f]scale={W}:{H}:{whole}:flags=lanczos[ff];[bb][ff]overlay=(W-w)/2:(H-h)/2")
    def on(group):
        return "+".join(f"between(t,{s['from'] - t0:.4f},{s['to'] - t0 - 0.0001:.4f})" for s in group)
    layers = []  # filter for the layer, when it shows
    for z in sorted({s.get("zoom", 1) for s in segs if s.get("mode") == "fit"} - {1}):
        group = [s for s in segs if s.get("mode") == "fit" and s.get("zoom", 1) == z]
        x = steps(group, "x", 0.5, t0)
        layers.append((f"crop=w='iw/{z}':h='min(ih,iw/{z}*{H}/{W})':x='clip(iw*({x})-ow/2,0,iw-ow)':y='(ih-oh)/2',"
                       f"scale={W}:-2:flags=lanczos", on(group)))
    if crops:
        x = steps(crops, "x", 0.5, t0)
        layers.append((f"crop=w='min(iw,ih*{W}/{H})':h='min(ih,iw*{H}/{W})':x='clip(iw*({x})-ow/2,0,iw-ow)':y='(ih-oh)/2',"
                       f"scale={W}:{H}:flags=lanczos", on(crops)))
    if not layers:
        return fit
    n = len(layers)
    out = f"split={n + 1}[p]" + "".join(f"[q{i}]" for i in range(n)) + f";[p]{fit}[o0]"
    for i, (f, when) in enumerate(layers):
        out += f";[q{i}]{f}[l{i}];[o{i}][l{i}]overlay=(W-w)/2:(H-h)/2:enable='{when}'" + (f"[o{i + 1}]" if i < n - 1 else "")
    return out


def encode(src, out, p, shape, limit, trim, tall, lu):
    a, b = trim or (0, p["dur"])
    dur = b - a
    top = 60 if shape == "4k" else 30
    fps = p["fps"] if p["fps"] <= top + 0.1 else p["fps"] / 2 if abs(p["fps"] / 2 - top) < 1 else top
    if shape == "tall":
        vf = tall_filter(p, tall, a)
    elif shape == "4k":  # the source size, never enlarged, at most 3840 on the long side
        vf = "scale='if(gt(iw,ih),min(iw,3840),-2)':'if(gt(iw,ih),-2,min(ih,3840))':flags=lanczos"
    else:
        vf = f"scale={WIDE[0]}:{WIDE[1]}:force_original_aspect_ratio=decrease:flags=lanczos,pad={WIDE[0]}:{WIDE[1]}:-1:-1"
    rate = {"wide": 16, "tall": 16, "4k": 70 if max(p["w"], p["h"]) > 2000 else 24}[shape]
    rate = min(rate, limit["max_mb"] * 0.9 * 8 / dur)
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", a, "-t", dur, "-i", src, "-filter_complex",
           f"[0:v]fps={fps:.5f},{vf},setsar=1,format=yuv420p[v]", "-map", "[v]"]
    if p["audio"]:
        cmd += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2"]
        af = []
        # Channels play at about -14 LUFS. Leave a mix that is already close exactly as it is.
        if lu and abs(lu["input_i"] + 14) > 1.5 and lu["input_i"] > -60:
            af.append("loudnorm=I=-14:TP=-1:LRA=20:linear=true:measured_I={input_i}:measured_TP={input_tp}:"
                      "measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}".format(**lu))
        if a > 0.05:
            af.append("afade=t=in:d=0.12")
        if b < p["dur"] - 0.05:
            af.append(f"afade=t=out:st={max(0, dur - 0.5):.3f}:d=0.5")
        if af:
            cmd += ["-af", ",".join(af)]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-maxrate", f"{rate:.2f}M", "-bufsize", f"{rate * 2:.2f}M",
            "-profile:v", "high", "-g", round(fps * 2), "-color_primaries", "bt709", "-color_trc", "bt709",
            "-colorspace", "bt709", "-movflags", "+faststart", out]
    run(cmd)


def clone(a, b):
    """On macOS a clone takes no extra space, so every folder can hold its own copy."""
    b.unlink(missing_ok=True)
    if sys.platform != "darwin" or subprocess.run(["cp", "-c", a, b], capture_output=True).returncode:
        shutil.copyfile(a, b)


def shift_srt(text, a, b):
    def sec(s):
        h, m, r = s.replace(",", ".").split(":")
        return int(h) * 3600 + int(m) * 60 + float(r)

    def fmt(t):
        ms = round(t * 1000)
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "").strip()):
        m = re.search(r"([\d:,.]+)\s*-->\s*([\d:,.]+)[^\n]*\n(.*)", block, re.S)
        if m and sec(m[2]) > a and sec(m[1]) < b:
            out.append(f"{len(out) + 1}\n{fmt(max(sec(m[1]), a) - a)} --> {fmt(min(sec(m[2]), b) - a)}\n{m[3].strip()}\n")
    return "\n".join(out)


def check_stills(plan, names, p):
    """Stop on a wrong picture number, time, image or font before any video is made.
    `p` is the video the stills are taken from, or None."""
    def look_at(what, spec):
        if spec.get("image"):
            if not Path(spec["image"]).expanduser().is_file():
                sys.exit(f"{what}: there is no image at {spec['image']}")
        elif "time" not in spec:
            sys.exit(f"{what} needs a \"time\" or an \"image\"")
        elif p is None:
            sys.exit(f"{what} needs an \"image\", because the plan has no source video")
        elif not 0 <= spec["time"] < p["dur"]:
            sys.exit(f"{what} is at {spec['time']} s, but the video is {p['dur']:.2f} s long")

    pictures = plan.get("pictures", [])
    for c in names:
        if not CHANNELS[c].get("pictures"):
            continue
        for n in plan.get("pictures_for", {}).get(c, []):
            if not 1 <= n <= len(pictures):
                sys.exit(f"\"pictures_for\" asks for picture {n} for {c}, but the plan has {len(pictures)}. Count from 1.")
        for i, s in enumerate(pictures):
            look_at(f"Picture {i + 1}", s)
    cover = plan.get("cover", {})
    for kind in sorted({k for c in names for k in CHANNELS[c]["covers"]}):
        spec = {**cover, **cover.get(kind, {})}
        if spec.get("image") or "time" in spec:
            look_at(f"The {kind} cover", spec)
            for key in ("font", "subfont"):
                if spec.get(key) and not Path(spec[key]).expanduser().is_file():
                    sys.exit(f"The {kind} cover: there is no font at {spec[key]}. Correct \"{key}\", or leave it out for a default.")


def build(plan_path, only):
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    name, out = plan["name"], Path(plan["out"]).expanduser()
    names = [c for c in plan["channels"] if not only or c in only]
    bad = [c for c in names if c not in CHANNELS]
    if bad:
        sys.exit(f"Unknown channel {bad}. Use: {', '.join(CHANNELS)}")
    src = Path(plan["source"]).expanduser() if plan.get("source") else None
    tall_src = Path(plan["tall_source"]).expanduser() if plan.get("tall_source") else None
    p = probe(src) if src else None
    tp = probe(tall_src) if tall_src else None
    tall_only = bool(p and p["h"] > p["w"])
    trims = plan.get("trim", {})

    # Refuse before spending minutes on encoding.
    check_stills(plan, names, p or tp)
    jobs = []
    for c in names:
        for v in CHANNELS[c]["videos"] if (src or tall_src) else []:
            use_tall = v["shape"] == "tall" and tall_src
            s, q = (tall_src, tp) if use_tall else (src, p)
            if s is None:
                continue
            shape = v["shape"]
            if tall_only and shape == "wide":
                shape = "tall"
            if tall_only and v["shape"] == "4k" and q["dur"] <= 180:
                continue  # YouTube files a tall video of up to 3 minutes as a Short anyway
            trim = trims.get(f"{c}:{v['file']}") or trims.get(c)
            limit = {**CHANNELS[c], **v}
            dur = trim[1] - trim[0] if trim else q["dur"]
            if dur > limit["max_seconds"] + 0.05:
                if v.get("optional"):
                    print(f"{c}: no {v['file']} video, because {dur:.0f} s is over {limit['max_seconds']} s")
                    continue
                sys.exit(f"{c} takes {limit['max_seconds']} s and this is {dur:.0f} s. Add \"trim\": {{\"{c}\": [start, end]}} "
                         f"or, if the account allows longer, \"max_seconds\": {{\"{c}\": n}} to the plan.")
            if trim and trim[1] > q["dur"] + 0.05:
                sys.exit(f"The trim for {c} ends after the video does ({q['dur']:.2f} s)")
            jobs.append((c, v["file"], s, q, shape, limit, trim, use_tall))

    lus, done = {}, {}
    for c, file, s, q, shape, limit, trim, ready in jobs:
        dest = out / c / f"{name}-{file}.mp4"
        dest.parent.mkdir(parents=True, exist_ok=True)
        if s not in lus:
            lus[s] = loudness(s) if q["audio"] else None
        rate_cap = limit["max_mb"] * 0.9 * 8 / ((trim[1] - trim[0]) if trim else q["dur"])
        key = (s, shape, tuple(trim or ()), min(rate_cap, 70 if shape == "4k" else 16))
        if key in done:
            clone(done[key], dest)
        else:
            encode(s, dest, q, shape, limit, trim, {} if ready else plan.get("tall", {}), lus[s])
            done[key] = dest
        print(f"{dest}  {dest.stat().st_size / 1e6:.0f} MB", flush=True)
        if plan.get("captions") and CHANNELS[c].get("captions") and file != "short":
            text = Path(plan["captions"]).expanduser().read_text(encoding="utf-8")
            a, b = trim or (0, q["dur"])
            (dest.parent / "captions.srt").write_text(shift_srt(text, a, b), encoding="utf-8")

    with tempfile.TemporaryDirectory() as tmp:
        cover = plan.get("cover", {})
        for c in names:
            folder = out / c
            folder.mkdir(parents=True, exist_ok=True)
            for kind, file in CHANNELS[c]["covers"].items():
                need = CHANNELS[c].get("cover_needs", {}).get(kind)
                if need and (src or tall_src) and not (folder / f"{name}-{need}.mp4").exists():
                    print(f"{c}: no {file}, because there is no {need} video")
                    continue
                # A tall video wants a tall cover, wherever it is posted.
                size = TALL if tall_only or kind == "tall" else WIDE
                spec = {**cover, **cover.get(kind, {})}
                if not (spec.get("image") or "time" in spec):
                    continue
                im = fill(source_image(spec, src or tall_src, tmp), size, spec.get("x", 0.5), spec.get("y", 0.5))
                save_jpg(add_title(im, spec), folder / file)
            pics = CHANNELS[c].get("pictures")
            chosen = plan.get("pictures", []) if pics else []
            if c in plan.get("pictures_for", {}):
                chosen = [chosen[n - 1] for n in plan["pictures_for"][c]]
            if pics and len(chosen) > pics["max"]:
                print(f"{c}: only the first {pics['max']} of {len(chosen)} pictures. Choose with \"pictures_for\"")
            for i, s in enumerate(chosen[: pics["max"]] if pics else []):
                size = {"wide": WIDE, "post": POST}[pics["shape"]]
                save_jpg(fill(source_image(s, src or tall_src, tmp), size, s.get("x", 0.5), s.get("y", 0.5)),
                         folder / f"picture-{i + 1}.jpg")
            print(f"{folder}  " + ", ".join(sorted(f.name for f in folder.iterdir() if f.suffix == ".jpg")))
    if src and not tall_src and not tall_only and p["h"] < 1900 and any(j[4] == "tall" for j in jobs):
        print(f"note: tall crops are enlarged {1920 / p['h']:.1f} times from a {p['h']}-line source, so they will look softer")


# ---------- check ----------

def x_length(t):
    """X counts any link as 23 and emoji or wide characters as 2."""
    t = re.sub(r"https?://\S+", "x" * 23, t)
    t = re.sub(r"[\ufe0f\u200d]", "", t)
    return sum(1 if ord(ch) <= 4351 or 8192 <= ord(ch) <= 8205 or 8208 <= ord(ch) <= 8223 or 8242 <= ord(ch) <= 8247
               else 2 for ch in t)


def fields(md):
    """Every "## Heading" followed by a fenced block is text to paste."""
    return re.findall(r"^#{2,3} +([^\n]+)\n(?:(?!#{1,3} |```)[^\n]*\n)*?```[^\n]*\n(.*?)\n?^```", md, re.M | re.S)


def check(folder):
    bad = 0

    def say(ok, text):
        nonlocal bad
        bad += not ok
        print(("ok    " if ok else "FIX   ") + text)
    found = [c for c in CHANNELS if (folder / c).is_dir()]
    if not found:
        sys.exit(f"No channel folders in {folder}")
    for c in found:
        d, rule = folder / c, CHANNELS[c]
        print(f"\n{c}")
        vids = sorted(d.glob("*.mp4"))
        for v in vids:
            p = probe(v)
            r = {**rule, **next((x for x in rule["videos"] if v.stem.endswith("-" + x["file"])), {})}
            dec = subprocess.run(["ffmpeg", "-v", "error", "-i", str(v), "-f", "null", "-"], capture_output=True, text=True,
                                 encoding="utf-8", errors="replace").stderr
            say(not dec and p["dur"] <= r["max_seconds"] + 0.05 and p["mb"] <= r["max_mb"] and p["codec"] == "h264",
                f"{v.name}: {p['w']}x{p['h']}, {p['dur']:.1f} s of {r['max_seconds']}, {p['mb']:.0f} MB of {r['max_mb']}, "
                f"{'plays through' if not dec else 'DAMAGED'}{'' if p['audio'] else ', no sound'}")
        if not vids:
            print("note  no video")
        for kind, f in rule["covers"].items():
            need = rule.get("cover_needs", {}).get(kind)
            if need and vids and not any(v.stem.endswith("-" + need) for v in vids):
                continue
            say((d / f).exists(), f"{f}" + (f": {Image.open(d / f).size[0]}x{Image.open(d / f).size[1]}, "
                f"{(d / f).stat().st_size / 1e6:.1f} MB" if (d / f).exists() else " is missing"))
        md = d / "POST.md"
        if not md.exists():
            say(False, "POST.md is missing")
            continue
        text = md.read_text(encoding="utf-8")
        hold = re.findall(r"\[[A-Z][A-Z .'_-]{3,}\]|\bTODO\b|<link>|example\.com|lorem ipsum", text)
        if hold:
            say(False, f"POST.md still has a placeholder: {hold[0]}")
        for ref in re.findall(r"`([\w.-]+\.(?:mp4|jpg|png|srt))`", text):
            if not (d / ref).exists():
                say(False, f"POST.md names {ref}, which is not in the folder")
        got = fields(text)
        for want in rule["fields"]:
            hits = [(h, b) for h, b in got if h.lower().startswith(want["name"].lower())]
            if not hits and not want.get("optional"):
                say(False, f"POST.md has no \"## {want['name']}\" with a text block")
            for h, b in hits:
                n = x_length(b) if c == "X" else len(b.encode()) if want.get("bytes") else len(b)
                tags = len(re.findall(r"(?<![\w&])#\w+", b))
                say(0 < n <= want["max"], f"{h}: {n} of {want['max']} characters")
                if tags > rule.get("max_hashtags", 99):
                    say(False, f"{h}: {tags} hashtags, at most {rule['max_hashtags']}")
                if want.get("no") and re.search(want["no"], b):
                    say(False, f"{h}: {want['why']}")
    print(f"\n{bad} to fix" if bad else "\nAll good")
    sys.exit(bool(bad))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("look"); a.add_argument("video", type=Path); a.add_argument("--out", type=Path, required=True)
    a = sub.add_parser("build"); a.add_argument("plan"); a.add_argument("--only", default="")
    a = sub.add_parser("check"); a.add_argument("folder", type=Path)
    o = ap.parse_args()
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            sys.exit(f"{tool} is missing. Mac: brew install ffmpeg. Debian or Ubuntu: sudo apt install ffmpeg. "
                     "Windows: winget install ffmpeg")
    if o.cmd == "look":
        look(o.video, o.out)
    elif o.cmd == "build":
        _limits = json.loads(Path(o.plan).read_text(encoding="utf-8")).get("max_seconds", {})
        for ch, n in _limits.items():
            CHANNELS[ch]["max_seconds"] = n
        build(o.plan, [s for s in o.only.split(",") if s])
    else:
        check(o.folder)
