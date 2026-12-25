# Benchmarks

What has been measured, when, and what she still misses. A bar is written down before the test runs and never moved after. Sealed tests are never trained on or read by hand.

## What ships today

| Check | Score | Measured |
| --- | --- | --- |
| Picks the right tool, 420 sealed requests (the 1.5B picker, on Macs) | 94% | 2026-11-18 |
| Her tools do the right thing | 307 of 307 | 2026-12-23 |
| Her web version agrees with her | 318 of 318 | 2026-12-23 |
| Conversation tests | 27 of 27 | 2026-12-23 |
| Everyday questions answered, with Ollama | 62 of 65 (was 47) | 2026-09-21 |
| The same, with Apple's model and no Ollama (macOS 26 and later) | 64 of 65 (was 32), 1 scored wrong | 2026-12-25 |
| Confidently wrong answers, with Ollama | 0 (was 18) | 2026-09-21 |
| Questions about this project | 29 of 29 | 2026-09-22 |
| A job with several steps | 5.3 seconds (was minutes) | 2026-09-20 |
| Memory with no model loaded | 35 MB | 2026-12-23 |

The September rows need a Mac with 16 GB to run again.

## Writing code

`samantha code` gets 11 small jobs, three times each: fix a bug, or build a small app that passes hidden checks. These run an untrained open model inside her harness, so they measure the harness as much as the model.

| Setup | Runs passed | Measured |
| --- | --- | --- |
| Qwen3-4B | 28 of 33 | 2026-12-18 |
| Qwen3-4B, with a stricter terminal (not merged: it has to reach 28) | 27 of 33 | 2026-12-23 |

Both setups failed the word counter, which must count blank lines too, all three times. Ten terminal jobs are harder: 8 of 30 runs today, 12 of 30 with the stricter terminal.

Windows, Linux and Intel Macs with 4 GB of memory or more run the same 1.5B picker in another file format, from v10.27.0. Smaller computers use a 0.5B one from 2026-10-03, which got 395 of 484 unseen phrasings right (82%) and hasn't been run on the sealed requests.

## Three sizes

The installers pick a size by the computer's memory. All three were given the same 900 unseen phrasings on 2026-12-24, with no rules in front to help, which is why the 0.5B ones are lower than the 82% above.

| Picker | Computer | File | Right | Most memory it held, with no limit |
| --- | --- | --- | --- | --- |
| 1.5B | 4 GB or more | 861 MB | 792 of 900 (88%) | 1,551 MB |
| 0.5B | 2 to 4 GB | 531 MB | 591 of 900 (66%) | 766 MB |
| 0.5B, small | under 2 GB | 283 MB | 563 of 900 (63%) | 419 MB |

The 1.5B takes half to three quarters of a second a request on a four-core computer with no graphics card, and still runs with a hard limit of 1.5 GB. It keeps 43,674 of the model's word pieces, which costs two answers in 900 against the whole list and saves 180 MB. `.github/workflows/sizes.yml` makes and measures it.
With a hard limit of 350 MB the small one is still as fast, a quarter of a second a request. At 300 MB it takes six seconds.

The small one uses fewer bits per number and keeps 36,192 of the model's 151,936 word pieces: the commonest 20,000 and every one in her tools, code, docs and training phrasings. Keeping the commonest 32,000 alone got 411 right, so her own words matter. `eval/small.py` makes it, `.github/workflows/small.yml` measures it with a hard limit and no swap.

## Training, not shipped yet

| Bar | Needs | Best so far | Met |
| --- | --- | --- | --- |
| Knows when to call a tool (When2Call) | 75% | 72.2% | no |
| Calls the right function (BFCL) | 65%, and 5 points over the untrained model | 88.3%, untrained is 89.7% | no |
| 40 sealed coding tasks | 28 of 40 | 18 of 40, untrained | no |
| 30 sealed terminal jobs | 18 of 30 | not written yet | no |

## Run them yourself

`./gate.sh` runs the fast checks. The coding jobs run on GitHub every day (`code.yml`), and training runs on Kaggle (`train.yml`). The bars and why they were set are in the [roadmap](roadmap.md).
