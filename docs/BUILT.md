# Built in samantha code

The film at the top of the site opens with seven programs running in a terminal. This page says exactly how each one was made, so you can check it.

- **Who wrote them.** `samantha code`, her coding terminal, with GLM 5.3, a big hosted model on Cloudflare, doing the writing. Her own small coder did not write these. It trains next.
- **How.** Each request below was typed into `samantha code`, word for word as shown, each program in a folder of its own. She wrote the files, ran the compiler, read the errors and fixed them herself. The recorder pressed yes to every change and every command she asked for.
- **The times** are from the moment a request was sent to the moment she finished, added up. Nothing was edited by hand afterwards. The files in `web/built/` are as she left them.
- **The pictures** are the program's real output, played at the speed it ran. `trailer/film/terminal.py` records every byte a program prints, with its time, and draws those bytes into the film. A terminal 160 letters wide and 45 tall gives 160 by 90 pixels, because each letter is a half block with its own two colours.
- **What we chose.** The ideas and the art direction in the requests are ours. Earlier tries in a smaller terminal looked weak and were asked for again from scratch with more direction. Those first tries are not counted in the times.

## Fireworks over a city, in Go

2 requests, 151 seconds. Recording: `web/reel/code/1-go.mp4`. Code: [`fireworks.go`](../web/built/fireworks.go). To run it: `go build -o fireworks fireworks.go && ./fireworks 12`

Request 1:

> Put on a fireworks show over a city at night, in Go, with every rocket its own goroutine. Make it rich: a sky that fades from deep blue to black with stars and a moon, a dark skyline with lit windows, big bursts in different shapes and colours (rings, willows, palms) with glowing trails that fade and a soft glow around the bright sparks, and all of it mirrored in rippling water along the bottom third. Several rockets in the air at any moment. It draws in a 160x45 terminal with 24-bit colour using half blocks, so the picture is 160 by 90 pixels. Fill every pixel, write each frame as one string from the top-left corner, about 20 frames a second, hide the cursor, and stop by itself after 12 seconds (or after the number of seconds given as its first argument), showing the cursor again. One file, standard library only. Build it, run it with the argument 1 to check it, and fix any errors.

Request 2:

> It works, now make it beautiful. The fireworks must be the star of the picture. Launch two or three at a time and burst them between rows 20 and 40 of the 90 pixel rows (row 0 is the top) so none is cut off; each burst grows to a radius of 18 to 26 pixels, starts with a white-hot core flash about 6 pixels wide, then about 60 sparks that are 2 by 2 pixels with 4 pixel tails, fading from white to the burst's colour to a dark ember as they droop under gravity. Remove the solid rings and the round glowing balls. Every explosion lights the scene for half a second: it tints the sky softly around it, puts a 1 pixel rim of its colour on the rooftops facing it, and shows in the water as short wavy horizontal streaks of its colour. Rebuild the background: waterline at row 72; a back row of flat blue-grey towers 12 to 22 pixels tall and a front row of near-black towers 10 to 34 tall and 5 to 18 wide, a few with spires or water tanks; the sky fades from dark navy at the top to violet-blue behind the roofs; windows are warm yellow, 2 by 2 pixels, lit only in small clusters; no more than 40 dim stars; a small crescent moon near the top right corner instead of the big full one. Keep everything else as it is: the 160x45 terminal, half blocks, one string a frame, the seconds argument. Rebuild, run it with the argument 1 to check, and fix any errors.

## A flight over mountains at sunrise, in C

2 requests, 386 seconds. Recording: `web/reel/code/2-c.mp4`. Code: [`flyover.c`](../web/built/flyover.c). To run it: `cc -O2 -o flyover flyover.c -lm && ./flyover 12`

Request 1:

> Fly me low and fast through a mountain range at sunrise, in C: a voxel landscape like the old game Comanche. Tall jagged peaks with snow on top, dark rock, green valleys, a winding blue river, and thick haze that fades far mountains into an orange and pink sky with a big low sun. Shade the slopes so the side facing the sun is bright and the other side dark. The camera banks gently left and right as it follows the valley. It draws in a 160x45 terminal with 24-bit colour using half blocks, so the picture is 160 by 90 pixels. Fill every pixel, write each frame as one string from the top-left corner, about 20 frames a second, hide the cursor, and stop by itself after 12 seconds (or after the number of seconds given as its first argument), showing the cursor again. One file, standard library only. Build it, run it with the argument 1 to check it, and fix any errors.

