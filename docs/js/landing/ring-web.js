// ring-web.js — the LIVE demo: this page talks to a real SR116 / JY-Y3 ring over Web Bluetooth (Chrome/Edge, desktop + Android).
// Same GATT the Python driver uses (ring/transport.py): service 0x56FF, write-without-response 0x33F3, notify 0x33F4.
// Everything stays in the browser — no server sees a byte. Writes are limited to the SAFE set below; nothing that resets,
// unbinds, updates or deletes ever leaves this page (the guardrail dialog says so before the first connect).
import { Cmd, NAMES, build, parse, decode, describe, deviceTs, hexToBytes, bytesToHex } from "./ring-codec.js";

const SVC = 0x56ff, CH_WRITE = 0x33f3, CH_NOTIFY = 0x33f4;
const SAFE = new Set([Cmd.GET_BATTERY, Cmd.OPEN_HR, Cmd.CLOSE_HR, Cmd.GET_STEP_INFO, Cmd.GET_DEVICE_INFO, Cmd.QUERY_FEATURES, Cmd.VIBRATE_LED, Cmd.APP_HEARTBEAT, Cmd.SET_TIME]);
const PASSTHROUGH = new Set([0x32, 0x33, 0x34]);
const WRITE_GAP_MS = 300; // LoraFit spaces writes ≥ 300 ms (hr7.H); the ring drops faster ones
const el = document.getElementById("l-live-card");
const supported = "bluetooth" in navigator && typeof navigator.bluetooth?.requestDevice === "function";
const ticker = () => window.ringTicker;
const h = (tag, attrs = {}, ...kids) => { const n = document.createElement(tag); for (const [k, v] of Object.entries(attrs)) { if (k === "class") n.className = v; else if (k.startsWith("on")) n.addEventListener(k.slice(2), v); else if (v !== null && v !== undefined) n.setAttribute(k, v); } for (const k of kids.flat()) if (k !== null && k !== undefined && k !== false) n.append(k.nodeType ? k : document.createTextNode(k)); return n; };

const state = { device: null, server: null, tx: null, rx: null, parts: new Map(), waiters: new Map(), lastWrite: 0, hb: 0, name: "", battery: null, charging: false, hr: [], hrTimer: 0, steps: null, fw: null, log: [], demo: false, busy: false };

// ---- transport -----------------------------------------------------------------------------------------------------
async function connect() {
  const device = await navigator.bluetooth.requestDevice({ filters: [{ services: [SVC] }, { namePrefix: "SR1" }, { namePrefix: "JY-" }], optionalServices: [SVC] });
  state.device = device; state.name = device.name || "ring";
  device.addEventListener("gattserverdisconnected", onDisconnect);
  render("connecting");
  const server = await device.gatt.connect();
  const svc = await server.getPrimaryService(SVC);
  state.tx = await svc.getCharacteristic(CH_WRITE);
  state.rx = await svc.getCharacteristic(CH_NOTIFY);
  state.rx.addEventListener("characteristicvaluechanged", (e) => onNotify(new Uint8Array(e.target.value.buffer)));
  await state.rx.startNotifications();
  state.server = server;
  ticker()?.live(true);
  log(`connected to ${state.name} — notifications on 0x33F4`);
  render("connected");
  // LoraFit's post-connect essentials: clock, then who/what/how-charged. Heartbeat every 2 s keeps the link alive.
  await send(Cmd.SET_TIME, new Uint8Array([...deviceTs(), 0]));
  await send(Cmd.GET_DEVICE_INFO); await send(Cmd.GET_BATTERY, new Uint8Array([0, 0])); await send(Cmd.GET_STEP_INFO);
  state.hb = setInterval(() => send(Cmd.APP_HEARTBEAT, new Uint8Array(0), -1).catch(() => {}), 2000);
}
function onDisconnect() {
  clearInterval(state.hb); clearTimeout(state.hrTimer); state.hb = 0; state.server = null; state.tx = state.rx = null; state.parts.clear();
  for (const ws of state.waiters.values()) for (const w of ws) w.reject(new Error("disconnected")); state.waiters.clear();
  log("disconnected"); ticker()?.live(false); render(state.device ? "idle" : "idle");
}
async function disconnect() { try { if (state.hr.length || state.hrOpen) await send(Cmd.CLOSE_HR).catch(() => {}); } finally { state.device?.gatt?.disconnect(); } }

