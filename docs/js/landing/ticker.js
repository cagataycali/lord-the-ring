// ticker.js — the byte ticker: real captured frames roll past a needle; the one under it reads itself in English.
// Frames come from frames.json (verbatim captures) and are decoded at runtime by ring-codec.js — the same code path
// the live Web Bluetooth demo feeds with real frames (window.ringTicker.push(bytes, dir)).
import { hexToBytes, parse, describe, groupedHex, NAMES } from "./ring-codec.js";

const root = document.getElementById("ticker");
if (root) {
  const viewport = root.querySelector(".l-ticker__viewport");
  const row = root.querySelector(".l-ticker__row");
  const read = root.querySelector(".l-ticker__read");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const state = { live: false, io: null, chips: [] };

  function chip(bytes, dir, src) {
    const fr = parse(bytes);
    const el = document.createElement("div");
    el.className = `l-chip l-chip--${dir}`;
    el.dataset.read = describe(fr, dir);
    el.dataset.dir = dir === "tx" ? "→ to the ring" : "← from the ring";
    const cmd = fr.headerless ? "info" : `cmd ${fr.cmd}${fr.cmd >= 10 ? ` (0x${fr.cmd.toString(16).toUpperCase().padStart(2, "0")})` : ""}`;
    el.innerHTML = `<span class="l-chip__dir" aria-hidden="true">${dir === "tx" ? "→" : "←"}</span>` +
      `<code class="l-chip__hex">${groupedHex(bytes)}</code>` +
      `<span class="l-chip__meta">${cmd} · ${fr.headerless ? "header-less" : NAMES[fr.cmd] || "?"}${src ? ` · <span class="l-chip__src">${src}</span>` : ""}</span>` +
      `<span class="l-chip__read">${el.dataset.read}</span>`;
    return el;
  }

  function setRead(el) {
    if (!el || el.classList.contains("is-center")) return;
    for (const c of row.querySelectorAll(".is-center")) c.classList.remove("is-center");
    el.classList.add("is-center");
    read.innerHTML = `<span class="l-read__dir">${el.dataset.dir}</span> <b>${el.dataset.read}</b>`;
  }

  function observe() {
    state.io?.disconnect();
    if (reduce) return;
    // a 2 %-wide band at the horizontal centre of the viewport: whichever chip crosses it is "under the needle"
    state.io = new IntersectionObserver((es) => { for (const e of es) if (e.isIntersecting) setRead(e.target); }, { root: viewport, rootMargin: "0px -49% 0px -49%", threshold: 0 });
    for (const c of row.children) state.io.observe(c);
  }

  async function boot() {
    let frames = [];
    try {
      const url = new URL("frames.json", import.meta.url);
      frames = (await (await fetch(url)).json()).frames;
    } catch { read.textContent = "captured frames could not be loaded"; return; }
    const els = frames.map((f) => chip(hexToBytes(f.hex), f.dir, f.src.replace(/^.*\//, "")));
    row.replaceChildren(...els);
    if (!reduce) {
      // duplicate once for a seamless loop; speed ∝ count so every chip gets ~3.2 s under the needle
      for (const e of els) row.appendChild(e.cloneNode(true));
      row.style.setProperty("--dur", `${els.length * 3.2}s`);
      root.classList.add("is-rolling");
    }
    observe();
    setRead(row.children[Math.min(7, row.children.length - 1)]);
  }

  // live mode (fed by ring-web.js): stop rolling, newest frame slides in at the needle
  window.ringTicker = {
    live(on = true) { state.live = on; root.classList.toggle("is-live", on); root.classList.toggle("is-rolling", !on && !reduce); if (on) { state.io?.disconnect(); row.replaceChildren(); read.textContent = "listening…"; } else boot(); },
    push(bytes, dir = "rx", src = "live") {
      if (!state.live) this.live(true);
      let el; try { el = chip(bytes, dir, src); } catch (e) { el = document.createElement("div"); el.className = `l-chip l-chip--${dir} l-chip--raw`; el.dataset.read = `unparsed (${e.message})`; el.dataset.dir = dir; el.innerHTML = `<code class="l-chip__hex">${groupedHex(bytes)}</code>`; }
      row.prepend(el); while (row.children.length > 24) row.lastChild.remove();
      setRead(el);
    },
  };

  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) { io.disconnect(); boot(); } }, { rootMargin: "60% 0px" });
    io.observe(root);
  } else boot();
}