Request 2:

> It works, now make it stunning. Make the sun a round disc 16 pixels across, cream-white in the middle, sitting half behind the farthest ridge in the middle of the horizon, with a smooth glow out to 30 pixels that fades through gold and orange into the pink sky, and three thin cloud streaks above it lit hot pink underneath. Swap the smooth rounded hills for tall sharp jagged peaks (ridged noise), rising 20 to 35 pixels above the horizon, with ragged pink-white snow only on the highest third. Colour the land by which way it faces instead of brown, olive and grey: slopes facing the sun orange to rose, slopes facing away deep violet, the nearest ground almost-black indigo, far ridges fading through lilac into the gold haze, and a 1 pixel bright rim on ridgelines that face the sun. Make the water one level lake and winding river that mirror the sky colours, with a broken gold glitter path under the sun and thin moving ripples. Fly a little higher so no single slope fills more than a third of the screen. Keep everything else as it is: the 160x45 terminal, half blocks, one string a frame, the seconds argument. Rebuild, run it with the argument 1 to check, and fix any errors.

## A dungeon to walk through, in awk

2 requests, 327 seconds. Recording: `web/reel/code/3-awk.mp4`. Code: [`dungeon.awk`](../web/built/dungeon.awk). To run it: `awk -f dungeon.awk`

The second request asked for demons and a gun that fires. The gun is there. No demon shows in the recording.

Request 1:

> Make a Doom-style 3D dungeon in awk that walks itself through the corridors: brick walls with texture, shaded darker with distance, warm torches glowing on the walls, a stone floor and a dark ceiling with a gradient, pillars to walk around, and a small map in the top corner showing where you are. It draws in a 160x45 terminal with 24-bit colour using half blocks, so the picture is 160 by 90 pixels, each frame one string written from the top-left corner, cursor hidden, and it stops by itself after 12 seconds (or after the number of frames given with -v frames=N). It must work with the awk that comes with macOS (no gawk extras), run as awk -f dungeon.awk with no input, and be as fast as awk allows: aim for 10 frames a second. Run it with -v frames=3 to check it, and fix any errors.

Request 2:

> It works, now give it mood and something to watch. Make it a real dungeon: cool slate-blue stone walls in large staggered blocks that fade almost to black with distance, a dark stone ceiling, a cool dark grey floor. Replace each striped torch with a flame about 6 pixels wide and 10 tall (white-yellow core, orange, red tip) on a small brown bracket, changing shape every frame and throwing a flickering round pool of warm orange light on the wall and floor near it. Put red demons with glowing yellow eyes in the corridors, about 40 pixels tall when close and smaller with distance. Draw a dark steel gun held at the bottom centre, about 34 pixels wide and 28 tall, that bobs as you walk; when a demon is ahead it fires with a big yellow muzzle flash, and the demon flashes white and drops. Remove the map in the corner. Keep it working with the macOS awk and as fast as before; keep the frames option. Run it with -v frames=3 to check, and fix any errors.

## Glim, a language made up for this, and a ray tracer written in it

2 requests, 663 seconds. Recording: `web/reel/code/4-glim.mp4`. Code: [`glim.rs`](../web/built/glim.rs), [`ray.glim`](../web/built/ray.glim). To run it: `rustc -O glim.rs -o glim && ./glim ray.glim 12`

The first request ran into the recorder's seven minute limit while she was still fixing a crash. The second request is the fix.

Request 1:

