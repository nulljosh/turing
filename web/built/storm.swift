import Foundation

let W = 160
let H = 90 // pixels; terminal is 160x45 cells of half blocks
let TAU: Float = 2 * Float.pi
let PI: Float = Float.pi

func clamp(_ v: Float) -> UInt8 {
    UInt8(max(0.0, min(255.0, v)))
}

func hash(_ n: Float) -> Float {
    abs((sin(n * 12.9898) * 43758.5453).truncatingRemainder(dividingBy: 1.0))
}

// geometry of the scene
func towerHalfWidth(_ y: Float) -> Float {
    3.5 + (y - 16.0) * 0.11
}

func beamIntensity(_ x: Float, _ y: Float, _ t: Float) -> Float {
    let (lx, ly): (Float, Float) = (128.0, 14.0) // the lamp
    let (dx, dy) = (x - lx, y - ly)
    let dist = (dx * dx + dy * dy).squareRoot()
    let ang = t * 1.4
    var d = atan2(dy, dx) - ang
    d = d.truncatingRemainder(dividingBy: TAU)
    if d > PI { d -= TAU }
    if d < -PI { d += TAU }
    let cone = max(0.0, (0.45 - abs(d)) / 0.45)
    return cone * cone * exp(-dist / 70.0)
}

// four rows of swell, back to front: base height, amplitude and speed grow toward the viewer
let rowBase: [Float] = [58.0, 66.0, 74.0, 82.0]
let rowAmp: [Float] = [1.6, 2.6, 3.6, 4.6]
let rowSpeed: [Float] = [0.9, 1.4, 1.9, 2.4]

func swell(_ x: Float, _ t: Float, _ i: Int) -> Float {
    let s = rowSpeed[i]
    var h = sin(x * 0.16 + t * s) + 0.55 * sin(x * 0.07 - t * s * 0.7)
    if i >= 2 { h += 0.3 * sin(x * 0.31 + t * s * 1.6) }
    return rowBase[i] + h * rowAmp[i]
}

// the height of the sea surface a boat rides on (the second row from the front)
func seaSurface(_ x: Float, _ t: Float) -> Float {
    swell(x, t, 2)
}

// distance from a point to a segment, squared
func segDist2(_ px: Float, _ py: Float, _ ax: Float, _ ay: Float, _ bx: Float, _ by: Float) -> Float {
    let (ux, uy) = (bx - ax, by - ay)
    let len2 = ux * ux + uy * uy
    let s = max(0.0, min(1.0, ((px - ax) * ux + (py - ay) * uy) / len2))
    let (cx, cy) = (ax + s * ux, ay + s * uy)
    return (px - cx) * (px - cx) + (py - cy) * (py - cy)
}

// a branching lightning bolt, different each flash
func boltHit(_ xf: Float, _ yf: Float, _ seed: UInt32) -> Bool {
    var s = seed &* 2654435761 &+ 1
    var px = 8.0 + hash(Float(seed)) * 34.0
    var py: Float = 16.0
    while py < 62.0 {
        let nx = px + (hash(Float(s)) - 0.5) * 14.0
        let ny = py + 5.0 + hash(Float(s) + 7.0) * 4.0
        s = s &* 1664525 &+ 1013904223
        if segDist2(xf, yf, px, py, nx, ny) < 4.0 {
            return true
        }
        if hash(Float(s) + 3.0) < 0.4 {
            let bx = nx + (hash(Float(s) + 11.0) - 0.5) * 24.0
            let by = ny + hash(Float(s) + 13.0) * 14.0
            if segDist2(xf, yf, nx, ny, bx, by) < 2.0 {
                return true
            }
        }
        px = nx
        py = ny
    }
    return false
}

// the boat's tilt: follows the wave slope, smoothed over time and never past 12 degrees
var boatTilt: Float = 0.0
func updateBoatTilt(_ t: Float) {
    let bx: Float = 26.0
    let raw = atan((swell(bx + 1.5, t, 2) - swell(bx - 1.5, t, 2)) * 0.75)
    let target = max(-12.0 * PI / 180.0, min(12.0 * PI / 180.0, raw))
    let k = 1.0 - exp(-0.15) // smoothing per frame at 20 fps
    boatTilt += (target - boatTilt) * Float(k)
}

