---
license: apache-2.0
base_model: Qwen/Qwen2.5-0.5B-Instruct
tags: [gguf, tool-calling, llama.cpp, on-device]
---

# Samantha hands (GGUF)

Samantha's tool picker from [Turing](https://github.com/nulljosh/turing) v__VERSION__, a small AI that lives on your computer. You ask in plain words; this model picks which of her tools to run and with what. It is Qwen2.5-0.5B-Instruct with a LoRA, fused and quantized to Q8_0: 506 MB. Windows and Linux use this one. Macs use the stronger [1.5B picker](https://huggingface.co/trommatic/samantha-hands-1.5b-mlx).

Try her in your browser: [turing.jaybulb.com](https://turing.jaybulb.com).

## Run it

Linux: `curl -fsSL https://raw.githubusercontent.com/nulljosh/turing/main/install/install.sh | sh`

Windows, in PowerShell: `irm https://raw.githubusercontent.com/nulljosh/turing/main/install/install.ps1 | iex`

Both install llama-cpp-python, download this file and start her chat.

## Measured

- Right tool on 395 of 484 unseen test phrasings (82%).
- Agrees with the original adapter it was made from on 16 of 20 fixed prompts; the misses are ambiguous wordings.
- Two more sizes are in the [portable release](https://github.com/nulljosh/turing/releases/tag/portable). On the same 900 phrasings this file gets 591 right, a 283 MB copy that runs on 500 MB of memory gets 563, and the 1.5B, for 4 GB of memory or more, gets 792.
- Not yet run on the sealed requests. The 94% quoted for Turing belongs to the 1.5B picker.

The file is from 2026-10-03 and is the one the installers download on a computer with 2 to 4 GB of memory. Every score is in [Benchmarks](https://github.com/nulljosh/turing/blob/main/docs/BENCHMARKS.md).

## Limits

She picks tools. She doesn't reason, do hard math or write code like a big model. Anything that writes, sends or deletes asks you first, in her app; this file alone has no such check, so add one.
