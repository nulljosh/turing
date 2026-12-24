---
name: trailer
description: Cut the Turing trailer and the landing's hero loop from trailer/film, or record Samantha doing real things on a Mac. Use when the user asks to make, re-record or update the trailer or the hero loop.
---

# trailer

The trailer on turing.jaybulb.com is code: `trailer/film/film.js` draws every frame from real captures, and nothing in it is staged.

## Cut it

1. **Real screens** live in `trailer/film/shots/`. Film her on a website with `python3 trailer/film/record.py OUT NAME "open python.org, click Downloads and tell me the latest version"`. Windows and Linux come from everywhere.yml, the Mac and iPhone apps from apps.yml (`mac-shots`, `ios-shots`). Look at every picture before it goes in: no banners, no old dates, no personal files.
2. **Shots** are the `SHOTS` list in `film.js`, in beats of half a second. Change a length and `score.py` (`BEATS`, `VOICE`, the last hit) has to follow.
3. **Look first:** `trailer/film/render.py --stills folder 13 14.7 20.5` draws single frames in seconds.
4. **Render:** `trailer/film/score.py music.m4a`, then `trailer/film/render.py web/reel/trailer.mp4 music.m4a` (a minute and a half), then the poster `web/reel/trailer.jpg`.
5. **Hero loop:** `trailer/film/render.py --loop web/reel/hero-loop.mp4 music.m4a`, its poster `hero-loop.jpg`, and the by-second `CUES` in `web/hero.js`. The loop opens with the programs in `web/reel/code` (`--loop` puts them in front; `--code web/reel/hero-loop.mp4` does it to a loop that exists). A new one is recorded with `trailer/film/terminal.py` and written up in `docs/BUILT.md`.

Type is Samantha Sans, her voice is the ElevenLabs one in `film/voice/`, the art is CC0.

## Recording on a Mac instead

`bash trailer/take.sh` makes `~/dogfood` and waits. Every file a shot creates goes in there, by its full path. Press Return at the end and the folder is deleted, so never put anything you want to keep in it.
