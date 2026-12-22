---
name: trailer
description: Record and cut the Turing trailer (Samantha doing real things on this Mac) and leave no test files behind. Use when the user asks to make, re-record or update the trailer or the landing's hero loop.
---

# trailer

A short film of real things she did on this Mac, narrated by her. Nothing staged, nothing faked.

## Take

1. In a terminal at the repo root, run `bash trailer/take.sh`. It makes `~/dogfood` and waits.
2. Record her. Every file a shot creates goes in `~/dogfood`: say the full path (`~/dogfood/today.py`), never the Desktop or Documents. Save the footage and the finished trailer somewhere else.
3. Cut the trailer and watch it through.
4. Press Return. `~/dogfood` and everything in it is deleted.

Never put anything you want to keep in `~/dogfood`.

## Check the footage

- No test files on the desktop.
- No error replies on screen, such as a missing model.

## Hero loop

`web/reel/hero-loop.mp4` and its poster `hero-loop.jpg` are the trailer with the title cards and captions cut and only her screen kept. After a new cut, update the by-second timings in `web/hero.js` and the `#t=start,end` of each ability card in `web/index.html`.
