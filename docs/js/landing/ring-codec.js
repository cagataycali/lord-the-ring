// ring-codec.js — the JY ring frame codec in JavaScript. A straight port of ring/codec.py (SR116-088D / JY-Y3 / LoraFit).
// Frame: FE FC | cmd u16 | total u16 | index u16 | len u16 | payload[len]  — little-endian, no checksum.
// Used by the landing's byte ticker (replaying captured frames) and by the live Web Bluetooth demo (ring-web.js).
// Decoders return the same keys as the Python driver; describe() turns a frame into one English line.

export const MAGIC = 0xfcfe;
export const HEADER_LEN = 10;

export const Cmd = Object.freeze({
  SET_TIME: 1, SET_USER_INFO: 2, GET_MTU: 3, VIBRATE_LED: 4, GET_BATTERY: 6, OPEN_HR: 7, CLOSE_HR: 8,
  HR_DATA: 11, TEMPERATURE: 20, TEMPERATURE_DATA: 21, SPO2: 23, SPO2_DATA: 24, SPO2_END: 25, SET_APP_INFO: 26,
  REALTIME_SPORT: 27, GET_STEP_INFO: 29, SET_AUTO_HR: 30, GET_STEP_HISTORY: 33, GET_SLEEP: 34, GET_HEALTH_RECORD: 36,
  GET_DEVICE_INFO: 37, BUTTON_EVENT: 40, STEP_DONE: 42, SLEEP_DONE: 43, HEALTH_SYNC_DONE: 45, QUERY_AUDIO_STATE: 47,
  CONTROL_AUDIO_MODE: 48, ONLINE_AUDIO_A: 0x32, ONLINE_AUDIO_B: 0x33, OFFLINE_AUDIO_DATA: 0x34, CLEAR_OFFLINE: 0x36,
  QUERY_FEATURES: 55, QUERY_OFFLINE_FILE_COUNT: 61, APP_HEARTBEAT: 62, STOP_OFFLINE_RECORD: 63, STOP_OFFLINE_TRANSFER: 64,
  SET_ALARMS: 65, DEVICE_NAME: 68, QUERY_ALARMS: 69,
});

export const NAMES = Object.freeze({
  1: "set time", 2: "set user info", 3: "get MTU", 4: "vibrate / LED", 6: "battery", 7: "open heart rate", 8: "close heart rate",
  11: "heart-rate tick", 20: "temperature", 21: "temperature reading", 23: "SpO₂", 24: "SpO₂ reading", 25: "SpO₂ ended", 26: "app info",
  27: "realtime sport", 29: "steps today", 30: "auto heart rate", 33: "step history", 34: "sleep", 36: "health records", 37: "device info",
  40: "button", 42: "steps done", 43: "sleep done", 45: "health sync done", 47: "audio state", 48: "audio mode", 0x32: "live audio",
  0x33: "live audio", 0x34: "memo data", 0x36: "clear memo", 55: "features", 61: "memo count", 62: "heartbeat", 63: "stop recording",
  64: "stop transfer", 65: "set alarms", 68: "device name", 69: "alarms",
});

export const hexToBytes = (hex) => Uint8Array.from(hex.replace(/[^0-9a-f]/gi, "").match(/../g) || [], (h) => parseInt(h, 16));
export const bytesToHex = (b, sep = " ") => Array.from(b, (x) => x.toString(16).padStart(2, "0").toUpperCase()).join(sep);

/** Build one request frame (requests are always total=1, index=1). */
export function build(cmd, payload = new Uint8Array(0)) {
  const out = new Uint8Array(HEADER_LEN + payload.length);
  const v = new DataView(out.buffer);
  v.setUint16(0, MAGIC, true); v.setUint16(2, cmd, true); v.setUint16(4, 1, true); v.setUint16(6, 1, true); v.setUint16(8, payload.length, true);
  out.set(payload, HEADER_LEN);
  return out;
}

