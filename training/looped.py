"""Nanbeige4.3's design for Kaggle's transformers, which has no code for it: Llama's own layers, run num_loops times over with
the final norm after each pass. No code from the model's page is run, only its weights are read.

For training and loss, so it keeps no cache and cannot generate: .github/workflows/code.yml does the scoring. The adapter it
trains carries the base's own layer names, so llama.cpp (scoring) and mlx-lm (the Mac app) read it as it is.
training/kaggle/track.py puts this file above the coder's kernel, and load_model there asks looped() first.

    python3 training/looped.py --check
"""
import json
import sys

SAME = ("vocab_size", "hidden_size", "intermediate_size", "num_hidden_layers", "num_attention_heads", "num_key_value_heads", "head_dim",
        "hidden_act", "max_position_embeddings", "rms_norm_eps", "tie_word_embeddings", "attention_bias", "bos_token_id", "eos_token_id", "pad_token_id")
NOT_DONE = ("enable_double_loop_split", "loop_share_kv", "enable_depth_attention", "skip_loop_final_norm", "loop_loss_weights", "rope_scaling")


def llama_settings(raw):
    """(LlamaConfig's settings, passes over the layers) from a looped model's config.json, or None for any other model.
    Raises on a feature of the design this file leaves out: half-right layers would train on nonsense without a word."""
    if raw.get("num_loops", 1) < 2:
        return None
    odd = [k for k in NOT_DONE if raw.get(k)]
    if odd:
        raise ValueError(f"looped.py does not do {', '.join(odd)}")
    return {**{k: raw[k] for k in SAME if k in raw}, "rope_parameters": {"rope_type": "default", "rope_theta": float(raw["rope_theta"])}}, raw["num_loops"]


def loop_llama(loops, torch):
    """Make this process's Llama run its layers loops times, the final norm after each pass."""
    from transformers.masking_utils import create_causal_mask
    from transformers.modeling_outputs import BaseModelOutputWithPast
    from transformers.models.llama.modeling_llama import LlamaModel

    def forward(self, input_ids=None, attention_mask=None, **_):
        """LlamaModel.forward without the cache, its layers run loops times."""
        h = self.embed_tokens(input_ids)
        places = torch.arange(h.shape[1], device=h.device).unsqueeze(0)
        mask = create_causal_mask(config=self.config, inputs_embeds=h, attention_mask=attention_mask, past_key_values=None, position_ids=places)
        turns = self.rotary_emb(h, position_ids=places)
        for _pass in range(loops):
            for layer in self.layers:
                h = layer(h, attention_mask=mask, position_embeddings=turns, position_ids=places, past_key_values=None, use_cache=False)
            h = self.norm(h)
        return BaseModelOutputWithPast(last_hidden_state=h)
    LlamaModel.forward = forward


def no_gqa_sdpa():
    """SDPA without enable_gqa, the keys repeated first as before torch 2.5. On a T4 only the math kernel does GQA, and it
    holds a whole row's attention: a 4,000-token row ran out of memory (2026-12-25, Kaggle samantha-try-memory). With the
    keys repeated the memory-efficient kernel takes it. Raises when transformers has moved the switch, before hours go."""
    from transformers.integrations import sdpa_attention
    if not hasattr(sdpa_attention, "use_gqa_in_sdpa"):
        raise RuntimeError("transformers has no use_gqa_in_sdpa to turn off: long rows would run out of memory")
    sdpa_attention.use_gqa_in_sdpa = lambda *a, **k: False


def looped(torch, base, revision=None, **kw):
    """base as a Llama that loops, loaded with kw as from_pretrained takes it, or None when base is no looped model."""
    from huggingface_hub import hf_hub_download
    with open(hf_hub_download(base, "config.json", revision=revision)) as f:
        found = llama_settings(json.load(f))
    if not found:
        return None
    from transformers import LlamaConfig, LlamaForCausalLM
    loop_llama(found[1], torch)
    no_gqa_sdpa()
    model = LlamaForCausalLM.from_pretrained(base, revision=revision, config=LlamaConfig(**found[0]), **kw)
    model.config._name_or_path = base  # the adapter names its base from here
    return model


def self_check():
    """The config reading, no torch."""
    raw = {"num_loops": 2, "hidden_size": 3072, "head_dim": 128, "rope_theta": 120000000, "loop_loss_weights": [], "skip_loop_final_norm": False}
    got, loops = llama_settings(raw)
    assert loops == 2 and got == {"hidden_size": 3072, "head_dim": 128, "rope_parameters": {"rope_type": "default", "rope_theta": 1.2e8}}, got
    assert llama_settings({"model_type": "qwen3", "rope_theta": 1e6}) is None
    try:
        llama_settings({**raw, "loop_share_kv": True})
    except ValueError as e:
        assert "loop_share_kv" in str(e)
    else:
        raise AssertionError("a feature it does not do went through")
    print("looped ok")


if __name__ == "__main__":
    self_check() if "--check" in sys.argv else print(__doc__)
