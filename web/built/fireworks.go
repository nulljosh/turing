package main

import (
	"fmt"
	"math"
	"math/rand"
	"os"
	"strconv"
	"strings"
	"sync"
	"time"
)

// Terminal: 160 columns x 45 rows of half blocks = 160x90 pixels.
const (
	W     = 160 // pixels wide  (terminal columns)
	H     = 90  // pixels tall  (2 per terminal row)
	ROWS  = 45
	WATER = 72 // pixel row 0..71 sky+city, 72..89 water
	FPS   = 20
)

// F is a floating-point colour; the frame is composed additively so light blends.
type F struct{ r, g, b float64 }

type C struct{ r, g, b uint8 }

func clamp(v float64) uint8 {
	if v > 255 {
		return 255
	}
	if v < 0 {
		return 0
	}
	return uint8(v)
}

func (f F) toC() C { return C{clamp(f.r), clamp(f.g), clamp(f.b)} }

// Particle is one spark: a 2x2 dot with a tail, or a brief white core flash.
type Particle struct {
	x, y, px, py float64
	vx, vy       float64
	life, max    int
	r, g, b      float64
	drag, grav   float64
	core         bool // white-hot core flash instead of a spark
}

// Flash is the half-second of light an explosion casts on the scene.
type Flash struct {
	x, y    float64
	r, g, b float64
	age     int
}

const flashLife = 10 // frames = 0.5 s at 20 fps

type Scene struct {
	mu         sync.Mutex
	particles  []Particle
	flashes    []Flash
}

func (s *Scene) add(ps []Particle, fl Flash) {
	s.mu.Lock()
	s.particles = append(s.particles, ps...)
	if fl.age == 0 && (fl.r > 0 || fl.g > 0 || fl.b > 0) {
		s.flashes = append(s.flashes, fl)
	}
	s.mu.Unlock()
}

// rocket is one goroutine: rise with a sparking trail, then burst high up.
func rocket(sc *Scene, x float64) {
	ty := 20 + rand.Float64()*20 // burst centre between rows 20 and 40
	y := float64(WATER - 2)
	vy := -(1.5 + rand.Float64()*0.5)
	vx := (rand.Float64() - 0.5) * 0.2
	hue := rand.Intn(360)
	for y > ty {
		time.Sleep(40 * time.Millisecond)
		y += vy
		vy *= 0.99
		x += vx
		sc.add([]Particle{{
			x: x + (rand.Float64()-0.5)*0.7, y: y + (rand.Float64()-0.5)*0.7,
			px: x, py: y + 1,
			vx: (rand.Float64() - 0.5) * 0.1, vy: rand.Float64() * 0.15,
			life: 5 + rand.Intn(4), max: 9,
			r: 255, g: 210, b: 150,
			drag: 0.95, grav: 0.02,
		}}, Flash{})
	}
	burst(sc, x, y, hue)
}

// burst throws about 60 sparks out to a radius of 18..26 pixels.
func burst(sc *Scene, x, y float64, hue int) {
	R := 18 + rand.Float64()*8
	if y < R+1 { // keep the whole ball on screen
		y = R + 1
	}
	if x < R+2 {
		x = R + 2
	} else if x > W-R-2 {
		x = W - R - 2
	}
	const drag = 0.96
	v := R * (1 - drag) / drag // speed so the drift sums to about R
	base := hsv(hue, 0.9, 1.0)
	willow := rand.Intn(4) == 0
	n := 56 + rand.Intn(10)
	ps := make([]Particle, 0, n+1)
	for i := 0; i < n; i++ {
		a := rand.Float64() * 2 * math.Pi
		s := v * (0.55 + rand.Float64()*0.45)
		if willow { // gold, heavy droop, long life
			s = v * (0.4 + rand.Float64()*0.6)
			ps = append(ps, Particle{x, y, x, y, math.Cos(a) * s, math.Sin(a) * s,
				55 + rand.Intn(15), 70, 255, 190 + rand.Float64()*40, 60, 0.975, 0.032, false})
		} else {
			ps = append(ps, Particle{x, y, x, y, math.Cos(a) * s, math.Sin(a) * s,
				42 + rand.Intn(14), 56, base.r, base.g, base.b, drag, 0.018, false})
		}
	}
	// white-hot core flash, about 6 pixels wide
	ps = append(ps, Particle{x, y, x, y, 0, 0, 3, 3, 255, 250, 230, 1, 0, true})
	sc.add(ps, Flash{x, y, base.r, base.g, base.b, 0})
}