function onNotify(bytes) {
  ticker()?.push(bytes, "rx", state.name);
  let fr; try { fr = parse(bytes); } catch (e) { log(`← unparsed ${bytesToHex(bytes)}`); return; }
  if (fr.headerless) { state.fw = fr.firmware; render(); return; }
  if (PASSTHROUGH.has(fr.cmd)) return;
  const parts = state.parts.get(fr.cmd) || []; parts.push(fr); state.parts.set(fr.cmd, parts);
  if (fr.index < fr.total) return;
  state.parts.delete(fr.cmd);
  const payload = new Uint8Array(parts.sort((a, b) => a.index - b.index).flatMap((p) => Array.from(p.payload)));
  const whole = { cmd: fr.cmd, total: 1, index: 1, payload };
  const d = decode(fr.cmd, payload);
  onMessage(whole, d);
  for (const w of state.waiters.get(fr.cmd) || []) w.resolve({ frame: whole, decoded: d });
  state.waiters.delete(fr.cmd);
}
function onMessage(fr, d) {
  log(`← ${describe(fr, "rx")}`);
  switch (fr.cmd) {
    case Cmd.GET_BATTERY: state.battery = d.battery_percent; state.charging = !!d.charging; break;
    case Cmd.HR_DATA: case Cmd.REALTIME_SPORT: if (d.heart_rate) { state.hr.push(d.heart_rate); if (state.hr.length > 40) state.hr.shift(); } break;
    case Cmd.GET_STEP_INFO: state.steps = d; break;
    case Cmd.GET_DEVICE_INFO: state.fw = d.firmware_version; break;
    default: break;
  }
  render();
}
async function send(cmd, payload = new Uint8Array(0), reply = cmd, timeoutMs = 5000) {
  if (!SAFE.has(cmd)) throw new Error(`cmd ${cmd} is not in this page's safe set`);
  if (state.demo) return demoSend(cmd, payload);
  if (!state.tx) throw new Error("not connected");
  const frame = build(cmd, payload);
  const wait = WRITE_GAP_MS - (performance.now() - state.lastWrite); if (wait > 0) await new Promise((r) => setTimeout(r, wait));
  let p = null;
  if (reply >= 0) p = new Promise((resolve, reject) => { const ws = state.waiters.get(reply) || []; ws.push({ resolve, reject }); state.waiters.set(reply, ws); setTimeout(() => reject(new Error("timeout")), timeoutMs); });
  ticker()?.push(frame, "tx", "this page"); log(`→ ${describe({ cmd, payload, total: 1, index: 1 }, "tx")}`);
  await state.tx.writeValueWithoutResponse(frame); state.lastWrite = performance.now();
  return p ? p.catch((e) => { log(`… no reply to cmd ${cmd} (${e.message})`); return null; }) : null;
}

// ---- actions ---------------------------------------------------------------------------------------------------------
const actions = {
  async buzz(mode = 1) { await send(Cmd.VIBRATE_LED, new Uint8Array([mode])); },
  async battery() { await send(Cmd.GET_BATTERY, new Uint8Array([0, 0])); },
  async steps() { await send(Cmd.GET_STEP_INFO); },
  async hr(seconds = 20) {
    if (state.hrOpen) { clearTimeout(state.hrTimer); state.hrOpen = false; await send(Cmd.CLOSE_HR); render(); return; }
    state.hr = []; state.hrOpen = true; state.hrStarted = Date.now(); render();
    await send(Cmd.OPEN_HR);
    state.hrTimer = setTimeout(async () => { state.hrOpen = false; await send(Cmd.CLOSE_HR).catch(() => {}); render(); }, seconds * 1000);
  },
};
async function run(name, ...args) { if (state.busy) return; state.busy = true; render(); try { await actions[name](...args); } catch (e) { log(`✗ ${e.message}`); } finally { state.busy = false; render(); } }

