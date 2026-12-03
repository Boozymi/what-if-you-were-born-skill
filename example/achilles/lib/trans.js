// trans.js – soft transitions between two shots (window.TRANS). See QUALITY.md, "Cuts and transitions".
// The reference videos mix hard cuts with a few soft moves; these two are the ones used most:
//   whip: a fast sideways pan with motion blur – both pictures side by side, 7 frames around the cut (4 before, 3 after)
//   push: the new picture slides up from below and pushes the old one out (a new page)
// Two more are built per shot, because they depend on the picture: a zoom THROUGH an object (a book card, a window) that
// becomes the next scene, and a scene that shrinks into an old photo before a red circle is drawn on it.
// Usage in a scene (after the shots have their frame ranges SH[k] = { a, b }):
//   const KIND = { 'Years pass,': 'whip', "You're number one": 'push' };   // keyed by the cue of the shot you cut INTO
//   const T = TRANS.at(f, SH, k => KIND[SHOTS[k].cue]);                       // null, or { from, to, kind, u }
//   if (T) { const A = layer(T.from), B = layer(T.to); const m = TRANS.mix(T.kind, A.pic, B.pic, T.u); pic = m.pic; defs += m.defs; }
//   else pic = layer(i).pic;
// layer(k) draws shot k with its own camera and look; pass the frame within the shot as usual.
// Measuring: the cut detector does not count whips and pushes as cuts – plan the density with that in mind (QUALITY.md).
(() => {
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const ease = u => u * u * (3 - 2 * u);
  const easeOut = u => 1 - (1 - u) ** 3;
  const BEFORE = 4, LEN = 7;          // the move starts 4 frames before the cut and lasts 7 frames
  // which transition is running at frame f? kindOf(k) gives the kind for the cut into shot k (or a falsy value = hard cut)
  function at(f, SH, kindOf) {
    let i = SH.length - 1;
    while (i > 0 && f < SH[i].a) i--;
    const K = k => k > 0 && k < SH.length && kindOf(k);
    const to = K(i + 1) && f >= SH[i + 1].a - BEFORE ? i + 1 : K(i) && f < SH[i].a + (LEN - BEFORE) ? i : null;
    if (to == null) return null;
    return { from: to - 1, to, kind: K(to), u: clamp((f - (SH[to].a - BEFORE)) / LEN) };
  }
  // the two pictures A (old) and B (new) at progress u (0..1) → { pic, defs }
  let uid = 0;
  function mix(kind, A, B, u) {
    if (kind === 'whip') {
      const e = ease(u), dx = -1920 * e, blur = 70 * Math.sin(Math.PI * u), fid = `whip${++uid}`;
      return {
        defs: `<filter id="${fid}" x="-10%" y="0" width="120%" height="100%"><feGaussianBlur stdDeviation="${blur.toFixed(1)} 0"/></filter>`,
        pic: `<g filter="url(#${fid})"><g transform="translate(${dx.toFixed(1)} 0)">${A}</g><g transform="translate(${(dx + 1920).toFixed(1)} 0)">${B}</g></g>`,
      };
    }
    if (kind === 'push') {
      const dy = -1080 * easeOut(u);
      return { defs: '', pic: `<g transform="translate(0 ${dy.toFixed(1)})">${A}</g><g transform="translate(0 ${(dy + 1080).toFixed(1)})">${B}</g>` };
    }
    return { defs: '', pic: u < 0.5 ? A : B };
  }
  // a camera with zoom for the zoom-through moves: centre (x, y), zoom z, plus the slow float that never stops (l = frame in shot)
  function camZ(x, y, z, l = 0) {
    const hx = 960 / z, hy = 540 / z;
    x = clamp(x + Math.sin(l / 41) * 7, hx, 1920 - hx); y = clamp(y + Math.cos(l / 53) * 4.2, hy, 1080 - hy);
    return `translate(960 540) scale(${z.toFixed(4)}) translate(${(-x).toFixed(2)} ${(-y).toFixed(2)})`;
  }
  window.TRANS = { at, mix, camZ, BEFORE, LEN };
})();