func hsv(h int, s, v float64) F {
	f := float64(h%360) / 60.0
	i := int(f)
	f -= float64(i)
	p := v * (1 - s)
	q := v * (1 - s*f)
	t := v * (1 - s*(1-f))
	var r, g, b float64
	switch i {
	case 0:
		r, g, b = v, t, p
	case 1:
		r, g, b = q, v, p
	case 2:
		r, g, b = p, v, t
	case 3:
		r, g, b = p, q, v
	case 4:
		r, g, b = t, p, v
	default:
		r, g, b = v, p, q
	}
	return F{r * 255, g * 255, b * 255}
}

type Building struct {
	x, w, h int // h in pixels above the waterline
	windows [][2]int
	spire   bool
	tank    bool
}

func skyline() (back, front []Building) {
	// back row: flat blue-grey towers, 12..22 tall
	for x := 0; x < W; {
		w := 8 + rand.Intn(9)
		if x+w > W {
			w = W - x
		}
		back = append(back, Building{x, w, 12 + rand.Intn(11), nil, false, false})
		x += w
	}
	// front row: near-black towers, 10..34 tall, 5..18 wide
	for x := -2; x < W; {
		w := 5 + rand.Intn(14)
		h := 10 + rand.Intn(25)
		b := Building{x, w, h, nil, rand.Intn(5) == 0, rand.Intn(6) == 0}
		// windows: warm yellow 2x2, lit only in small clusters
		clusters := 1 + w/6
		for c := 0; c < clusters; c++ {
			cx := 1 + rand.Intn(w-3)
			cy := 2 + rand.Intn(h-5)
			for dy := 0; dy < 2; dy++ {
				for dx := 0; dx < 2; dx++ {
					if rand.Intn(4) != 0 {
						b.windows = append(b.windows, [2]int{cx + dx*3, cy + dy*3})
					}
				}
			}
		}
		front = append(front, b)
		x += w + rand.Intn(3)
	}
	return back, front
}

type Star struct {
	x, y int
	b    float64
}