// ---- demo mode: the same card, fed by frames.json instead of a radio -------------------------------------------------
let demoFrames = null;
async function demo() {
  if (!demoFrames) { try { demoFrames = (await (await fetch(new URL("frames.json", import.meta.url))).json()).frames.map((f) => ({ ...f, bytes: hexToBytes(f.hex) })); } catch { log("demo frames unavailable"); return; } }
  state.demo = true; state.name = "SR116-088D (replay)"; state.hr = []; state.battery = null; state.steps = null; state.fw = null;
  ticker()?.live(true); log("demo — replaying captured frames, nothing is connected"); render("connected");
  for (const f of demoFrames) { if (!state.demo) return; await new Promise((r) => setTimeout(r, 650)); if (f.dir === "tx") { ticker()?.push(f.bytes, "tx", "capture"); log(`→ ${describe(parse(f.bytes), "tx")}`); } else onNotify(f.bytes); }
  // then a plausible live heart-rate run so the sparkline shows what a real one looks like
  state.hrOpen = true; state.hrStarted = Date.now(); render();
  for (const bpm of [78, 76, 74, 75, 73, 72]) { if (!state.demo) return; await new Promise((r) => setTimeout(r, 900)); const p = new Uint8Array([...deviceTs(), bpm]); onNotify(build(Cmd.HR_DATA, p)); }
  state.hrOpen = false; render();
}
async function demoSend(cmd, payload) {
  await new Promise((r) => setTimeout(r, 350));
  const reply = { [Cmd.GET_BATTERY]: () => build(Cmd.GET_BATTERY, new Uint8Array([100, 1])), [Cmd.VIBRATE_LED]: () => build(Cmd.VIBRATE_LED, new Uint8Array([1])),
    [Cmd.GET_STEP_INFO]: () => build(Cmd.GET_STEP_INFO, new Uint8Array([...deviceTs(), 0, 0, 0, 0, 0, 0, 0, 0])), [Cmd.OPEN_HR]: () => build(Cmd.OPEN_HR), [Cmd.CLOSE_HR]: () => build(Cmd.CLOSE_HR) }[cmd];
  ticker()?.push(build(cmd, payload), "tx", "demo"); log(`→ ${describe({ cmd, payload, total: 1, index: 1 }, "tx")} (demo)`);
  if (reply) onNotify(reply());
  if (cmd === Cmd.OPEN_HR) (async () => { for (const bpm of [80, 79, 77, 76, 76, 75]) { if (!state.hrOpen) return; await new Promise((r) => setTimeout(r, 900)); onNotify(build(Cmd.HR_DATA, new Uint8Array([...deviceTs(), bpm]))); } })();
  return null;
}
function stopDemo() { state.demo = false; state.hrOpen = false; clearTimeout(state.hrTimer); ticker()?.live(false); render("idle"); }

// ---- guardrail dialog --------------------------------------------------------------------------------------------------
function guardrail() {
  return new Promise((resolve) => {
    const dlg = h("dialog", { class: "l-guard", "aria-labelledby": "l-guard-h" },
      h("h3", { id: "l-guard-h" }, "You're about to talk to a real ring."),
      h("p", {}, "This page is the driver, in your browser. It sends only these frames — never reset, unbind, firmware update or memo delete:"),
      h("ul", {}, ...[6, 4, 7, 8, 29, 37, 1, 62].map((c) => h("li", {}, h("code", {}, `cmd ${c}`), ` ${NAMES[c]}`))),
      h("p", {}, "Nothing leaves this tab: no server, no analytics, no storage. The ring has no auth — anyone in range can do this, which is the point of the protocol page."),
      h("p", { class: "l-guard__note" }, "Buzz and the optical sensor are harmless. If the ring is paired to a phone app, disconnect it there first — the ring holds one central."),
      h("div", { class: "l-guard__row" }, h("button", { type: "button", class: "l-act l-act--ghost", onclick: () => { dlg.close(); resolve(false); } }, "Not now"), h("button", { type: "button", class: "l-act", onclick: () => { dlg.close(); resolve(true); } }, "Choose my ring")));
    dlg.addEventListener("close", () => { dlg.remove(); resolve(false); });
    document.body.append(dlg); dlg.showModal();
  });
}
async function onConnectClick() { if (state.demo) stopDemo(); if (!(await guardrail())) return; try { await connect(); } catch (e) { log(`✗ ${e.message}`); render("idle"); } }

