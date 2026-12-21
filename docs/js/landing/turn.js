// turn.js — T2 "the turn": a 36-frame procedural render sequence (tools/landing/render_ring.py turn) scrubbed by scroll.
// landing.js already writes --p on the [data-stage]; this file maps p → frame and paints it on the canvas.
// No WebGL, no library: frames are ~8 KB webp each (≈300 KB per finish), fetched only when the stage comes near.
// Reduced motion / no JS / fetch failure: the <img class="l-turn__still"> (last frame) stays visible and the notes are all shown.
(() => {
  document.documentElement.classList.add("js");
  const stage = document.querySelector(".l-turn");
  if (!stage) return;
  const canvas = stage.querySelector(".l-turn__canvas"), still = stage.querySelector(".l-turn__still");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  const N = Number(stage.dataset.frames) || 36, base = stage.dataset.src;
  const ctx = canvas.getContext("2d", { alpha: true });
  const sets = new Map(); // finish → Image[]
  let current = null, drawn = -1, loading = null;

  const finish = () => document.documentElement.dataset.ring === "silver" ? "silver" : "black";
  const load = (mat) => {
    if (sets.has(mat)) return Promise.resolve(sets.get(mat));
    const imgs = Array.from({ length: N }, (_, i) => { const im = new Image(); im.decoding = "async"; im.src = `${base}${mat}-${String(i).padStart(2, "0")}.webp`; return im; });
    sets.set(mat, imgs);
    return Promise.all(imgs.map((im) => im.decode().catch(() => null))).then(() => imgs);
  };
  const draw = (force) => {
    if (reduce.matches || !current) return;
    const p = parseFloat(getComputedStyle(stage).getPropertyValue("--p")) || 0;
    const i = Math.min(N - 1, Math.max(0, Math.round(p * (N - 1))));
    if (i === drawn && !force) return;
    const im = current[i];
    if (!im || !im.complete || !im.naturalWidth) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height); ctx.drawImage(im, 0, 0, canvas.width, canvas.height);
    drawn = i; stage.classList.add("is-ready");
  };
  const arm = () => {
    if (reduce.matches) return;
    const mat = finish();
    if (loading === mat) return;
    loading = mat;
    load(mat).then((imgs) => { if (finish() !== mat) return; current = imgs; drawn = -1; draw(true); });
  };
  // fetch when the stage is within 1.5 viewports; repaint on scroll (landing.js updates --p in the same frame)
  const io = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) { arm(); io.disconnect(); } }, { rootMargin: "150% 0px" });
  io.observe(stage);
  addEventListener("scroll", () => requestAnimationFrame(() => draw(false)), { passive: true });
  addEventListener("resize", () => draw(true));
  new MutationObserver(() => { if (sets.size) { loading = null; arm(); } }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-ring"] });
  reduce.addEventListener?.("change", () => { if (!reduce.matches) arm(); else stage.classList.remove("is-ready"); });
  // the still is what everyone gets first; once a frame is painted the canvas takes over (CSS: .is-ready hides the still)
  if (still && !reduce.matches) still.src = `${base}${finish()}-35.webp`;
})();