func main() {
	seconds := 12.0
	if len(os.Args) > 1 {
		if d, err := strconv.ParseFloat(os.Args[1], 64); err == nil && d > 0 {
			seconds = d
		}
	}
	rand.Seed(time.Now().UnixNano())
	back, front := skyline()
	stars := make([]Star, 34)
	for i := range stars {
		stars[i] = Star{rand.Intn(W), rand.Intn(34), 0.3 + rand.Float64()*0.5}
	}
	moonX, moonY := 146, 8

	fmt.Print("\x1b[?1049h\x1b[?25l\x1b[2J") // alt screen, hide cursor, clear
	defer fmt.Print("\x1b[?25h\x1b[?1049l")   // restore on exit

	sc := &Scene{}
	stopSpawning := time.After(time.Duration((seconds - 2.0) * float64(time.Second)))
	go func() {
		for {
			select {
			case <-stopSpawning:
				return
			default:
			}
			n := 2 + rand.Intn(2) // two or three at a time
			for i := 0; i < n; i++ {
				go rocket(sc, 15+rand.Float64()*float64(W-30))
			}
			time.Sleep(time.Duration(700+rand.Intn(500)) * time.Millisecond)
		}
	}()

	buf := make([]F, W*H)
	var out strings.Builder
	out.Grow(W * ROWS * 24)
	tick := time.NewTicker(time.Second / FPS)
	defer tick.Stop()
	frames := int(seconds * FPS)

	for f := 0; f < frames; f++ {
		<-tick.C
		t := float64(f)

		// sky: dark navy at the top fading to violet-blue behind the roofs
		for y := 0; y < WATER; y++ {
			k := float64(y) / WATER
			r := 6 + 40*k*k
			g := 10 + 26*k*k
			b := 34 + 50*k
			r += 8 * k * k * k * k // faint warm city glow at the horizon
			g += 5 * k * k * k * k
			row := buf[y*W : y*W+W]
			for x := range row {
				row[x] = F{r, g, b}
			}
		}
		// dim stars, twinkling
		for _, s := range stars {
			tw := 0.55 + 0.45*math.Sin(t*0.35+float64(s.x)*1.7)
			v := (35 + 55*s.b) * tw
			buf[s.y*W+s.x] = F{v * 0.85, v * 0.9, v}
		}
		// small crescent moon near the top right
		for y := moonY - 5; y <= moonY+5; y++ {
			for x := moonX - 5; x <= moonX+5; x++ {
				if x < 0 || x >= W || y < 0 {
					continue
				}
				dx, dy := float64(x-moonX), float64(y-moonY)
				d := math.Sqrt(dx*dx + dy*dy)
				i := &buf[y*W+x]
				if d < 4 { // disc...
					ox, oy := dx-2.2, dy+0.8
					if ox*ox+oy*oy < 9.6 { // ...minus an offset disc = crescent
						continue
					}
					i.r += 225
					i.g += 222
					i.b += 200
				} else if d < 5.6 { // thin halo
					h := (1 - (d-4)/1.6) * 30
					i.r += h
					i.g += h
					i.b += h * 0.92
				}
			}
		}

		// update particles and flashes under lock
		sc.mu.Lock()
		alive := sc.particles[:0]
		for i := range sc.particles {
			p := &sc.particles[i]
			p.px, p.py = p.x, p.y
			p.x += p.vx
			p.y += p.vy
			p.vy += p.grav
			p.vx *= p.drag
			p.vy *= p.drag
			p.life--
			if p.life > 0 {
				alive = append(alive, *p)
			}
		}
		sc.particles = alive
		fl := sc.flashes[:0]
		for _, x := range sc.flashes {
			x.age++
			if x.age <= flashLife {
				fl = append(fl, x)
			}
		}
		sc.flashes = fl
		ps := make([]Particle, len(alive))
		copy(ps, alive)
		flashCopy := make([]Flash, len(fl))
		copy(flashCopy, fl)
		sc.mu.Unlock()

		// each explosion tints the sky softly around it for half a second
		for _, x := range flashCopy {
			fo := 1 - float64(x.age)/flashLife
			cx, cy := int(x.x), int(x.y)
			for y := cy - 34; y <= cy+34; y++ {
				if y < 0 || y >= WATER {
					continue
				}
				for xx := cx - 34; xx <= cx+34; xx++ {
					if xx < 0 || xx >= W {
						continue
					}
					d := math.Hypot(float64(xx-cx), float64(y-cy))
					if d < 34 {
						w := fo * 0.13 * (1 - d/34) * (1 - d/34)
						i := &buf[y*W+xx]
						i.r += x.r * w
						i.g += x.g * w
						i.b += x.b * w
					}
				}
			}
		}

		// back row: flat blue-grey towers
		for _, b := range back {
			top := WATER - b.h
			for y := top; y < WATER; y++ {
				shade := 1 - 0.3*float64(y-top)/float64(b.h)
				row := buf[y*W+b.x : y*W+b.x+b.w]
				for x := range row {
					row[x] = F{40 * shade, 48 * shade, 66 * shade}
				}
			}
		}
		// front row: near-black towers with spires and water tanks
		for _, b := range front {
			top := WATER - b.h
			for y := top; y < WATER; y++ {
				for x := b.x; x < b.x+b.w; x++ {
					if x >= 0 && x < W {
						buf[y*W+x] = F{10, 10, 16}
					}
				}
			}
			if b.spire {
				sx := b.x + b.w/2
				for y := top - 5; y < top; y++ {
					if sx >= 0 && sx < W && y >= 0 {
						buf[y*W+sx] = F{14, 14, 22}
					}
				}
			}
			if b.tank {
				tx := b.x + b.w/2 - 1
				for y := top - 4; y < top-1; y++ {
					for x := tx; x < tx+3; x++ {
						if x >= 0 && x < W && y >= 0 {
							buf[y*W+x] = F{16, 16, 24}
						}
					}
				}
			}
			for _, w := range b.windows {
				wy := top + w[1]
				wx := b.x + w[0]
				if wy < WATER-2 && wx >= 0 && wx < W-1 {
					flick := 0.8 + 0.2*math.Sin(t*0.9+float64(wx*3+wy*5))
					r, g, bl := 205*flick, 160*flick, 70*flick
					buf[wy*W+wx] = F{r, g, bl}
					buf[wy*W+wx+1] = F{r, g, bl}
					buf[(wy+1)*W+wx] = F{r, g, bl}
					buf[(wy+1)*W+wx+1] = F{r, g, bl}
				}
			}
		}

		// a 1 pixel rim of the flash colour on rooftops facing it
		for _, x := range flashCopy {
			fo := 1 - float64(x.age)/flashLife
			for _, b := range front {
				top := WATER - b.h
				if x.y >= float64(top) {
					continue // flash not above this roof
				}
				for px := b.x; px < b.x+b.w; px++ {
					if px < 0 || px >= W {
						continue
					}
					side := 1 - math.Abs(float64(px)-x.x)/70
					if side < 0 {
						side = 0
					}
					v := fo * 0.85 * side
					if v > 0.01 {
						i := &buf[top*W+px]
						i.r += x.r * v
						i.g += x.g * v
						i.b += x.b * v
					}
				}
			}
		}

		// sparks: 2x2 dots with 4 pixel tails, white -> colour -> dark ember
		for _, p := range ps {
			a := float64(p.life) / float64(p.max)
			if p.core {
				v := a * a
				ix, iy := int(p.x), int(p.y)
				for dy := -1; dy <= 2; dy++ {
					for dx := -3; dx <= 2; dx++ {
						w := 0.35
						if dy >= 0 && dy <= 1 && dx >= -2 && dx <= 1 {
							w = 1
						}
						plot(buf, float64(ix+dx), float64(iy+dy), 255*w*v, 250*w*v, 230*w*v)
					}
				}
				continue
			}
			r, g, b := p.r, p.g, p.b
			if a > 0.75 { // fresh: white-hot
				k := (a - 0.75) / 0.25
				r += (255 - r) * k
				g += (255 - g) * k
				b += (255 - b) * k
			}
			if a < 0.3 { // dying: dark ember
				k := a / 0.3
				r = 55 + (r-55)*k
				g = 18 + (g-18)*k
				b = 8 + (b-8)*k
			}
			// tail: 4 pixels back along the direction of travel
			sp := math.Hypot(p.vx, p.vy)
			if sp > 0.01 {
				ux, uy := p.vx/sp, p.vy/sp
				for s := 1; s <= 4; s++ {
					w := a * (1 - float64(s)/5) * 0.8
					plot(buf, p.x-ux*float64(s), p.y-uy*float64(s), r*w, g*w, b*w)
				}
			}
			plot(buf, p.x, p.y, r*a, g*a, b*a)
			plot(buf, p.x+1, p.y, r*a*0.9, g*a*0.9, b*a*0.9)
			plot(buf, p.x, p.y+1, r*a*0.9, g*a*0.9, b*a*0.9)
			plot(buf, p.x+1, p.y+1, r*a*0.8, g*a*0.8, b*a*0.8)
		}

		// water: mirror the composed sky and city with ripples
		for y := WATER; y < H; y++ {
			depth := float64(y-WATER) / float64(H-WATER)
			row := buf[y*W : y*W+W]
			for x := 0; x < W; x++ {
				srcY := 2*WATER - 1 - y + int(2*math.Sin(float64(x)*0.12+t*0.3+float64(y)*0.3))
				if srcY >= WATER {
					srcY = WATER - 1
				}
				if srcY < 0 {
					srcY = 0
				}
				sx := x + int(3*math.Sin(t*0.25+float64(y)*0.55+float64(x)*0.05))
				if sx < 0 {
					sx = 0
				} else if sx >= W {
					sx = W - 1
				}
				src := buf[srcY*W+sx]
				dim := 0.55 - 0.25*depth
				r := src.r * dim
				g := src.g * dim
				b := src.b*dim + 6*(1-depth)
				if rand.Intn(60) == 0 { // glints
					r += 40
					g += 40
					b += 45
				}
				row[x] = F{r, g, b}
			}
		}
		// each explosion shows in the water as short wavy horizontal streaks
		for _, x := range flashCopy {
			fo := 1 - float64(x.age)/flashLife
			for j := 0; j < 4; j++ {
				yy := WATER + 3 + j*3
				if yy >= H {
					break
				}
				L := 10 - j
				for dx := -L; dx <= L; dx++ {
					xx := int(x.x) + dx + int(2*math.Sin(t*0.7+float64(j)*2+float64(dx)*0.4))
					if xx < 0 || xx >= W {
						continue
					}
					w := (1 - math.Abs(float64(dx))/float64(L+1)) *
						(0.5 + 0.5*math.Sin(float64(dx)*0.9+t*0.8+float64(j)*1.7))
					v := fo * 0.5 * w
					if v > 0.01 {
						i := &buf[yy*W+xx]
						i.r += x.r * v
						i.g += x.g * v
						i.b += x.b * v
					}
				}
			}
		}

		// render as half blocks: top pixel = fg, bottom pixel = bg.
		// Escape codes only when a colour changes, to keep frames small.
		out.Reset()
		out.WriteString("\x1b[H")
		var lastFg, lastBg C = C{1, 2, 3}, C{4, 5, 6} // force first emit
		for r := 0; r < ROWS; r++ {
			top := buf[(2*r)*W : (2*r+1)*W]
			bot := buf[(2*r+1)*W : (2*r+2)*W]
			for x := 0; x < W; x++ {
				fg, bg := top[x].toC(), bot[x].toC()
				if fg != lastFg {
					fmt.Fprintf(&out, "\x1b[38;2;%d;%d;%dm", fg.r, fg.g, fg.b)
					lastFg = fg
				}
				if bg != lastBg {
					fmt.Fprintf(&out, "\x1b[48;2;%d;%d;%dm", bg.r, bg.g, bg.b)
					lastBg = bg
				}
				out.WriteString("▀")
			}
			if r < ROWS-1 {
				out.WriteByte('\n')
			}
		}
		os.Stdout.WriteString(out.String())
	}
}

// plot adds a colour at (x,y).
func plot(buf []F, x, y, r, g, b float64) {
	ix, iy := int(x), int(y)
	if ix < 0 || ix >= W || iy < 0 || iy >= WATER {
		return
	}
	i := &buf[iy*W+ix]
	i.r += r
	i.g += g
	i.b += b
}
