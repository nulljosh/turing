# A tree from one seed

One cell grows into an arbutus. Prune a branch and it grows back. No cell knows where it is, and there is no picture of a tree in the page.

Every cell of a 56 by 56 grid holds 16 numbers. At each step it looks at its eight neighbours and changes a little, by a rule of 8,320 numbers that all cells share. The method is from [Growing Neural Cellular Automata](https://distill.pub/2020/growing-ca/) (Mordvintsev, Randazzo, Niklasson and Levin, 2020).

- `tree.py` draws the arbutus, 48 by 48 cells.
- `grow.py` learns the rule by gradient descent with MLX, on a Mac, in forty minutes. It punches holes in half grown trees so that healing is learned too.
- `grow.ou` runs the rule in the [ouroboros](../ouroboros) language.
- `build.mjs` checks that nine seeds grow, that each grows back after a prune, and that one stays put for 3,000 steps. Then it writes the page.

    node build.mjs ../../web/play
