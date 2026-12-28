"""Rows of 4,000 tokens on a Mac with 16 GB: the two parts of mlx-lm's training that hold too much, done in slices.

mlx-lm scores every word in the vocabulary for every token of a row at once: 4,096 tokens by 166,144 words is 2.7 GB, and the
gradient wants it about three times over. And while it trains, MLX leaves its fused attention (use_fallback in its Metal
backend) and holds every token's attention to every other: 48 heads by 4,096 by 4,096 is 3.2 GB a layer, again more than once.
Both are worked out here a slice of the row at a time. Left alone MLX works on every slice at once and holds them all, so each
waits for the one before (mx.depends), and the gradient is written out by hand for the same reason: a slice is worked out
again, turned into its gradient and dropped before the next begins. The answer is the same (mini_check.py compares them), only
the memory differs. No model is loaded here.
"""
import sys

SLICE = 256  # tokens of the row at a time


def one_by_one(length):
    """[(start, end)] of a row's slices."""
    return [(at, min(at + SLICE, length)) for at in range(0, length, SLICE)]


def spare_loss(model, batch, lengths):
    """mlx-lm's default_loss, the vocabulary scored for SLICE tokens at a time."""
    import mlx.core as mx
    import mlx.nn as nn
    targets = batch[:, 1:]
    steps = mx.arange(1, targets.shape[1] + 1)
    mask = mx.logical_and(steps >= lengths[:, 0:1], steps <= lengths[:, 1:])
    slices = one_by_one(targets.shape[1])

    def part(at, end):
        """A function of one slice's hidden states: its summed loss."""
        return lambda h: (nn.losses.cross_entropy(model.lm_head(h).astype(mx.float32), targets[:, at:end]) * mask[:, at:end]).sum()

    @mx.custom_function
    def summed(hidden):
        """The loss of the whole row, slice after slice."""
        total = mx.array(0.0)
        for at, end in slices:
            total = total + part(at, end)(mx.depends(hidden[:, at:end], total))
        return total

    @summed.vjp
    def back(hidden, wanted, _):
        """Its gradient for the hidden states, slice after slice."""
        out = []
        for at, end in slices:
            h = hidden[:, at:end]
            out.append(mx.vjp(part(at, end), [mx.depends(h, out[-1]) if out else h], [wanted])[1][0])
        return mx.concatenate(out, axis=1)

    count = mask.sum()
    return summed(model.model(batch[:, :-1])) / count, count


def spare_attention(plain):
    """mlx-lm's scaled_dot_product_attention for training, SLICE queries at a time, each against the tokens up to its own.
    With a cache (she is answering) or another mask than "causal" the library's own (plain) does it."""
    import mlx.core as mx

    def attend(queries, keys, values, cache=None, scale=1.0, mask=None, **rest):
        """The same shapes in and out as the library's."""
        if cache is not None or not isinstance(mask, str):
            return plain(queries, keys, values, cache=cache, scale=scale, mask=mask, **rest)
        rows, heads, length, wide = queries.shape
        shared, slices = keys.shape[1], one_by_one(length)  # a key and value head serve several query heads

        def part(at, end):
            """A function of one slice's queries and the keys and values up to its end: nothing after a token is ever looked at."""
            def look(q, k, v):
                """What those queries take from the values."""
                q = q.reshape(rows, shared, heads // shared, end - at, wide)
                scores = (q * scale) @ k[:, :, None].swapaxes(-1, -2)
                seen = mx.arange(end)[None] <= mx.arange(at, end)[:, None]
                scores = mx.where(seen, scores, mx.finfo(scores.dtype).min)
                return (mx.softmax(scores, axis=-1, precise=True) @ v[:, :, None]).reshape(rows, heads, end - at, -1)
            return look

        @mx.custom_function
        def whole(q, k, v):
            """The whole row, slice after slice."""
            out = []
            for at, end in slices:
                mine = q[:, :, at:end]
                out.append(part(at, end)(mx.depends(mine, out[-1]) if out else mine, k[:, :, :end], v[:, :, :end]))
            return mx.concatenate(out, axis=2)

        @whole.vjp
        def back(given, wanted, _):
            """Its gradients for queries, keys and values, slice after slice."""
            q, k, v = given
            out, for_k, for_v = [], mx.zeros_like(k), mx.zeros_like(v)
            for at, end in slices:
                mine = q[:, :, at:end]
                a, b, c = mx.vjp(part(at, end), [mx.depends(mine, [for_k, for_v]) if out else mine, k[:, :, :end], v[:, :, :end]], [wanted[:, :, at:end]])[1]
                for_k, for_v = for_k.at[:, :, :end].add(b), for_v.at[:, :, :end].add(c)
                out.append(a)
            return mx.concatenate(out, axis=2), for_k, for_v

        return whole(queries, keys, values)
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
