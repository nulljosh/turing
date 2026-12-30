let m;
onmessage = ({ data: d }) => {
  if (d.wasm) { m = new WebAssembly.Instance(new WebAssembly.Module(d.wasm)).exports; return; }
  const out = new Uint8ClampedArray(d.w * 4 * d.ys.length), ram = new Uint8Array(m.memory.buffer);
  if (m.shift) m.shift(d.j, d.j);
  d.ys.forEach((y, i) => { m.row(y, d.w, d.h, d.t); out.set(ram.subarray(1048576, 1048576 + d.w * 4), i * d.w * 4); });
  postMessage({ out, ys: d.ys }, [out.buffer]);
};
