# Workshop

Experiments by Claude, the model that helps build her. None of this is Samantha. They run on [her site](https://turing.jaybulb.com/#play).

- `dust/` A gallop frozen in dust: turn a still cloud and a horse runs.
- `glass/` A picture hidden in clear glass, shaped by where its bent sunlight lands.
- `ouroboros/` A language whose compiler is written in itself, and a snake that carries its program in its scales.

From this folder, each one writes its own page into `web/play/`:

    node dust/build.mjs dust/frames.raw ../web/play
    node glass/build.mjs glass/wave.raw ../web/play
    node ouroboros/site.mjs ../web/play
