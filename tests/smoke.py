#!/usr/bin/env python3
"""Runs look, build and check on a generated 6 second video, for all seven channels.

  python3 tests/smoke.py
"""
import json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "skills" / "social-export" / "scripts"
SCRIPT = ROOT / "social.py"
CHANNELS = json.loads((ROOT / "channels.json").read_text(encoding="utf-8"))["channels"]


def social(*args, expect=0):
    r = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != expect:
        sys.exit(f"social.py {args[0]} returned {r.returncode}, expected {expect}\n{r.stdout}\n{r.stderr}")
    return r.stdout


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    video, out = tmp / "master.mp4", tmp / "Socials"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=6",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=6", "-pix_fmt", "yuv420p", "-shortest", str(video)], check=True)
    (tmp / "captions.srt").write_text("1\n00:00:01,000 --> 00:00:03,000\nHéllo 👋\n", encoding="utf-8")
    social("look", video, "--out", tmp / "look")
    assert (tmp / "look" / "contact-sheet.jpg").exists()

    plan = {
        "name": "demo", "source": str(video), "out": str(out), "channels": list(CHANNELS),
        "captions": str(tmp / "captions.srt"),
        "tall": {"segments": [{"from": 0, "to": 3, "x": 0.3, "x_end": 0.6},
                              {"from": 3, "to": 6, "mode": "fit", "zoom": 1.5, "x": 0.5}]},
        "trim": {"X": [1, 5]},
        "cover": {"title": "DEMO PROJECT", "subtitle": "One short line", "wide": {"time": 2}, "tall": {"time": 2}},
        "pictures": [{"time": 1}, {"time": 4, "x": 0.4}],
    }
    (tmp / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    social("build", tmp / "plan.json")

    social("check", out, expect=1)  # no POST.md yet, so it has to complain

    for name, rule in CHANNELS.items():
        posts = [f"## {f['name']}\n\n```text\nA short héllo 👋\n```\n" for f in rule["fields"]]
        (out / name / "POST.md").write_text("\n".join(posts), encoding="utf-8")
    social("check", out)
    assert "Héllo 👋" in (out / "X" / "captions.srt").read_text(encoding="utf-8")

print(f"All {len(CHANNELS)} channels built and checked")
