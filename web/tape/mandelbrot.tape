# The Mandelbrot set. Each cell of the picture stands for a number c. Start z at nothing and keep
# doing z = z * z + c: if z never runs away, c is in the set. The rest are coloured by how long they lasted.
#
# The machine only has whole numbers, so 4096 stands for one.
var ONE = 4096

fn lasts(cx, cy) {
  var x = 0
  var y = 0
  var n = 0
  while n < 60 {
    var xx = x * x / ONE
    var yy = y * y / ONE
    if xx + yy > 4 * ONE {
      return n
    }
    y = 2 * x * y / ONE + cy
    x = xx - yy + cx
    n = n + 1
  }
  return -1
}

fn main() {
  var py = 0
  while py < 64 {
    var px = 0
    while px < 64 {
      var n = lasts((px - 44) * ONE / 21, (py - 32) * ONE / 21)
      if n < 0 {
        plot(px, py, 6)
      } else if n > 2 {
        plot(px, py, n % 5 + 1)
      }
      px = px + 1
    }
    py = py + 1
  }
}