/** Parse one frame. Throws on bad magic / length mismatch (the ring also emits a header-less 13-byte info blob: 0c fw mac 3a00 4800). */
export function parse(bytes) {
  if (bytes.length === 13 && bytes[0] === 0x0c) return { headerless: true, firmware: bytes[1] | (bytes[2] << 8), payload: bytes };
  if (bytes.length < HEADER_LEN) throw new Error(`short frame: ${bytesToHex(bytes)}`);
  const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const magic = v.getUint16(0, true);
  if (magic !== MAGIC) throw new Error(`bad magic 0x${magic.toString(16)}`);
  const cmd = v.getUint16(2, true), total = v.getUint16(4, true), index = v.getUint16(6, true), len = v.getUint16(8, true);
  if (bytes.length !== HEADER_LEN + len) throw new Error(`length mismatch len=${len} frame=${bytes.length}`);
  return { cmd, total, index, payload: bytes.slice(HEADER_LEN) };
}

/** 6-byte LE "device time" = UTC seconds + local tz offset. */
export function deviceTs(date = new Date()) {
  const t = Math.floor(date.getTime() / 1000) - date.getTimezoneOffset() * 60;
  const b = new Uint8Array(6); let x = t;
  for (let i = 0; i < 6; i++) { b[i] = x % 256; x = Math.floor(x / 256); }
  return b;
}
export function readDeviceTs(p, off = 0) {
  let dev = 0; for (let i = 5; i >= 0; i--) dev = dev * 256 + p[off + i];
  return dev + new Date(dev * 1000).getTimezoneOffset() * 60; // back to UTC seconds
}
const u16 = (p, o) => p[o] | (p[o + 1] << 8);
const i16 = (p, o) => (u16(p, o) << 16) >> 16;
const u32 = (p, o) => (p[o] | (p[o + 1] << 8) | (p[o + 2] << 16)) + p[o + 3] * 0x1000000;
const items = (p, size, fn) => { const out = []; for (let o = 0; o + size <= p.length; o += size) { const c = p.subarray(o, o + size); if (!c.every((x) => x === 0xff)) out.push(fn(c)); } return out; };

/** Decode a payload into the driver's keys (subset that the landing and the live demo show). */
export function decode(cmd, p) {
  const d = {};
  switch (cmd) {
    case Cmd.SET_TIME: if (p.length >= 7) Object.assign(d, { year: u16(p, 0), month: p[2], day: p[3], hour: p[4], minute: p[5], second: p[6] }); break;
    case Cmd.GET_BATTERY: if (p.length >= 2) Object.assign(d, { battery_percent: p[0], charging: p[1] }); break;
    case Cmd.HR_DATA: if (p.length >= 7) Object.assign(d, { timestamp: readDeviceTs(p), heart_rate: p[6] }); break;
    case Cmd.TEMPERATURE_DATA: if (p.length >= 8) { const raw = i16(p, 6); Object.assign(d, { timestamp: readDeviceTs(p), temperature_celsius: raw / 100 }); } break;
    case Cmd.SPO2_DATA: if (p.length >= 7) Object.assign(d, { timestamp: readDeviceTs(p), spo2: p[6] }); break;
    case Cmd.GET_STEP_INFO: if (p.length >= 14) Object.assign(d, { timestamp: readDeviceTs(p), steps: u32(p, 6), calories: u16(p, 10), distance: u16(p, 12) }); break;
    case Cmd.GET_STEP_HISTORY: d.items = items(p, 16, (c) => ({ timestamp: readDeviceTs(c), duration: u16(c, 6), steps: u32(c, 8), calories: u16(c, 12), distance: u16(c, 14) })); break;
    case Cmd.GET_SLEEP: d.items = items(p, 8, (c) => ({ timestamp: readDeviceTs(c), sleepQuality: c[6], moveIntensity: c[7] })); break;
    case Cmd.GET_HEALTH_RECORD: d.items = items(p, 14, (c) => ({ timestamp: readDeviceTs(c), heart_rate: c[6], spo2: c[7], temperature_tenths: i16(c, 8) })); break;
    case Cmd.GET_DEVICE_INFO: if (p.length >= 12) Object.assign(d, { firmware_version: u16(p, 0), manufacturer_code: u16(p, 8).toString(16).toUpperCase().padStart(4, "0"), product_model: u16(p, 10).toString(16).toUpperCase().padStart(4, "0") }); break; // MAC bytes 2..8 deliberately not surfaced
    case Cmd.BUTTON_EVENT: if (p.length) d.button_event = p[0]; break;
    case Cmd.STEP_DONE: case Cmd.SLEEP_DONE: case Cmd.HEALTH_SYNC_DONE: if (p.length >= 6) d.timestamp = readDeviceTs(p); break;
    case Cmd.QUERY_FEATURES: if (p.length >= 2) Object.assign(d, { remote_recording_enabled: !!p[0], recording_storage_enabled: !!p[1] }); break;
    case Cmd.QUERY_OFFLINE_FILE_COUNT: if (p.length >= 2) d.offline_file_count = u16(p, 0); break;
    case Cmd.QUERY_AUDIO_STATE: if (p.length) { const s = p[0]; Object.assign(d, { state: s, online_recording: !!(s & 0x03), ai_dialog: !!(s & 0x0c), offline_recording: !!(s & 0x30) && !(s & 0x40), offline_done_sync_pending: s === 0x50 }); } break;
    case Cmd.DEVICE_NAME: if (p.length >= 1 + p[0]) d.name = String.fromCharCode(...p.subarray(1, 1 + p[0])); break;
    case Cmd.VIBRATE_LED: if (p.length) d.mode = p[0]; break;
    case Cmd.SET_AUTO_HR: if (p.length >= 6) Object.assign(d, { enabled: !!p[4], interval_min: p[5] }); break;
    case Cmd.QUERY_ALARMS: d.alarms = []; for (let i = 0; i + 4 <= p.length; i += 4) if (p[i] | p[i + 1] | p[i + 2] | p[i + 3]) d.alarms.push({ enabled: p[i] === 1, hour: p[i + 1], minute: p[i + 2], repeat_mask: p[i + 3] & 0x7f }); break;
    case Cmd.OFFLINE_AUDIO_DATA: case Cmd.ONLINE_AUDIO_A: case Cmd.ONLINE_AUDIO_B: if (p.length >= 6) Object.assign(d, { counter: u32(p, 0), opus_frames: Math.floor((p.length - 6) / 40) }); break;
    default: break;
  }
  return d;
}