// ---- render ----------------------------------------------------------------------------------------------------------------
function log(line) { state.log.push(`${new Date().toLocaleTimeString([], { hour12: false })} ${line}`); if (state.log.length > 60) state.log.shift(); const pre = el?.querySelector(".l-live__log"); if (pre) { pre.textContent = state.log.slice(-8).join("\n"); pre.scrollTop = pre.scrollHeight; } }
let mode = "idle";
function render(next) {
  if (next) mode = next; if (!el) return;
  const connected = mode === "connected" && (state.server || state.demo);
  const spark = () => { const v = state.hr; if (!v.length) return null; const w = 160, ht = 36, mn = Math.min(...v) - 2, mx = Math.max(...v) + 2; const pts = v.map((y, i) => `${(i / Math.max(1, v.length - 1)) * w},${ht - ((y - mn) / (mx - mn)) * ht}`).join(" "); const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"); s.setAttribute("viewBox", `0 0 ${w} ${ht}`); s.setAttribute("class", "l-spark"); s.setAttribute("aria-hidden", "true"); const pl = document.createElementNS("http://www.w3.org/2000/svg", "polyline"); pl.setAttribute("points", pts); s.append(pl); return s; };
  const bpm = state.hr.at(-1);
  const hrHint = state.hrOpen && !state.hr.length && Date.now() - state.hrStarted > 12000 ? "no ticks in 12 s — not on a finger" : state.hrOpen ? "optical sensor open…" : state.hr.length ? `${state.hr.length} ticks, sensor closed` : "";
  const card = h("div", { class: `l-live__inner is-${mode}${state.demo ? " is-demo" : ""}` },
    mode === "idle" && [
      h("p", { class: "l-live__lead" }, supported ? "Chrome or Edge, a ring within a metre, one click. The page becomes the driver." : "Web Bluetooth needs Chrome or Edge (desktop or Android). Safari and Firefox can watch the replay."),
      h("div", { class: "l-live__row" }, supported ? h("button", { type: "button", class: "l-act", onclick: onConnectClick }, "Connect a ring") : null, h("button", { type: "button", class: "l-act l-act--ghost", onclick: () => demo().catch((e) => log(`✗ ${e.message}`)) }, "Watch the replay")),
      h("p", { class: "l-live__fine" }, "Sends only: battery · buzz · heart rate open/close · steps · device info · clock · heartbeat. Nothing leaves this tab.")],
    mode === "connecting" && h("p", { class: "l-live__lead" }, `connecting to ${state.name}…`),
    connected && [
      h("div", { class: "l-live__id" }, h("span", { class: "l-dot" }), h("b", {}, state.name), state.fw ? h("span", { class: "l-live__fw" }, `fw ${state.fw}`) : null, state.demo ? h("span", { class: "l-live__tag" }, "replay") : null,
        h("button", { type: "button", class: "l-act l-act--ghost l-act--sm", onclick: () => (state.demo ? stopDemo() : disconnect()) }, state.demo ? "Stop" : "Disconnect")),
      h("div", { class: "l-live__grid" },
        h("div", { class: "l-tile" }, h("span", {}, "battery"), h("b", {}, state.battery === null ? "—" : `${state.battery} %`), h("small", {}, state.charging ? "charging" : state.battery === null ? "" : "on finger or in box")),
        h("div", { class: "l-tile l-tile--hr" }, h("span", {}, "heart rate"), h("b", {}, bpm ? `${bpm} bpm` : state.hrOpen ? "…" : "—"), spark(), h("small", {}, hrHint)),
        h("div", { class: "l-tile" }, h("span", {}, "steps today"), h("b", {}, state.steps ? String(state.steps.steps) : "—"), h("small", {}, state.steps ? `${state.steps.calories} kcal · ${state.steps.distance} m` : ""))),
      h("div", { class: "l-live__row" },
        h("button", { type: "button", class: "l-act", disabled: state.busy ? "" : null, onclick: () => run("buzz", Number(el.querySelector("#l-buzz-mode")?.value || 1)) }, "Buzz"),
        h("select", { id: "l-buzz-mode", class: "l-sel", "aria-label": "vibration pattern" }, ...[1, 2, 3, 4, 5].map((m) => h("option", { value: m }, m === 1 ? "pattern 1 (proven)" : `pattern ${m}`))),
        h("button", { type: "button", class: "l-act", disabled: state.busy && !state.hrOpen ? "" : null, onclick: () => run("hr", 20) }, state.hrOpen ? "Stop heart rate" : "Heart rate · 20 s"),
        h("button", { type: "button", class: "l-act l-act--ghost", disabled: state.busy ? "" : null, onclick: () => run("battery") }, "Battery"),
        h("button", { type: "button", class: "l-act l-act--ghost", disabled: state.busy ? "" : null, onclick: () => run("steps") }, "Steps")),
      h("pre", { class: "l-live__log", "aria-live": "polite", "aria-label": "frame log" }, state.log.slice(-8).join("\n"))]);
  el.replaceChildren(card);
}
if (el) { render("idle"); if (!supported) el.closest("section")?.classList.add("is-unsupported"); }
window.ringWeb = { state, actions: (n, ...a) => run(n, ...a), demo, stopDemo, disconnect };
// 3) devtools egg — the codec is yours
import("./ring-codec.js").then((codec) => {
  window.ring = { codec, web: window.ringWeb, ticker: () => window.ringTicker };
  console.log("%c" + [
    "        .-\"\"\"-.        FE FC 07 00 01 00 01 00 00 00",
    "      .'       '.      that is all it takes to open the optical sensor.",
    "     /   .---.   \\     ",
    "    |   /  o  \\   |    window.ring.codec.describe(window.ring.codec.parse(window.ring.codec.hexToBytes('fefc0b0001000100070029fa656900005f')))",
    "    |   \\     /   |    window.ring.web.demo()            replay the captured frames",
    "     \\   '---'   /     window.ring.web.actions('buzz')   (once connected)",
    "      '.       .'      ",
    "        '-...-'        tap the hero ring 4×  ·  type  fefc  ·  ?ring=silver",
  ].join("\n"), "font-family: ui-monospace, Menlo, monospace; color: #ff8a2a");
});
