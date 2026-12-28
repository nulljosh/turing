# The sieve of Eratosthenes, on the tape: cross out every multiple of each number that is still standing.
fn main() {
  var top = 200
  var crossed = alloc(top + 1)
  var count = 0
  var p = 2
  while p <= top {
    if not crossed[p] {
      putn(p)
      putc(' ')
      count = count + 1
      var m = p * p
      while m <= top {
        crossed[m] = 1
        m = m + p
      }
    }
    p = p + 1
  }
  puts("\n")
  putn(count)
  puts(" primes up to ")
  putn(top)
  puts("\n")
}