func scene(_ x: Int, _ y: Int, _ t: Float) -> (Float, Float, Float) {
    let (xf, yf) = (Float(x), Float(y))
    let beam = beamIntensity(xf, yf, t)
    let half = towerHalfWidth(yf)

    // lamp room at the top of the tower
    if yf < 16.0 && xf > 124.5 && xf < 131.5 && yf > 11.0 {
        let flash = 120.0 * max(0.0, cos(-t * 1.4))
        return (255.0 + flash, 230.0 + flash, 160.0 + flash)
    }

    // the white tower with two dark bands
    if yf >= 16.0 && yf < 58.0 && abs(xf - 128.0) < half {
        let band = (yf > 32.0 && yf < 36.0) || (yf > 44.0 && yf < 48.0)
        var (r, g, b): (Float, Float, Float) = band ? (40.0, 45.0, 60.0) : (225.0, 230.0, 238.0)
        // the beam grazes the tower edge
        if abs(xf - 128.0) > half - 1.5 {
            r += beam * 180.0
            g += beam * 160.0
            b += beam * 70.0
        }
        return (r, g, b)
    }

    // black rocks the lighthouse stands on
    if yf >= 56.0 && yf < 66.0 && xf > 106.0 && xf < 150.0 {
        let top = 58.0 + sin(xf * 0.31) * 2.0
        if yf > top {
            let s = 18.0 + beam * 100.0
            return (s, s + 2.0, s + 6.0)
        }
    }

    // tall white spray where the waves hit the rocks
    if yf >= 48.0 && yf < 66.0 {
        let d = min(abs(xf - 108.0), abs(xf - 148.0))
        if d < 7.0 {
            let sp = (1.0 - d / 7.0)
                * exp(-(yf - 59.0) * (yf - 59.0) / 26.0)
                * (0.5 + 0.5 * sin(xf * 2.7 + t * 23.0))
                * (0.6 + 0.4 * sin(t * 13.0 + xf * 0.9))
            if sp > 0.3 {
                let w = 120.0 + sp * 135.0 + beam * 80.0
                return (w, w + 8.0, w + 14.0)
            }
        }
    }

    if yf >= 58.0 {
        // rolling sea: nearer rows cover the ones behind them
        var (r, g, b): (Float, Float, Float) = (0, 0, 0)
        var hit = false
        for i in (0...3).reversed() {
            let top = swell(xf, t, i)
            if yf >= top {
                // one deep blue-green per row, darker at the back, lighter at the front
                let d = Float(i) / 3.0
                r = 6.0 + d * 14.0
                g = 30.0 + d * 34.0
                b = 44.0 + d * 40.0
                // a thin pale crest where the wave is steep or high
                let steep = abs(swell(xf + 1.5, t, i) - swell(xf - 1.5, t, i))
                if yf - top < 1.6 && (steep > 1.4 || yf - top < 1.0) {
                    let f = min(1.0, 0.35 + steep * 0.4)
                    r += f * 150.0
                    g += f * 150.0
                    b += f * 140.0
                }
                hit = true
                break
            }
        }
        if !hit { return (0, 0, 0) }
        r += beam * 150.0
        g += beam * 130.0
        b += beam * 55.0

        // the warm window glows on the water below the boat
        let bx: Float = 26.0
        let by = swell(bx, t, 2)
        let slope = tan(boatTilt)
        let u = xf - bx
        let v = yf - by + u * slope
        if v >= 0.0 && v < 5.0 && abs(u) < 6.0 {
            let gl = (1.0 - v / 5.0) * max(0.0, 1.0 - abs(u) / 6.0)
            r += gl * 130.0
            g += gl * 75.0
            b += gl * 15.0
        }

        // a small fishing boat riding the second row from the front
        if abs(u) < 8.0 && v >= 0.0 && v < 3.5 - abs(u) * 0.28 {
            return (170.0, 40.0, 32.0) // the red hull
        }
        if abs(u) < 5.0 && v > -3.0 && v < 0.0 {
            return (235.0, 235.0, 240.0) // the white cabin
        }
        if u > -1.5 && u < 1.5 && v > -2.2 && v < -1.0 {
            return (255.0, 235.0, 60.0) // one bright warm yellow window
        }
        if abs(u - 5.0) < 0.6 && v > -7.0 && v < 0.0 {
            return (50.0, 35.0, 28.0) // the mast
        }
        return (r, g, b)
    }

    // dark blue night sky with clouds racing past, filling the sky to the top
    let cb = 26.0 + sin(xf * 0.06 + t * 7.0) * 5.0 + sin(xf * 0.17 - t * 9.0) * 3.0
    var (r, g, b): (Float, Float, Float)
    if yf < cb {
        let sh = 0.7 + 0.3 * sin(xf * 0.11 + t * 5.0)
        (r, g, b) = (26.0 * sh, 30.0 * sh, 44.0 * sh) // the cloud bank
    } else {
        (r, g, b) = (6.0 + yf * 0.10, 10.0 + yf * 0.12, 32.0 + yf * 0.25)
    }
    // the beam lights the sky and the tower's silhouette edge
    let edge = yf >= 16.0 && yf < 58.0 && abs(abs(xf - 128.0) - half) < 1.5
    let boost: Float = edge ? 2.0 : 1.0
    r += beam * 200.0 * boost
    g += beam * 180.0 * boost
    b += beam * 80.0 * boost

    // slanting rain, brighter inside the beam
    let rx = xf + yf * 0.55 + t * 90.0
    let cell = (rx / 9.0).rounded(.down)
    if hash(cell) > 0.55 && rx.truncatingRemainder(dividingBy: 9.0) < 0.7 {
        let w = 55.0 + beam * 200.0
        r += w
        g += w + 5.0
        b += w + 15.0
    }
    return (r, g, b)
}