> Invent a small programming language of your own and give it a name. Write its compiler in Rust, in one file: it compiles a source file in your language to bytecode and runs that on a fast virtual machine. Then write a ray tracer in your language, in a source file of its own: three mirrored spheres bouncing on a checkered floor under a sunset sky, with shadows, the camera circling. The language needs numbers, variables, functions, loops and if. Rust may give it only sqrt, sin, cos, a call that sets one pixel's colour and a call that shows the frame; every bit of the ray tracing is written in your language. The virtual machine has to be quick enough for 15 frames a second. It draws in a 160x45 terminal with 24-bit colour using half blocks, so the picture is 160 by 90 pixels. Fill every pixel, write each frame as one string from the top-left corner, about 20 frames a second, hide the cursor, and stop by itself after 12 seconds (or after the number of seconds given as its first argument), showing the cursor again. Standard library only. Build with rustc -O, run it with the argument 1 to check it, and fix any errors.

Request 2:

> You were part way through fixing this when we stopped. Running ./glim ray.glim 1 panics in the virtual machine: "STOREL oob ip=877 base=0 slot=10 len=10", index out of bounds at glim.rs:709. Find the real cause in the compiler (locals declared inside blocks or loops probably are not counted when a frame is sized), fix it, rebuild with rustc -O, and run ./glim ray.glim 1 until it draws without errors. Then tell me how many frames a second it manages.

## A computer made of NAND gates

4 requests, 758 seconds. Recording: `web/reel/code/5-nand.mp4`. Code: [`nand.rs`](../web/built/nand.rs). To run it: `rustc -O nand.rs -o nand && ./nand 12`

Asked for all at once, it failed: 499 seconds of thinking and nothing written. So it was asked for again in three smaller steps, and those are the first three requests here. The fourth fixed the picture, which came out solid red. That request also asks her to fix broken rows. Those were a fault in our film tool, not in her program, and it is fixed there now.

Request 1:

> Let's build a computer out of nothing but NAND gates, in Rust, one step at a time. Step one, in nand.rs: a gate simulator where NAND is the only operation (a netlist of gates, each with two input wires and one output wire, evaluated in order), and helpers that build NOT, AND, OR, XOR, a full adder, a 16-bit adder, a 16-bit two-way multiplexer and a 16-bit register purely by adding NAND gates to the netlist. Add a self-test that checks the 16-bit adder against real addition for 200 random pairs and prints the gate count. Keep it short and plain. Build with rustc -O and run the test.

Request 2:

> Step two: build a small 16-bit CPU out of those parts, in the same file. Keep the design tiny: an accumulator, an X and a Y register, a program counter, and about eight instructions of your choosing (load a constant, add, xor, increment, store the accumulator as the colour of pixel X,Y, jump, jump if zero). Every bit of the datapath and the instruction decoding is NAND gates in the netlist; program memory and the 90 by 90 pixel memory may be plain arrays. Write a machine code program for it that paints the whole picture one pixel at a time with a pattern worth watching, such as colour = (x xor y) + frame, and loops forever with the frame number going up. Test it without drawing: run 200000 clock cycles and print how many pixels were written and the total gate count.

Request 3:

> Step three: show it. The program now draws in a 160x45 terminal with 24-bit colour using half blocks, so 160 by 90 pixels, each frame one string from the top-left, cursor hidden, 20 frames a second, stopping after 12 seconds or the number of seconds given as the first argument. On the left 90 by 90 pixels is the picture the CPU is painting, its colour numbers mapped through a bright rainbow palette. On the right 70 by 90 pixels is the machine itself: one pixel for every gate, laid out in rows, bright orange when its output is 1 and dark navy when it is 0, so you can watch it think. Run as many clock cycles per frame as keeps it smooth, at least 2000. Build with rustc -O, run it with the argument 1 to check, and fix any errors.

Request 4:

> The machine runs and the gate panel on the right looks great. Two things to fix. First, the picture on the left is almost solid red: whatever the program stores, nearly every pixel maps to the same colour. Check what value the CPU really writes for each pixel (it should be (x xor y) plus the frame number, kept to 8 bits) and that the palette turns those 256 values into a full smooth rainbow, so the picture shows the classic xor quilt of squares in many colours, shifting each time the CPU finishes a pass. Second, a few rows of the frame come out broken, with bits of colour escape codes printed as text in the middle of both panels: make sure every row of the frame is built from exactly 160 cells, each with a complete colour escape, and that nothing else is printed while it draws. Also draw the gates as blocks 2 pixels wide so the panel fills its whole 70 by 90 area if the gates would otherwise leave the bottom empty. Rebuild with rustc -O, run it with the argument 1 to check, and fix any errors.