const two = (n) => String(n).padStart(2, "0");
/** One English line for a frame. dir = "tx" (to the ring) | "rx" (from the ring). */
export function describe(frame, dir = "rx") {
  if (frame.headerless) return `firmware ${frame.firmware} — the ring introduces itself`;
  const { cmd, payload: p, total, index } = frame; const d = decode(cmd, p); const name = NAMES[cmd] || `cmd ${cmd}`;
  if (dir === "tx") {
    switch (cmd) {
      case Cmd.SET_TIME: return "set the ring's clock";
      case Cmd.VIBRATE_LED: return `vibrate — mode ${d.mode ?? 1} (find my ring)`;
      case Cmd.GET_BATTERY: return "battery?";
      case Cmd.OPEN_HR: return "open heart rate";
      case Cmd.CLOSE_HR: return "close heart rate";
      case Cmd.TEMPERATURE: return p[0] ? "measure temperature" : "stop temperature";
      case Cmd.SPO2: return p[0] ? "measure SpO₂" : "stop SpO₂";
      case Cmd.GET_STEP_INFO: return "steps today?";
      case Cmd.GET_STEP_HISTORY: return `step history, day −${p[0] ?? 0}`;
      case Cmd.GET_SLEEP: return `sleep, day −${p[0] ?? 0}`;
      case Cmd.GET_HEALTH_RECORD: return `health records, day −${p[0] ?? 0}`;
      case Cmd.GET_DEVICE_INFO: return "who are you?";
      case Cmd.QUERY_FEATURES: return "what can you do?";
      case Cmd.QUERY_AUDIO_STATE: return "audio state?";
      case Cmd.QUERY_OFFLINE_FILE_COUNT: return "any memos waiting?";
      case Cmd.STOP_OFFLINE_TRANSFER: return "stop transfer";
      case Cmd.OFFLINE_AUDIO_DATA: return "send me the memo";
      case Cmd.CLEAR_OFFLINE: return "delete the memo";
      case Cmd.APP_HEARTBEAT: return "heartbeat (every 2 s)";
      case Cmd.SET_APP_INFO: return "app id — 12 bytes, any bytes";
      case Cmd.SET_AUTO_HR: return `auto heart rate ${d.enabled ? "on" : "off"}${d.enabled ? `, every ${d.interval_min} min` : ""}`;
      case Cmd.QUERY_ALARMS: return "alarms?";
      default: return name;
    }
  }
  switch (cmd) {
    case Cmd.SET_TIME: return d.year ? `clock set — ${d.year}-${two(d.month)}-${two(d.day)} ${two(d.hour)}:${two(d.minute)}:${two(d.second)}` : "clock set";
    case Cmd.GET_BATTERY: return `battery ${d.battery_percent} %${d.charging ? " · charging" : ""}`;
    case Cmd.HR_DATA: return `♥ ${d.heart_rate} bpm`;
    case Cmd.TEMPERATURE_DATA: return `${d.temperature_celsius.toFixed(2)} °C skin`;
    case Cmd.SPO2_DATA: return `SpO₂ ${d.spo2} %`;
    case Cmd.SPO2_END: return "SpO₂ ended — not on a finger";
    case Cmd.GET_STEP_INFO: return `steps ${d.steps} · ${d.calories} kcal · ${d.distance} m`;
    case Cmd.GET_STEP_HISTORY: return `${d.items.length} step bucket${d.items.length === 1 ? "" : "s"}`;
    case Cmd.GET_SLEEP: return `${d.items.length} sleep bucket${d.items.length === 1 ? "" : "s"} (5 min each)`;
    case Cmd.GET_HEALTH_RECORD: return `${d.items.length} health record${d.items.length === 1 ? "" : "s"}`;
    case Cmd.GET_DEVICE_INFO: return `firmware ${d.firmware_version} · model ${d.product_model}`;
    case Cmd.BUTTON_EVENT: return `button — event ${d.button_event}`;
    case Cmd.STEP_DONE: return "step history complete"; case Cmd.SLEEP_DONE: return "sleep complete"; case Cmd.HEALTH_SYNC_DONE: return "health sync complete";
    case Cmd.QUERY_FEATURES: return `features — memo storage ${d.recording_storage_enabled ? "✓" : "✗"} · remote recording ${d.remote_recording_enabled ? "✓" : "✗"}`;
    case Cmd.QUERY_OFFLINE_FILE_COUNT: return d.offline_file_count === 0 ? "no memo waiting" : `${d.offline_file_count} memo${d.offline_file_count === 1 ? "" : "s"} waiting`;
    case Cmd.QUERY_AUDIO_STATE: return d.offline_recording ? "recording a memo" : d.online_recording ? "streaming live audio" : d.offline_done_sync_pending ? "memo ready to pull" : "audio idle";
    case Cmd.DEVICE_NAME: return `I am ${d.name}`;
    case Cmd.VIBRATE_LED: return "buzzed";
    case Cmd.OPEN_HR: return "heart rate open"; case Cmd.CLOSE_HR: return "heart rate closed";
    case Cmd.SET_APP_INFO: return "app id accepted"; case Cmd.SET_AUTO_HR: return "auto heart rate set"; case Cmd.APP_HEARTBEAT: return "heartbeat";
    case Cmd.OFFLINE_AUDIO_DATA: return `memo packet ${index}/${total} · ${d.opus_frames} × 40 B Opus`;
    case Cmd.ONLINE_AUDIO_A: case Cmd.ONLINE_AUDIO_B: return `live audio · ${d.opus_frames} × 40 B Opus`;
    case Cmd.QUERY_ALARMS: return `${d.alarms.length} alarm${d.alarms.length === 1 ? "" : "s"}`;
    default: return name;
  }
}

/** Pretty hex with the header fields grouped: "FE FC · 07 00 · 01 00 · 01 00 · 00 00 │ payload". */
export function groupedHex(bytes) {
  const h = bytesToHex(bytes).split(" ");
  if (bytes.length < HEADER_LEN) return h.join(" ");
  const head = [h.slice(0, 2), h.slice(2, 4), h.slice(4, 6), h.slice(6, 8), h.slice(8, 10)].map((g) => g.join(" ")).join(" · ");
  return h.length > 10 ? `${head} │ ${h.slice(10).join(" ")}` : head;
}
