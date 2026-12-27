# social-export

A [Claude Code](https://code.claude.com) skill that turns one video, or a few pictures, into ready-to-post packages for seven social channels. You upload and paste. It never posts, logs in or messages for you.

Ask Claude something like:

> Export this trailer for YouTube, Instagram and X

You get a `Socials/` folder with one subfolder per channel:

```
Socials/
  YouTube/    video, Short, thumbnail, Short cover, captions, POST.md
  Instagram/  Reel, cover, 4:5 pictures, POST.md
  TikTok/     video, cover, POST.md
  Meta/       Facebook and Threads video, cover, pictures, captions, POST.md
  LinkedIn/   video, cover, captions, POST.md
  X/          video, cover, pictures, captions, POST.md
  Reddit/     video, cover, pictures, POST.md
```

Each `POST.md` holds the text to paste, written for that channel, with keywords, alt text, settings and posting steps.

## What it does

- **Tall versions that follow the subject.** Claude looks at a contact sheet of your video and picks a 9:16 crop for each shot.
- **Covers and pictures** cut to each channel's shape, with your title set inside the safe area.
- **Sound** brought to about -14 LUFS when the mix is far from it.
- **A checker** for video length, file size, character counts, hashtag counts, missing files and leftover placeholders.

## Requirements

- Claude Code
- Python 3.9 or newer
- [ffmpeg](https://ffmpeg.org) (with ffprobe)
- Pillow 10.1 or newer

```bash
brew install ffmpeg                          # Debian or Ubuntu: sudo apt install ffmpeg
python3 -m pip install --user "pillow>=10.1"
```

If pip says the environment is externally managed, install Pillow in a virtual environment and start Claude Code with it active.

Tested on macOS and Linux (Debian 12). Windows should work but has not been tested.

## Install

As a plugin, inside Claude Code:

```
/plugin marketplace add ReebAly/social-export
/plugin install social-export@social-export
```

Or copy the skill by hand:

```bash
git clone https://github.com/ReebAly/social-export.git
mkdir -p ~/.claude/skills
cp -R social-export/skills/social-export ~/.claude/skills/
```

## Use the script on its own

```bash
cd skills/social-export
python3 scripts/social.py look  video.mp4 --out /tmp/look   # facts, shot times, contact sheet
python3 scripts/social.py build plan.json                   # videos, covers, pictures
python3 scripts/social.py check path/to/Socials             # files and text against the limits
```

The plan format is in [SKILL.md](skills/social-export/SKILL.md).

## Channel limits

Limits live in [channels.json](skills/social-export/scripts/channels.json), with the date they were last checked. Channels change them often, so check anything that matters on the channel's own help pages. Corrections are welcome: include a link to the source.

## Test

```bash
python3 tests/smoke.py
```

It generates a short video, builds and checks all seven channels, and makes sure plans with mistakes are refused.

## License

[MIT](LICENSE)
