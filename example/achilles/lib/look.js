// look.js – the clean episode look that goes over every frame (window.LOOK). See QUALITY.md, "Look".
// Our sets come out of the set builder flat and bright; the reference videos are moody (luma ~0.28, saturation ~0.49,
// deep corners, warm highlights). The look has four layers, in this order:
//   1. pool  (optional per shot): a pool of light where the action is, the rest of the frame falls off into shadow
//   2. vignette: dark corners
//   3. grade: one curve per channel (gamma + contrast + split tone) + saturation, one SVG filter over the picture
//   4. grain: off by default – the reference videos look clean, a paper grain reads as dirt
// Usage: LOOK.wrap(svgBody, gradeOverride?, { pool: {x, y, r, k}, vig: 0..1, grain: 0..1, f })
//   gradeOverride: 'r,g,b,sat,con,cool,warm' string (for tuning) or null for GRADE below.
// Clean defaults (QUALITY.md): vignette 0.75, pool darkness at most 0.5, no grain. Labels go ON TOP of the look (not graded).
// GRADE is a neutral starting point; fit your own on ~60 sample frames: python ../../tools/grade_fit.py fit <frames> <target.json> --neutral
(() => {
  // Split tone: the shadows keep their blue (nights stay navy), only the highlights turn a little amber (lamps, skin, dusk).
  // A plain warm gamma turns blue nights purple.
  const GRADE = { r: 1.2, g: 1.2, b: 1.2, sat: 1.2, con: 1.1, cool: 0, warm: 0.02 };
  const COOL = [-0.8, 0.5, 1.0], WARM = [1.0, 0.4, -1.0];
  let uid = 0;
  const id = p => `${p}${++uid}`;
  // one 33-point curve per channel: gamma, contrast around 0.4, split tone (same formula as tools/grade_fit.py)
  function table(G, ch) {
    const gm = [G.r, G.g, G.b][ch], v = [];
    for (let i = 0; i <= 32; i++) {
      const x = i / 32, s = 6.75 * x * (1 - x) ** 2, h = 6.75 * x * x * (1 - x);
      v.push(Math.min(1, Math.max(0, (x ** gm - 0.4) * G.con + 0.4 + G.cool * COOL[ch] * s + G.warm * WARM[ch] * h)).toFixed(4));
    }
    return v.join(' ');
  }
  function gradeDefs(G, fid) {
    return `<filter id="${fid}" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB">
      <feComponentTransfer><feFuncR type="table" tableValues="${table(G, 0)}"/><feFuncG type="table" tableValues="${table(G, 1)}"/><feFuncB type="table" tableValues="${table(G, 2)}"/></feComponentTransfer>
      <feColorMatrix type="saturate" values="${G.sat}"/></filter>`;
  }
  // a pool of light: everything outside the ellipse darkens towards a deep blue-black (k = how dark the outside gets, max 0.5)
  function pool(p) {
    if (!p) return '';
    const gid = id('pool'), k = Math.min(p.k ?? 0.5, 0.5);
    return `<defs><radialGradient id="${gid}" gradientUnits="userSpaceOnUse" cx="${p.x}" cy="${p.y}" r="${p.r || 700}" gradientTransform="translate(${p.x} ${p.y}) scale(${p.sx || 1.25} 1) translate(${-p.x} ${-p.y})">
      <stop offset="0.35" stop-color="#0a0812" stop-opacity="0"/><stop offset="1" stop-color="#0a0812" stop-opacity="${k}"/></radialGradient></defs>
      <rect width="1920" height="1080" fill="url(#${gid})"/>`;
  }
  function vignette(v = 0.75) {
    if (!v) return '';
    const gid = id('vig');
    return `<defs><radialGradient id="${gid}" cx="0.5" cy="0.47" r="0.72"><stop offset="0.45" stop-color="#07060a" stop-opacity="0"/>
      <stop offset="0.8" stop-color="#07060a" stop-opacity="${(0.42 * v).toFixed(2)}"/><stop offset="1" stop-color="#07060a" stop-opacity="${(0.82 * v).toFixed(2)}"/></radialGradient></defs>
      <rect width="1920" height="1080" fill="url(#${gid})"/>`;
  }
  function grain(g = 0, f = 0) {
    if (!g) return '';
    const fid = id('grain');
    return `<defs><filter id="${fid}" x="0" y="0" width="1" height="1"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="${f % 7}"/>
      <feColorMatrix type="matrix" values="0 0 0 0 0.5  0 0 0 0 0.45  0 0 0 0 0.4  0 0 0 0.9 -0.35"/></filter></defs>
      <rect width="1920" height="1080" filter="url(#${fid})" opacity="${(0.10 * g).toFixed(2)}" style="mix-blend-mode:overlay"/>`;
  }
  function parse(q) {
    if (!q) return GRADE;
    const v = q.split(',').map(Number);
    return { r: v[0], g: v[1], b: v[2], sat: v[3], con: v[4] ?? 1, cool: v[5] ?? 0, warm: v[6] ?? 0 };
  }
  function wrap(body, gradeOverride = null, o = {}) {
    const fid = id('grade');
    return `<defs>${gradeDefs(parse(gradeOverride), fid)}</defs><g filter="url(#${fid})">${body}${pool(o.pool)}${vignette(o.vig ?? 0.75)}</g>${grain(o.grain ?? 0, o.f || 0)}`;
  }
  window.LOOK = { GRADE, wrap, pool, vignette, grain, gradeDefs };
})();
