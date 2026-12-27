---
name: social-export
description: Turns a project's video, trailer, demo or pictures into ready-to-post packages for LinkedIn, X, Instagram, YouTube, TikTok, Reddit and Meta (Facebook and Threads), all together. Asks which channels, then builds a Socials/ folder with one subfolder per channel holding the correctly sized video, cover, pictures and a POST.md with title, description, keywords, hashtags, alt text and settings. Use whenever the user wants to export, prepare, package, resize or write posts for social media, asks for "assets and post content", "social posts", "a Reel / Short / TikTok version", "a thumbnail and description", or wants to announce, launch or share a project online, even if they name only one channel or never say "export".
---

# Social export

Make every asset and every word the user needs to post on each channel, so posting is only uploading and pasting. Prepare; never post, upload, log in or message for them.

## 1. Ask which channels

If the user already named channels, or said "all", use those and don't ask. Otherwise ask before building anything, with `AskUserQuestion`, in one call. It takes at most four options a question, so use two multi-select questions:

- **"Which video channels?"** YouTube · Instagram · TikTok · All seven channels
- **"Which other channels?"** LinkedIn · X · Reddit · Meta (Facebook and Threads)

"All seven" wins over anything else ticked. While you're asking, look for what you'd otherwise have to ask later (step 2), and add a third question only for something that is truly missing and blocks the work, normally the link people should open or which of several videos to use. Without `AskUserQuestion`, ask the same thing in one short message and wait.

## 2. Gather the facts

Look in the project first: README, store or landing page text, earlier posts, trailers, thumbnails, captions, screenshots, brand fonts and colours. Work out:

- **The source video.** Use the highest-quality master, not a copy already compressed for another channel. A text-free version is best for tall crops, because titles get cut off.
- **What it is, who it's for, what it needs to run, and the link.**
- **Credits and rights:** music, sounds, models, fonts, AI help. If a licence is unknown, still build, but tell the user exactly which asset and where it appears.

Only claim what the project shows. Invented features, numbers, quotes or awards end up published under the user's name. Leave the user's email and private details out.

If there is no video, make the picture packages (`source` left out, `image` on each picture and cover) and tell the user which channels really want a video: YouTube, TikTok and Reels. Don't make a new film unless they ask.

## 3. Look at the video

```bash
python3 <skill>/scripts/social.py look <video> --out <temp folder>
```

This prints size, length, loudness and shot times, and makes `contact-sheet.jpg`. Open the sheet. Each frame has ten tick marks across its top (yellow is the middle), so you can read where the subject is as `x` from 0 to 1. A flash of light can show up as a cut, so a listed "shot" is not always a new one. Choose:

- **A tall crop for each shot.** Follow the subject. Where the picture has wide text, or two subjects far apart, use `"mode": "fit"`, which shows the whole picture on a blurred backdrop. Add `"zoom": 1.5` (with `x`) to enlarge it as far as the text allows; otherwise words end up tiny on a phone. Make the first shot a crop if you can. A whole video of `fit` looks lazy; a crop through someone's face or a title looks broken.
- **A cover** that reads at thumb size: one clear subject, calm space for the title.
- **4 to 8 pictures** that are sharp, different from each other, and tell the story in order. If the video has captions or titles burned in, pick moments without them, and don't also suggest uploading a captions file that repeats the same words.

## 4. Write the plan and build

Save the plan in a temp folder, not in `Socials/`.

