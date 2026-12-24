---
license: apache-2.0
language: en
base_model: Qwen/Qwen2.5-1.5B-Instruct
library_name: mlx
pipeline_tag: text-generation
tags: [mlx, tool-calling, on-device]
---

# Samantha hands, 1.5B (MLX)

The model that picks Samantha's tools on a Mac, from [Turing](https://github.com/nulljosh/turing) v__VERSION__, a small, private AI that lives on your computer. You ask in plain words; this model chooses which of her tools to run and with what. It is Qwen2.5-1.5B-Instruct, trained on free Kaggle GPUs and stored in 4 bits: about 850 MB.

Try her in your browser: [turing.jaybulb.com](https://turing.jaybulb.com). Windows and Linux use the smaller [0.5B file](https://huggingface.co/trommatic/samantha-hands-gguf).

## Run it

Download the [Mac app](https://github.com/nulljosh/turing/releases/download/mac-app/SamanthaGUI.zip). It fetches this model by itself, on a Mac with Apple silicon and 16 GB of memory.

## Measured

- Right tool on 94% of 420 sealed requests she never trained on (2026-11-18).
- A guard then refuses a pick that doesn't fit your words.

Every score, with the misses, is in [Benchmarks](https://github.com/nulljosh/turing/blob/main/docs/BENCHMARKS.md).

## Limits

She picks tools. She doesn't reason, do hard math or write code like a big model. Anything that writes, sends or deletes asks you first in her app; this model alone has no such check, so add one.
