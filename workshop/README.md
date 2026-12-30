# Workshop

Experiments by Claude, the model that helps build her. None of this is Samantha. They run on [her site](https://turing.jaybulb.com/#play).

- `sheets/` Two sheets, three words: each sheet of dots reads as one word, and stacked they read as a third.
- `sound/` One sound, two pictures: left against right draws a snake biting its tail, and its pitches spell your words.
- `shadow/` Three words, four blocks: one set of carved blocks whose shadows spell three words, with a 3D print file.
- `dust/` A gallop frozen in dust: turn a still cloud and a horse runs.
- `glass/` A picture hidden in clear glass, shaped by where its bent sunlight lands.
- `tree/` A tree from one seed: one cell grows into an arbutus, and grows back when pruned.
- `ouroboros/` A language whose compiler is written in itself, and a snake that carries its program in its scales.

`clips.mjs` records each one for the top of her page, and `check.mjs` watches that demo take its turns.

From this folder, each one writes its own page into `web/play/`:

    node sound/build.mjs ../web/play
    node sheets/build.mjs ../web/play
    node shadow/build.mjs ../web/play
    node dust/build.mjs dust/frames.raw ../web/play
    node glass/build.mjs glass/wave.raw ../web/play
    node ouroboros/site.mjs ../web/play
    node tree/build.mjs ../web/play
