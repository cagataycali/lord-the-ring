// landing.js — scroll progress for the pinned stages + hero parallax + heat pointer. Vanilla, ~2 KB, no deps.
// Every [data-stage] gets a CSS custom property --p in [0,1] = how far the viewport has travelled through it.
// Everything visual is CSS reading --p (transform / opacity / filter only), so the scroll handler does one
// getBoundingClientRect per stage and one style write; no layout thrash.
(() => {
  const doc = document.documentElement;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  const stages = Array.from(document.querySelectorAll("[data-stage]"));
  const hero = document.querySelector(".l-hero");
  let raf = 0;

  const clamp01 = (x) => (x < 0 ? 0 : x > 1 ? 1 : x);

  function update() {
    raf = 0;
    const vh = innerHeight || 1;
    for (const s of stages) {
      if (reduce.matches) { s.style.setProperty("--p", "1"); continue; }
      const r = s.getBoundingClientRect();
      if (r.bottom < -vh || r.top > vh * 2) continue; // far away: leave as is
      const travel = r.height - vh;
      const p = travel > 0 ? clamp01(-r.top / travel) : 1;
      s.style.setProperty("--p", p.toFixed(4));
      s.classList.toggle("is-live", p > 0 && p < 1);
    }
    if (hero) doc.style.setProperty("--sy", reduce.matches ? "0" : clamp01(scrollY / vh).toFixed(4));
  }
  const schedule = () => { if (!raf) raf = requestAnimationFrame(update); };
  addEventListener("scroll", schedule, { passive: true });
  addEventListener("resize", schedule);
  reduce.addEventListener?.("change", schedule);
  update();

  // heat-reveal pointer on the inscription band: --mx/--my in % of the band box
  const band = document.querySelector(".l-band");
  if (band && matchMedia("(hover: hover)").matches) {
    band.addEventListener("pointermove", (e) => {
      const r = band.getBoundingClientRect();
      band.style.setProperty("--mx", ((e.clientX - r.left) / r.width * 100).toFixed(2) + "%");
      band.style.setProperty("--my", ((e.clientY - r.top) / r.height * 100).toFixed(2) + "%");
      band.classList.add("is-hot");
    }, { passive: true });
    band.addEventListener("pointerleave", () => band.classList.remove("is-hot"));
  }

  // the memo: a real <audio> (synthetic voice); bars light up as it plays
  const play = document.getElementById("l-play"), memo = document.getElementById("l-memo");
  if (play && memo) {
    const bars = Array.from(document.querySelectorAll(".l-bars i"));
    let tick = 0;
    const paint = () => { const f = memo.duration ? memo.currentTime / memo.duration : 0; bars.forEach((b, i) => b.classList.toggle("is-played", i / bars.length < f)); if (!memo.paused) tick = requestAnimationFrame(paint); };
    play.addEventListener("click", () => { if (memo.paused) { memo.currentTime = 0; memo.play().catch(() => {}); } else memo.pause(); });
    memo.addEventListener("play", () => { play.classList.add("is-playing"); play.setAttribute("aria-label", "Pause the memo"); tick = requestAnimationFrame(paint); });
    const stop = () => { play.classList.remove("is-playing"); play.setAttribute("aria-label", "Play the memo (synthetic voice, 2 seconds)"); cancelAnimationFrame(tick); bars.forEach((b) => b.classList.remove("is-played")); };
    memo.addEventListener("pause", stop); memo.addEventListener("ended", stop);
  }


  // ---- easter eggs (T4) --------------------------------------------------------------------------------------------
  // 1) tap the hero ring four times, fast — the ring's own memo gesture — and the memo plays, the page jumps to the loop
  const ringwrap = document.querySelector(".l-ringwrap");
  if (ringwrap && memo) {
    let taps = [];
    ringwrap.addEventListener("click", () => {
      const now = performance.now(); taps = taps.filter((t) => now - t < 1600); taps.push(now);
      ringwrap.classList.remove("is-tap"); void ringwrap.offsetWidth; ringwrap.classList.add("is-tap");
      if (taps.length >= 4) { taps = []; ringwrap.classList.add("is-memo"); document.getElementById("loop")?.scrollIntoView({ behavior: reduce.matches ? "instant" : "smooth", block: "end" }); setTimeout(() => { memo.currentTime = 0; memo.play().catch(() => {}); ringwrap.classList.remove("is-memo"); }, reduce.matches ? 0 : 900); }
    });
  }
  // 2) type  f e f c  anywhere (not in a field) — raw mode: every byte on the page burns ember and the ticker runs 4×; type again to leave
  //    (capture phase: Material binds `f` to search focus — swallow keys only while they extend the word; `s` and `/` still open search)
  let typed = "";
  addEventListener("keydown", (e) => {
    if (e.target.closest("input, textarea, select, [contenteditable]") || e.metaKey || e.ctrlKey || e.altKey || e.key.length !== 1) { typed = ""; return; }
    const next = typed + e.key.toLowerCase();
    if ("fefc".startsWith(next)) { typed = next; e.stopPropagation(); e.preventDefault(); if (typed === "fefc") { typed = ""; document.body.classList.toggle("is-raw"); } }
    else typed = "fefc".startsWith(e.key.toLowerCase()) ? e.key.toLowerCase() : "";
  }, true);

  // ?ring=black|silver swaps the hero render (also remembered for the session)
  try {
    const q = new URLSearchParams(location.search).get("ring");
    const pick = q === "silver" || q === "black" ? q : sessionStorage.getItem("l-ring");
    if (pick) { doc.dataset.ring = pick; sessionStorage.setItem("l-ring", pick); }
    for (const b of document.querySelectorAll("[data-ring-pick]")) {
      b.addEventListener("click", () => {
        const v = b.dataset.ringPick; doc.dataset.ring = v; sessionStorage.setItem("l-ring", v);
        for (const o of document.querySelectorAll("[data-ring-pick]")) o.setAttribute("aria-pressed", String(o === b));
      });
      b.setAttribute("aria-pressed", String((doc.dataset.ring || "black") === b.dataset.ringPick));
    }
  } catch { /* storage disabled: fine */ }
})();