```json
{
  "name": "short-project-name",
  "source": "/abs/path/master.mp4",
  "out": "/abs/path/project/Socials",
  "channels": ["YouTube", "Instagram", "X"],
  "captions": "/abs/path/captions.srt",
  "tall_source": "/abs/path/ready-made-vertical.mp4",
  "tall": {"segments": [
    {"from": 0, "to": 3.2, "x": 0.42},
    {"from": 3.2, "to": 6, "x": 0.3, "x_end": 0.6},
    {"from": 6, "to": 8, "mode": "fit", "zoom": 1.5, "x": 0.45}
  ]},
  "trim": {"X": [0, 60], "YouTube:short": [4, 40]},
  "cover": {
    "title": "PROJECT NAME", "subtitle": "One short line", "font": "/abs/font.ttf",
    "wide": {"time": 12.4, "x": 0.5, "place": "bottom"},
    "tall": {"time": 12.4, "x": 0.35}
  },
  "pictures": [{"time": 2.1, "x": 0.4}, {"image": "/abs/shot.png", "x": 0.5}],
  "pictures_for": {"X": [1, 2]}
}
```

- Only `name`, `out` and `channels` are always needed. Leave out what doesn't apply.
- `x` and `y` are the centre of the crop, as a fraction of the source. `x_end` glides there.
- Cut times come from `look`. `build` moves them onto the nearest frame.
- `pictures_for` chooses and orders pictures for one channel, counting from 1. X takes only four, so choose its best four.
- The same picture is cut 16:9 for X and Reddit and 4:5 for Instagram and Meta; `x` matters most for the 4:5 one.
- A trimmed video gets a short sound fade at each cut end.
- `tall_source` is a finished 9:16 video and replaces `tall`.
- Long titles wrap by themselves on tall covers; put `\n` in the title to choose the breaks.
- A cover or picture takes `time` (from the source) or `image`. If the image already has its title on it, set `"title": ""` inside that `wide` or `tall`.
- `"max_seconds": {"X": 14400}` lifts a limit for paid accounts, only if the user says they have one.

```bash
python3 <skill>/scripts/social.py build plan.json
```

`--only Instagram,TikTok` redoes some channels. Long or 4K sources take minutes, so run it in the background. Before building into a `Socials/` that already exists, look inside: videos, covers and pictures with the same names are replaced. Update an existing `POST.md` rather than overwriting the user's edits.

The result, with only the chosen channels:

```
Socials/
  YouTube/    <name>-youtube.mp4  <name>-short.mp4  thumbnail.jpg  short-cover.jpg  captions.srt  POST.md
  Instagram/  <name>-reel.mp4  cover.jpg  picture-1.jpg …  POST.md
  TikTok/     <name>-tiktok.mp4  cover.jpg  POST.md
  Meta/       <name>-facebook-threads.mp4  cover.jpg  picture-1.jpg …  captions.srt  POST.md
  LinkedIn/   <name>-linkedin.mp4  cover.jpg  captions.srt  POST.md
  X/          <name>-x.mp4  cover.jpg  picture-1.jpg …  captions.srt  POST.md
  Reddit/     <name>-reddit.mp4  cover.jpg  picture-1.jpg …  POST.md
```

## 5. Write each POST.md

Read [references/channels.md](references/channels.md) for the chosen channels: it has the headings each file needs, what to write under them, and the settings to list. Write each post for its channel. The same paragraph pasted seven times is the most common way this goes wrong.

## 6. Check with your own eyes

```bash
python3 <skill>/scripts/social.py check <project>/Socials
```

It checks lengths, sizes, that videos play through, text limits, hashtag counts, placeholders and missing files. Fix every `FIX` line. It cannot see, so also:

- run `look` on the finished tall video and open the sheet: no cut-off faces or words, no crop that jumps, nothing important in the bottom third or the right edge, where the app puts its buttons
- open every cover and picture: title readable when small, sharp, nothing cut off

## 7. Hand over

Tell the user, briefly:

- where the folder is, with a link to each channel's `POST.md`
- anything to do before posting (put the link in the bio, make a video public)
- what you could not check: how it sounds, and how each app shows it after compressing it
- rights or facts they need to confirm
- if the project is a git repository, that `Socials/` is large and best ignored; add it only if they agree

If `checked` in `scripts/channels.json` is more than six months old, or the user says a limit is wrong, look the limits up on the channels' own help pages and update that file and its date.
