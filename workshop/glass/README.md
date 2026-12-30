# A picture hidden in clear glass

A piece of clear glass with ripples in it. Hold it in the sun at the right distance from a wall and the light lands as a picture. Try it: [turing.jaybulb.com/play/glass](https://turing.jaybulb.com/play/glass).

- `glass.js` works out the ripples. It moves an even sheet of light to where the picture is bright by the shortest total way (optimal transport), which means solving the Monge-Ampère equation with Newton's method. About a second for a 256 by 256 picture.
- `stl.js` turns them into a solid, 10 cm wide, for a wall 30 cm away.
- `build.mjs` checks that solid before it writes the page: every edge shared by two faces, then 4.7 million rays through it with Snell's law. For the Great Wave, 97% of the light lands in the right spot.
- `test.mjs FOLDER [PICTURE.raw]` runs the solver alone and saves what lands on the wall.

`node build.mjs wave.raw` makes `index.html`. Nobody has cut one yet. It wants clear acrylic, a fine mill or a resin printer, and a good polish: scratches scatter the light.

The picture is Hokusai's *Under the Wave off Kanagawa*, from the Met, public domain.
