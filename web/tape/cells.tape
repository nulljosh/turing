# A row of cells, and one rule for making the next row from it: every cell looks at itself and its two
# neighbours. Rule 110 is the famous one, because it can work out anything a computer can. Try 30 or 90.
var RULE = 110

# Bit k of n: the rule's answer for one of the eight things a cell can see.
fn bit(n, k) {
  while k > 0 {
    n = n / 2
    k = k - 1
  }
  return n % 2
}

fn main() {
  var row = alloc(64)
  var below = alloc(64)
  row[63] = 1
  var y = 0
  while y < 64 {
    var x = 0
    while x < 64 {
      var left = 0
      var right = 0
      if x > 0 { left = row[x - 1] }
      if x < 63 { right = row[x + 1] }
      if row[x] {
        plot(x, y, y / 3 % 5 + 1)
      }
      below[x] = bit(RULE, left * 4 + row[x] * 2 + right)
      x = x + 1
    }
    var swap = row
    row = below
    below = swap
    y = y + 1
  }
}
