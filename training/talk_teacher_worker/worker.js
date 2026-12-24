// The TEACHER of training/talk_teacher.py: runs {"model", "input"} (or "form", for the picture models) on Workers AI and answers {"ms", "out"} or {"error"}.
// Local only, never deployed: cd training/talk_teacher_worker && npx wrangler dev --port 8797
export default { async fetch(req, env) {
  const { model, input, form } = await req.json(); const t = Date.now();
  try {
    let arg = input;
    if (form) { const f = new FormData(); for (const k in form) f.append(k, String(form[k])); const r = new Response(f); arg = { multipart: { body: r.body, contentType: r.headers.get("content-type") } }; }
    const o = await env.AI.run(model, arg);
    if (o instanceof ReadableStream || o instanceof Response) { const b = await new Response(o.body || o).arrayBuffer(); return Response.json({ ms: Date.now()-t, out: { image: Buffer.from(b).toString("base64") } }); }
    return Response.json({ ms: Date.now()-t, out: o });
  } catch (e) { return Response.json({ ms: Date.now()-t, error: String(e.message || e) }); }
} };
