"""Scenes she practises drawing, for training/demo_modal.py. None is one of the twelve on the site or their near twins (a tree
growing, stars rushing out, fire, a banded planet, snow, rain rings, Life, a city, a wire cube, sorting bars, a maze, a sunset at
sea): those stay the test. Each line is a short name, then what should be seen."""
SCENES = [line.split(": ", 1) for line in """
hot air balloon: a striped hot air balloon drifts slowly across a pale blue sky with small white clouds
lighthouse: a lighthouse on a rock at night, its yellow beam sweeping round over dark water
aquarium: orange and yellow fish swim both ways through blue water, with green weed swaying and bubbles rising
rainbow: a rainbow stands over green hills while small clouds drift past in a blue sky
volcano: a dark volcano throws glowing orange sparks that rise, curve and fall down its sides
pendulum clock: a wooden clock with a round white face, moving hands and a gold pendulum that swings below
windmill: a white windmill with four turning sails on a green hill under a blue sky
train: a red steam train crosses a bridge from left to right, puffs of grey smoke rising behind it
sailing boat: a small boat with a white sail rocks on blue waves as it crosses the screen
butterfly: a big blue and orange butterfly in the middle opens and closes its wings over a green field
jellyfish: three glowing pink jellyfish pulse and drift upwards in dark blue water
northern lights: green and purple curtains of light wave slowly over black mountains and a starry sky
beating heart: a big red heart beats in the middle of a dark screen, getting bigger and smaller
clock face: a round white clock with twelve marks and three hands of different lengths, the thin red one turning fastest
bouncing ball: a shiny red ball bounces on a green floor, its shadow growing and shrinking under it
five balls: five balls of different colours bounce off the four edges of the screen and leave short fading tails
spinning wheel: a wheel with eight coloured slices like a fairground wheel turns slowly in the middle
ferris wheel: a big wheel with coloured cabins turns slowly against an evening sky
rocket: a white rocket with a red nose rises through the sky from blue to black, orange flame flickering under it
flying saucer: a silver flying saucer hovers and sways over dark hills, a green beam shining down from it
moon phases: a big pale moon in a dark sky goes from thin crescent to full and back
eclipse: a black disc slides across a bright yellow sun and its glow shows round the edge
solar system: a yellow sun in the middle with four small planets of different colours going round it at different speeds
spiral galaxy: a two-armed spiral of blue and white dots turns slowly around a bright middle
comet: a bright comet with a long blue tail crosses a night sky from corner to corner, again and again
candle: one white candle with a small yellow flame that flickers, and a warm glow around it on a dark wall
campfire tent: an orange tent beside a dark pine wood at night, with its inside glowing brighter and dimmer
lava lamp: slow blobs of red and orange rise, merge and sink inside a tall purple lamp
plasma: smooth bands of many colours flow and melt into each other over the whole screen
checkerboard floor: a black and white checked floor runs towards you out of the distance, under a pink sky
tunnel: you fly down a round tunnel of coloured rings that come towards you
road: a grey road with white dashes runs towards you between green fields, under a blue sky
night road: you drive at night, white road dashes coming towards you and pairs of red tail lights ahead
waterfall: white and blue water falls down between grey rocks into a pool with foam at the bottom
river: a blue river winds down a green valley and light moves along it
desert: yellow sand dunes in three shades slide past at different speeds under a hot white sun
mountains: four rows of mountains, paler the further away, slide past at different speeds
beach: small waves run up a yellow beach and slide back, leaving darker wet sand
underwater light: rays of pale light sway down through blue-green water
whale: a big dark blue whale swims slowly across, its tail going up and down, a jet of water above it
penguin: a black and white penguin with an orange beak waddles from side to side on ice
cat: a black cat sits on a wall in front of a big yellow moon, its tail swinging and its eyes blinking
owl: a brown owl on a branch blinks its two big yellow eyes and turns its head a little
rabbit: a white rabbit hops across green grass in even jumps
caterpillar: a green caterpillar made of round pieces crawls along a branch, its back rising and falling
snake: a green snake winds across yellow sand, its body following its head in a wave
spider: a black spider goes up and down on a thread in the middle of a white web
bee: a yellow and black bee flies in loops between three red flowers
birds: a flock of small black birds flaps across an orange sky in a loose V
dolphin: a grey dolphin jumps out of blue water in an arc and dives back in
octopus: a purple octopus with eight waving arms floats in dark water
ladybird: a red ladybird with black spots walks over a big green leaf
flower: a flower opens in the middle, its pink petals growing outwards, then closes again
sunflower: a tall sunflower with yellow petals and a brown middle sways in front of a blue sky
field of grass: hundreds of green blades of grass bend together as wind moves over them
falling leaves: red, orange and yellow leaves turn and drift down in front of bare trunks
cherry blossom: pale pink petals fall slanting past a dark branch full of pink flowers
cactus: a green cactus with arms stands in the desert while the sky goes from day to night and back
mushrooms: three red mushrooms with white spots in dark grass glow brighter and dimmer
fireflies: small yellow lights wander and blink over dark grass under a deep blue sky
rainy window: drops run down a window at different speeds, with blurred coloured lights behind it
lightning: dark clouds over flat land, and now and then a white branching bolt that lights the sky
clouds: soft white clouds of different sizes drift over a blue sky at two speeds
fog: pale bands of fog drift in front of a row of dark pine trees
tornado: a grey twisting funnel wanders over brown fields, wide at the top and thin at the bottom
snowman: a snowman with a black hat, a carrot nose and a red scarf that waves in the wind
igloo: a white igloo on ice at night, its doorway glowing orange, green lights moving in the sky
gift box: a red box with a gold ribbon hops, its lid lifts, and coloured dots fly out
birthday cake: a pink cake with five candles whose small flames flicker, on a dark blue background
confetti: small squares of many colours fall and turn over a dark background
balloons: red, blue, yellow and green balloons on strings rise one after another into a blue sky
kite: a red diamond kite with a long tail of bows swings about in a windy blue sky
carousel: horses in different colours go up and down as they pass from left to right under a striped roof
traffic light: a traffic light on a grey street goes green, yellow, red in turn, each lamp glowing when it is on
race cars: a red and a blue car race round an oval track with white lines on green grass
bicycle: a bicycle with turning spoked wheels rolls along a road while trees pass behind it
bus: a yellow bus with round turning wheels drives past shops of different colours
helicopter: a green helicopter hovers over hills, its rotor spinning in a blur
submarine: a yellow submarine crosses dark water, bubbles behind it and a light in front
crane: a tall yellow crane lifts a red box up, turns, and puts it down again
factory: a brick factory with three chimneys puffs round clouds of grey smoke that grow and fade
gears: three cogs of different sizes and colours turn against each other, their teeth meeting
piston: a grey piston goes up and down, joined by a rod to a turning red wheel
hourglass: yellow sand runs from the top half of a glass to the bottom half, where a heap grows
dripping tap: a silver tap lets drops fall one by one into a blue pool that ripples at the side
kettle: a red kettle on a stove with curls of white steam rising and swaying
coffee cup: a white cup of coffee on a table with three wavy lines of steam
fan: a blue desk fan with four blades turns, first slowly and then fast
record player: a black record with a red label turns under a silver arm
piano keys: a row of white and black piano keys go down one after another, each lighting up in its own colour
equaliser: twenty upright bars jump up and down like music, green low down, yellow above, red at the top
sound wave: three smooth waves of different colours run across a black screen and cross each other
radar: a round green radar screen with a turning line, and dots that light up as it passes and then fade
heartbeat line: a green line runs across a dark grid with a sharp beat in it every second
double helix: two strands of coloured dots wind around each other and turn, joined by pale rungs
atom: a red middle with three blue dots running round it on tilted oval paths
dancing dots: a circle of twelve coloured dots, each moving in and out in turn
flowing arrows: a grid of short lines that turn together as if a wind blew over them
kaleidoscope: a six-sided pattern of bright triangles that turns and changes colour
growing circles: coloured circles start in the middle one after another and grow until they leave the screen
moire: two sets of thin rings slide over each other and make moving patterns
spirograph: a bright line draws a looping flower pattern bit by bit, its colour changing as it goes
lissajous: a glowing dot draws a smooth figure of loops and its trail fades
square spiral: rings of coloured squares, one inside another, each turned a little more, all turning
woven stripes: bands of red, blue and yellow cross over and under each other and slide along
pixel rain: columns of green dots fall down a black screen at different speeds, bright at the bottom and fading above
pyramid: a solid pyramid with four sides in different shades turns slowly under a light
ball of dots: a ball made of three hundred dots turns, the near ones bright and the far ones dim
ring of dots: a fat ring like a doughnut, made of shaded dots, tumbles round two axes
flag: a flag with three coloured stripes waves on a pole, light and dark moving along it
paper plane: a white paper plane glides in loops over soft blue clouds
castle: a grey castle with three towers, red flags waving on them and a yellow window going on and off
pirate ship: a brown ship with a black sail rocks on dark green waves under a big moon
bridge: a red hanging bridge over blue water with small cars going both ways
harbour: three fishing boats of different colours bob at their own pace on calm water
island: a small yellow island with one palm tree that sways, waves around it
farm: a red barn, a green field, and a sun that goes up and over while the sky changes colour
pine forest: rows of dark pine trees with a pale moon moving slowly behind them
robot: a square blue robot waves one arm while its eyes and chest lights blink
ghost: a pale ghost with two dark eyes floats up and down, the bottom of its sheet rippling
pumpkin: an orange pumpkin with a cut-out face whose inside light flickers
wizard hat: a purple hat with yellow stars that sparkle one after another
treasure chest: a brown chest opens and yellow light and small gold dots rise out of it
eye: a big eye with a blue ring looks left and right and blinks
smiling face: a round yellow face winks, smiles wider and goes back
juggler: a stick figure in a red shirt juggles three coloured balls in an arc
walking figure: a white stick figure walks on the spot with swinging arms and legs while the ground slides past
ping pong: two white paddles follow a small ball that bounces between them, with a dashed line in the middle
space invaders: rows of green creatures step left and right and down over a small white ship that fires upwards
snake game: a green snake made of squares moves over a dark grid towards a red square and grows when it reaches it
falling blocks: coloured blocks made of four squares fall and stack up at the bottom
brick game: a ball knocks out rows of coloured bricks above a white paddle that follows it
""".strip().splitlines()]
# the twelve the site asks for, word for word: only ever a test (demo_modal.py --test), never a row
TEST = [line.split(": ", 1) for line in """
tree: a tree grows from the ground, branch by branch, over eight seconds, then leaves appear at the tips. Under a night sky with stars
stars: flying through stars: they start near the middle and rush outwards, getting brighter and bigger
fire: a fire burning along the bottom of the screen, its flames going from white to yellow to red to black as they rise
planet: a round planet lit from the left, with coloured bands that turn, a dark side, and a small moon that goes around it
snow: snow falls on dark hills at night, with a small house whose window is lit
rain: drops fall on a pond seen from above, and each makes a ring that grows and fades. Rings that meet add up
life: Conway's Game of Life on a wrapping board of 80 by 45 cells, two pixels a cell, from a random start. New cells are bright and old ones change colour
city: a city skyline at night with lit windows that go on and off, and fireworks bursting above it
cube: a wire cube with thick, coloured edges turns in space around two axes, seen in perspective
sort: 80 coloured bars of random heights get sorted by a real sorting algorithm, a few swaps a frame, then shuffle and start again
maze: a maze is carved by depth-first search, then the way from corner to corner is found and drawn in bright colour, then it starts again
sea: a sunset over the sea: a sky that goes from purple to orange, a round sun, and waves that glitter below it
""".strip().splitlines()]


def self_check():
    """Names are single, and none is a scene of the test."""
    names = [n for n, _ in SCENES]
    assert len(set(names)) == len(names) >= 130, len(names)
    assert len(TEST) == 12 and not {n for n, _ in TEST} & set(names)
    print(f"demo_scenes ok: {len(names)} scenes")


if __name__ == "__main__":
    self_check()