func pixel(_ x: Int, _ y: Int, _ t: Float) -> (UInt8, UInt8, UInt8) {
    var (r, g, b) = scene(x, y, t)
    // lightning: a bolt every two seconds lights the whole scene for four frames
    let phase = t.truncatingRemainder(dividingBy: 2.0)
    if phase < 0.2 {
        let seed = UInt32(t / 2.0)
        if boltHit(Float(x), Float(y), seed) {
            return (255, 255, 255)
        }
        let f = (0.2 - phase) / 0.2
        r += f * 220.0
        g += f * 220.0
        b += f * 240.0
    }
    return (clamp(r), clamp(g), clamp(b))
}

// one flat array of bytes: W*H*3, fast to fill and read back
var pix = [UInt8](repeating: 0, count: W * H * 3)

func renderPixels(_ t: Float) {
    var i = 0
    for y in 0..<H {
        for x in 0..<W {
            let (r, g, b) = pixel(x, y, t)
            pix[i] = r; pix[i + 1] = g; pix[i + 2] = b
            i += 3
        }
    }
}

func frame(_ t: Float) -> String {
    renderPixels(t)
    var s = "\u{1b}[H"
    s.reserveCapacity(W * H * 3 / 2 + 64)
    var i = 0
    for _ in 0..<(H / 2) {
        for _ in 0..<W {
            let tr = pix[i], tg = pix[i + 1], tb = pix[i + 2]
            let br = pix[i + W * 3], bg = pix[i + W * 3 + 1], bb = pix[i + W * 3 + 2]
            i += 3
            s += "\u{1b}[38;2;\(tr);\(tg);\(tb)m\u{1b}[48;2;\(br);\(bg);\(bb)m\u{2580}"
        }
        i += W * 3
        s += "\u{1b}[0m\n"
    }
    return s
}

let secs: Double = CommandLine.arguments.count > 1 ? (Double(CommandLine.arguments[1]) ?? 12.0) : 12.0
let frameTime: Double = 1.0 / 20.0
print("\u{1b}[2J\u{1b}[?25l", terminator: "")
let start = Date().timeIntervalSince1970
while true {
    let elapsed = Date().timeIntervalSince1970 - start
    if elapsed >= secs { break }
    print(frame(Float(elapsed)), terminator: "")
    updateBoatTilt(Float(elapsed))
    let spent = Date().timeIntervalSince1970 - start
    let left = frameTime - (spent - elapsed)
    if left > 0 { usleep(useconds_t(left * 1_000_000.0)) }
}
print("\u{1b}[0m\u{1b}[?25h")
