# A gallop frozen in dust

A cloud of 240,000 specks where nothing moves. Turn it and a horse runs. Try it: [turing.jaybulb.com/play/dust](https://turing.jaybulb.com/play/dust).

The eleven pictures are Eadweard Muybridge's "The Horse in Motion", 1878, from the Library of Congress, public domain. Each one is what the cloud looks like from its own direction, a sixteenth of a turn or so apart. Look from between two and the legs smear.

- `frames.py` cuts the horses out of the photograph and lines them up on the rider's cap.
- `dust.js` works out where the specks go. From one direction the light at a place is all the dust along one straight line, so eleven pictures give eleven sums through every point. It finds the dust with those sums the way a hospital scanner turns shadows into a body.
- `build.mjs` checks that each photograph comes back from its own angle, and no other, then writes the page.
- `test.mjs FRAMES.raw OUT.png` draws all eleven looks, and one from halfway.

`node build.mjs frames.raw` makes `index.html`. Type a word on the page and it does the same with the letters.
