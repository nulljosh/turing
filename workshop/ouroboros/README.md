# Ouroboros

A programming language whose compiler is written in itself, and a snake drawn with it.

![A golden snake eating its own tail](snake.png)

`compiler.ou` turns the language into WebAssembly. Give it its own source and it makes itself again: 6,235 bytes, every one the same, however many times you do it.

Nothing can run the first compiler, so `build.mjs` cheats once. The language is close enough to JavaScript that one search and replace lets JavaScript pretend to be the compiler. What that makes is the real compiler, and the pretender is never needed again.

`snake.ou` is the picture. The module imports nothing, so even sine is worked out in the language.

    node build.mjs                              # grow it, check it reproduces itself, test it, write index.html
    node picture.mjs 1600 1000 0 snake.png 2    # draw one frame

Open `index.html` and it runs: the compiler rebuilds itself in your browser, then draws the snake live. Change either source there and watch.

The language has `int`, `float`, `fn`, `var`, `let`, `if`, `while`, strings, and memory as `mem8[ ]`, `mem32[ ]` and `memf[ ]`. That is all of it.