## A Rubik's cube that solves itself, in JavaScript

4 requests, 738 seconds. Recording: `web/reel/code/6-cube.mp4`. Code: [`cube.js`](../web/built/cube.js). To run it: `node cube.js 12`

It took four goes. The first version drew a black screen, the second a small dim cube drawn twice, and the third one was inside out. "Solves itself" means it takes its own twelve scrambling turns back in reverse. It does not work out a solution to a cube it has never seen.

Request 1:

> Show me a Rubik's cube that scrambles itself and then solves itself, in JavaScript for node, in cube.js. A real 3x3x3 cube in 3D: 26 small cubies with black plastic bodies and rounded-looking stickers in the six classic colours, lit from above so faces shade differently, turning slowly in space on a plain black background with a soft reflection under it on a dark floor. Keep the real state of the cube: do 12 random face turns quickly, each one animated as a layer that visibly rotates, pause for half a second, then undo them in reverse order as the solve, a little slower, and end on the solved cube spinning proudly. It draws in a 160x45 terminal with 24-bit colour using half blocks, so the picture is 160 by 90 pixels, and the cube should fill about 75 of the 90 rows. Fill every pixel, use a depth buffer, write each frame as one string from the top-left corner, about 20 frames a second, hide the cursor, and stop by itself after 12 seconds (or after the number of seconds given as its first argument), showing the cursor again. One file, no packages. Run it with the argument 1 to check it, and fix any errors.

Request 2:

> When I run node cube.js 12 the whole picture stays solid black: no cube, no floor. It also writes about 950,000 times in 39 seconds instead of about 20 clean frames a second, and it does not stop at 12 seconds. Find out why and fix all three. Check it properly this time: run it for 1 second with its output sent to a file, count the frames and count how many different colours are in the last frame (it should be far more than 20), and make sure a run of 1 second really ends after 1 second. Keep it simple and fast: draw each of the 26 cubies as at most 6 flat-shaded quads filled into one 160 by 90 pixel array with a depth buffer, with black borders and coloured stickers, the cube about 75 pixels tall in the middle, and redraw with one process.stdout.write per frame on a 50 ms timer.

Request 3:

> It runs and the turns look right. Now the picture. On the screen I see two small cubes side by side in the top half and nothing below. The terminal is 160 cells wide and 45 tall, one cell is one pixel wide and two pixels tall, so each frame must be exactly 45 rows of exactly 160 cells, and cell (column x, row r) shows pixel (x, 2r) as the foreground of an upper half block and pixel (x, 2r+1) as the background. There must be one cube, 75 pixels tall, in the middle of the 160 by 90 pixels. Three more things: the colours are far too dark, so use bright classic stickers (white 245,245,245, yellow 255,213,0, red 200,20,30, orange 255,110,0, green 0,160,70, blue 0,80,200) with the top face at full brightness, the front at 85 percent and the side at 65 percent. The faces are speckled with black dots, so make each cubie face a black quad with a smaller coloured quad lifted slightly above it, and fill triangles with no gaps on shared edges. And let the solve finish: the 12 turns to scramble take 4 seconds, a half second pause, the 12 turns back take 5 seconds, and the solved cube turns for the rest. Check by writing one frame to a file and counting its rows and the cells in each row, then delete the test files.

Request 4:

> Much better: one big bright cube. Two things are still wrong. First, it is inside out: I see the three far walls from the inside, like looking into an open box, so the depth test keeps the farthest pixel instead of the nearest. Keep the nearest, and skip faces that point away from the camera, so the near corner bulges towards me. That should also end the torn triangles on some stickers. Second, after the 12 turns back the cube is not solved: at 10.5 seconds the faces are still mixed. The turns back must be the same 12 turns in reverse order, each the other way, applied to the cube as it is after the scramble, and each quarter turn must land exactly on a quarter turn before the next one starts. Check it in code: after the last turn back every one of the six faces has one colour. Print nothing extra, and delete out.bin and test.js when you are done.

## A lighthouse in a storm, in Swift

