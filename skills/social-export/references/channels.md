# What each channel needs

Contents: writing for all channels · YouTube · Instagram · TikTok · Meta · LinkedIn · X · Reddit

## Writing for all channels

- First line: the most interesting true thing. Not "Excited to announce".
- Say what it is, what it costs, and what device it needs, in plain words.
- One ask per post: play, watch, try or answer a question.
- Match the project's own voice. Emoji only if the user uses them or the channel suits them, and few.
- Disclose AI help if the project used it, and credit what the licences require. Several channels also have an AI label switch: list it under Settings and say what it covers. These switches are aimed at realistic-looking AI pictures, video or voices, so a game or cartoon often doesn't need one; say so and let the user decide.
- Keywords: words people would really type, most specific first.

**Format of POST.md.** Put every piece of text to paste under a `## Heading` that starts with the exact name given below, in its own fenced `text` block, so it copies cleanly and `social.py check` can count it. Name files in backticks. Then add `## Keywords` (a comma list), `## Alt text` (one plain sentence for the cover and each picture) and `## Settings` (a table of field and value). End with `## How to post`: short numbered steps, in order.

## YouTube

Headings: `Title`, `Description`, `Tags`, and if there is a Short `Short title` and `Short description` (one or two lines and the link); `Pinned comment` is optional.

- Title: up to 100 characters, but the first 60 to 70 are what people see. Lead with the hook or the name. Offer two other titles as a list outside the text block.
- Description: hook and link in the first two lines, because the rest is folded. Then what it is, features, requirements, credits, and up to three hashtags at the end. Add chapters only for videos with real sections: the first at 0:00, at least three, each 10 seconds or more.
- Tags: commas, no `#`, 500 characters in total. They matter little; include misspellings of the name.
- Settings: thumbnail, subtitles file, category, audience (made for kids or not), altered content, visibility (Unlisted first, then Public once it has finished processing).
- A square or tall video of up to 3 minutes becomes a Short by itself.

## Instagram

Headings: `Reel caption`, and with pictures `Carousel caption`.

- Only about the first 125 characters show. Links can't be tapped, so write "link in bio" and make adding the bio link the first step in How to post.
- Up to five hashtags, specific over huge.
- Cover: the profile grid shows only the middle 3:4 part. The title is already placed inside it.
- Add a Story step: share the Reel with a Link sticker, whose text you suggest.
- Post the carousel a day or two after the Reel.
- Reels over 3 minutes are shown to fewer new people.

## TikTok

Heading: `Caption`.

- Write it the way people search: name the kind of thing it is in the first line. Three to five hashtags.
- The first second decides. If the video opens slowly, use a `trim` that starts on the strongest shot, or suggest one.
- Links don't work in captions. A bio link may need a business account or enough followers.
- Settings: cover, who can see it, AI-generated content switch, and music rights. A business account can only use TikTok's commercial sounds, but the video's own sound is fine if the user has the rights.
- Sent through a scheduling tool, the limit is 2,200 characters, which is what the check uses.

## Meta (Facebook and Threads)

Headings: `Facebook post`, `Threads post`, optional `Threads reply`.

- Facebook: two or three short paragraphs, link included. Videos are shown as Reels. One to three hashtags or none.
- Threads: 500 characters, conversational, better as a question or a small story than an announcement. One topic tag, chosen in the app: name it under Settings.
- The folder's one tall video fits both. Threads takes up to 5 minutes; for a longer Facebook-only video, raise `max_seconds`.

## LinkedIn

Headings: `Post`, optional `First comment`.

- About the first 200 characters show before "see more". Open with what was learned, solved or built, then how, then the link and a question. First person, short paragraphs.
- Up to three hashtags.
- Upload from a computer to add the cover and the captions file. Upload the 1080p file here: a 4K one came out pixelated after LinkedIn's own compression.
- Choose Keywords for the post's reader: their role and their problem.

## X

Headings: `Main post`, `Reply 1`, `Reply 2` and so on.

- 280 characters each. A link counts as 23 and an emoji as 2.
- Main post: video and hook. Put the link in Reply 1. Use the pictures in a later reply. One or two hashtags at most.
- Offer a shorter main post as a choice, under `Main post, shorter`.
- Free accounts: 140 seconds of video.

## Reddit

Headings: `Title`, `First comment`.

- People here dislike adverts. Write as the maker talking to other people who make or enjoy this: what you built, one interesting problem, one real question. No hashtags, no slogans, hardly any emoji.
- Title: plain and specific, ideally under 100 characters. Offer one for makers (`Title`) and one for players or users (`Title for players`).
- First comment: link, how it was made, AI use, limits you know about, and what feedback you want.
- Suggest three to five fitting subreddits under `## Where to post`, with the title that suits each. Rules on self-promotion, flair, account age and AI work differ and change, so check each one's rules now if you can reach them; otherwise tell the user to read them first. Post to one at a time, never word for word the same.
- The cover is for picture or link posts; Reddit picks its own frame for video.
