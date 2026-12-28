"""Rows of 4,000 tokens on a Mac with 16 GB: the two parts of mlx-lm's training that hold too much, done in slices.

mlx-lm scores every word in the vocabulary for every token of a row at once: 4,096 tokens by 166,144 words is 2.7 GB, and the
gradient wants it about three times over. And while it trains, MLX leaves its fused attention (use_fallback in its Metal
backend) and holds every token's attention to every other: 48 heads by 4,096 by 4,096 is 3.2 GB a layer, again more than once.
Both are worked out here a slice of the row at a time, and a slice's numbers are thrown away and worked out again when the
gradient needs them. The answer is the same (mini_check.py compares them), only the memory differs. No model is loaded here.
"""
import sys

SLICE = 256  # tokens of the row at a time


def spare_loss(model, batch, lengths):
    """mlx-lm's default_loss, the vocabulary scored for SLICE tokens at a time."""
    import mlx.core as mx
    import mlx.nn as nn
    targets = batch[:, 1:]
    hidden = model.model(batch[:, :-1])
    steps = mx.arange(1, targets.shape[1] + 1)
    mask = mx.logical_and(steps >= lengths[:, 0:1], steps <= lengths[:, 1:])

    def part(at):
        """The summed loss of the slice that starts here. Only the hidden states are handed in: a word's number has no gradient."""
        wanted, counts = targets[:, at:at + SLICE], mask[:, at:at + SLICE]
        return mx.checkpoint(lambda h: (nn.losses.cross_entropy(model.lm_head(h).astype(mx.float32), wanted) * counts).sum())(hidden[:, at:at + SLICE])

    total = sum(part(at) for at in range(0, targets.shape[1], SLICE))
    count = mask.sum()
    return total / count, count


def spare_attention(plain):
    """mlx-lm's scaled_dot_product_attention for training, SLICE queries at a time, each against the tokens up to its own.
    With a cache (she is answering) or another mask than "causal" the library's own (plain) does it."""
    import mlx.core as mx

    def attend(queries, keys, values, cache=None, scale=1.0, mask=None, **rest):
        """The same shapes in and out as the library's."""
        if cache is not None or not isinstance(mask, str):
            return plain(queries, keys, values, cache=cache, scale=scale, mask=mask, **rest)
        rows, heads, length, wide = queries.shape
        shared = keys.shape[1]  # a key and value head serve several query heads
        out = []
        for at in range(0, length, SLICE):
            end = min(at + SLICE, length)

            def part(q, k, v, at=at, end=end):
                """One slice of the row: nothing after a token is ever looked at."""
                q = q.reshape(rows, shared, heads // shared, end - at, wide)
                scores = (q * scale) @ k[:, :, None].swapaxes(-1, -2)
                seen = mx.arange(end)[None] <= mx.arange(at, end)[:, None]
                scores = mx.where(seen, scores, mx.finfo(scores.dtype).min)
                return (mx.softmax(scores, axis=-1, precise=True) @ v[:, :, None]).reshape(rows, heads, end - at, -1)

            out.append(mx.checkpoint(part)(queries[:, :, at:end], keys[:, :, :end], values[:, :, :end]))
        return mx.concatenate(out, axis=2)
    return attend


def spare(model):
    """Make this process train model in slices; returns the loss to hand to mlx-lm's train(). Raises when the model's file
    has no attention of that name: a night of training must not start on the version that does not fit."""
    home = sys.modules[type(model).__module__]
    if not hasattr(home, "scaled_dot_product_attention") or not hasattr(model, "lm_head"):
        raise RuntimeError(f"{home.__name__} is laid out differently: long rows would run out of memory")
    if not getattr(home, "_spare", False):
        home.scaled_dot_product_attention, home._spare = spare_attention(home.scaled_dot_product_attention), True
    return spare_loss