5 requests, 357 seconds. Recording: `web/reel/code/7-storm.mp4`. Code: [`storm.swift`](../web/built/storm.swift). To run it: `swiftc -O storm.swift -o storm && ./storm 12`

Asked for all at once, it failed: ten minutes of thinking and nothing written. So it was asked for again in steps. The first two requests here are for Rust, which was our mistake: the Mac she was working on has no Rust compiler, so she wrote the file and could not build it. The third moves it to Swift.

Request 1:

> A lighthouse at night, in Rust, one step at a time. Step one, in storm.rs, short and plain: a 160 by 90 pixel picture drawn in a 160x45 terminal with 24-bit colour using half blocks. A dark blue night sky, a tall white lighthouse with two dark bands on black rocks in the right third, and four rows of rolling sea in deep blue-green made from sums of sine waves with pale foam on the crests. The lamp's pale-yellow beam sweeps round, fades with distance and brightens the sky, the lighthouse edge and the wave tops it crosses. Write each frame as one string from the top-left corner, 20 frames a second, hide the cursor, and stop after 12 seconds or the number of seconds given as the first argument. Standard library only. Build it with rustc -O storm.rs -o storm, run it with the argument 1 to check it, and fix any errors.

Request 2:

> Step two, the storm, by small edits to the same file: slanting rain that is brighter inside the beam, low clouds racing past, a branching lightning bolt every two seconds that lights the whole scene for four frames, tall white spray where the waves hit the rocks, and a small fishing boat with one warm lit window riding the waves on the left, tilting with the water. Build it with rustc -O storm.rs -o storm, run it with the argument 1 to check it, and fix any errors.

Request 3:

> There is no Rust on this machine and we will not install it. Swift is here. Write the same storm in storm.swift, one file, only Foundation: the 160 by 90 pixel picture in a 160x45 terminal with half blocks and 24-bit colour, exactly 45 rows of exactly 160 cells in every frame, written as one string from the top-left corner, 20 frames a second, stopping after 12 seconds or the number of seconds given as the first argument. Keep everything from storm.rs: the tall white lighthouse with two dark bands on black rocks in the right third, the sweeping pale-yellow beam that brightens what it crosses, rolling deep blue-green sea with foam, slanting rain, racing clouds, the lightning every two seconds, spray on the rocks, and the small boat with one warm lit window tilting on the waves at the left. Keep the pixels in one flat array of bytes so it is fast. Build it with swiftc -O storm.swift -o storm, run it with the argument 1 to check it, and fix any errors. Stay inside this folder. When it works, delete storm.rs.

Request 4:

> It runs, and the lighthouse, rain and beam look great. The sea is wrong: I see tall vertical bars of dark and pale green from the horizon to the bottom, not waves. Make it look like rolling water seen from the side: four rows of swell, one behind the other, from the horizon at pixel row 58 down to the bottom. Each row is a wavy horizontal line, y = its own base height plus a sum of two or three sine waves in x and time, filled below with one deep blue-green, darker at the back and lighter at the front, and each nearer row covers the one behind it and moves faster with taller waves. Only a thin crest of pale foam, one or two pixels, follows the top of each wave where it is steep or high. Also: the boat is too dark, so give it a red hull 16 pixels wide, a white cabin with one bright warm window that glows on the water, and let it ride the second row from the front and tilt with it. The clouds start with a hard straight edge at row 11: let them fill the sky to the top. I cannot see the lightning: every two seconds draw a bright white branching bolt from the clouds to the sea on the left, for four frames, and light the clouds, sea and rocks with it. Make it 12 real seconds at 20 frames a second. Build it with swiftc -O storm.swift -o storm, run it with the argument 1 to check, and fix any errors. Stay inside this folder.

Request 5:

> The sea is beautiful now. Three small things. The boat sometimes stands almost on its end: never tilt it more than 12 degrees either way, smooth the tilt over time, and make the cabin window bright warm yellow so I can see it. The lightning is hard to notice: make the bolt two pixels wide and pure white, and brighten the whole sky while it shows. And it takes 16 seconds instead of 12: use the clock, stop when 12 real seconds have passed, and only sleep for what is left of each frame. Build it with swiftc -O storm.swift -o storm, run it with the argument 1 to check, and fix any errors. Stay inside this folder.
