// use_ring — talk to a smart ring from tiny over BLE: the LoraFit / JY family (SR116, JY-Y3) and the RWfit SY15-B.
// Thin wrapper around this repo's `ring-cli` (github.com/cagataycali/lord-the-ring, installed into <repo>/.venv).
// JSON on stdout is passed through; stderr (progress) is attached as `log`. A JY ring holds ONE central:
// it must be disconnected from LoraFit (phone BT off / unpaired) before the Mac can reach it.
// Env: RING_CWD (repo checkout, default ~/lord-the-ring) · RING_CLI (default <RING_CWD>/.venv/bin/ring-cli) ·
//      RING_EVIDENCE / RING_SY15_EVIDENCE (JSONL, default ~/.tiny/ring/*.jsonl) · RING_SY15_ADDRESS (UUIDs to route to sy15).
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';

const CWD = process.env.RING_CWD || join(homedir(), 'lord-the-ring');
const CLI = process.env.RING_CLI || join(CWD, '.venv', 'bin', 'ring-cli');
const EVIDENCE = process.env.RING_EVIDENCE || join(homedir(), '.tiny', 'ring', 'evidence.jsonl');
const ACTIONS = ['scan', 'gatt', 'info', 'battery', 'steps', 'settime', 'find', 'alarms', 'hr', 'spo2', 'temp', 'sleep', 'sync', 'raw', 'listen'];
const NEEDS_ADDRESS = new Set(ACTIONS.filter((a) => a !== 'scan'));
// Second family: RWfit SY15-B (docs/PROTOCOL-SY15.md) — the `ring-cli sy15 …` sub-app of the same CLI.
const SY15_ACTIONS = ['scan', 'init', 'info', 'battery', 'steps', 'settime', 'find', 'vibrate', 'hr', 'spo2', 'hrv', 'stress', 'temp', 'sync', 'raw', 'listen'];
const SY15_ADDRESSES = new Set((process.env.RING_SY15_ADDRESS || '').toUpperCase().split(',').map((x) => x.trim()).filter(Boolean));
const SY15_EVIDENCE = process.env.RING_SY15_EVIDENCE || join(homedir(), '.tiny', 'ring', 'sy15.jsonl');

function pickFamily(input) {
  if (input.family && input.family !== 'auto') return input.family;
  const a = (input.address || '').toUpperCase();
  if (SY15_ADDRESSES.has(a) || /^SY15/i.test(input.name || '')) return 'sy15';
  return 'jy';
}

function run(args, timeoutMs) {
  return new Promise((resolve) => {
    const child = spawn(CLI, args, { cwd: CWD, env: { ...process.env, PYTHONUNBUFFERED: '1' } });
    let out = '', err = '';
    const timer = setTimeout(() => child.kill('SIGTERM'), timeoutMs);
    child.stdout.on('data', (d) => (out += d));
    child.stderr.on('data', (d) => (err += d));
    child.on('close', (code) => {
      clearTimeout(timer);
      resolve({ code, out: out.trim(), err: err.trim() });
    });
    child.on('error', (e) => { clearTimeout(timer); resolve({ code: -1, out: '', err: String(e) }); });
  });
}

function parseJson(text) {
  try { return JSON.parse(text); } catch {}
  // multi-line JSON (one object per line, e.g. hr/listen streams)
  const rows = text.split('\n').map((l) => l.trim()).filter(Boolean).map((l) => { try { return JSON.parse(l); } catch { return null; } });
  return rows.some(Boolean) ? rows.filter(Boolean) : null;
}

export default {
  name: 'use_ring',
  description:
    'Smart rings over BLE from this Mac. family=jy (default; LoraFit SR116 / JY-Y3 rings): scan, gatt, info, battery, steps, settime, find (vibrate), alarms, hr (live N s), spo2, temp, sleep, sync (history N days), raw (hex cmd), listen — this ring holds one central, it must be off its phone first. family=sy15 (RWfit SY15-B, RW SDK v2 protocol, docs/PROTOCOL-SY15.md): scan, init, info, battery, steps, settime, find (= vibrate; level 1..3), hr/spo2/hrv/stress (live, ring must be worn), sync (history, read-only unless delete), raw (key hex), listen — macOS keeps it connected, no phone action needed. Wraps ring-cli from github.com/cagataycali/lord-the-ring; evidence appended to a JSONL.',
  inputSchema: {
    type: 'object',
    properties: {
      action: { type: 'string', enum: [...new Set([...ACTIONS, ...SY15_ACTIONS])], description: 'what to do' },
      family: { type: 'string', enum: ['auto', 'jy', 'sy15'], description: 'ring family (default auto: sy15 when the name starts with SY15 or the address is in RING_SY15_ADDRESS, else jy)' },
      name: { type: 'string', description: 'advertised name (helps family auto-pick, e.g. SY15-B)' },
      level: { type: 'number', description: 'sy15 find: vibration level 1..3 (020B) before buzzing' },
      kinds: { type: 'string', description: 'sy15 sync: comma list steps,hr,spo2,sleep,hrv,stress (default steps,hr,spo2,sleep)' },
      delete: { type: 'boolean', description: 'sy15 sync: consume pages from the ring (RWfit will not see them) — default false' },
      key: { type: 'string', description: 'sy15 raw: key as hex u16, e.g. 0203' },
      key_flag: { type: 'string', description: 'sy15 raw: keyFlag hex (10 get, 00 set, 30 delete)' },
      address: { type: 'string', description: 'CoreBluetooth UUID or MAC of the ring (default: first JY/SR116 found)' },
      seconds: { type: 'number', description: 'scan/hr/listen duration (default 20 / 30)' },
      mode: { type: 'number', description: 'find: vibrate/LED mode (default 1)' },
      days: { type: 'number', description: 'sync: history days (default 3)' },
      cmd: { type: 'number', description: 'raw: JY command id (e.g. 6 = battery)' },
      payload_hex: { type: 'string', description: 'raw: payload hex' },
      reply: { type: 'number', description: 'raw: expected reply cmd id (-1 = same as cmd)' },
      timeout_s: { type: 'number', description: 'kill after this many seconds (default seconds+40, max 300)' },
    },
    required: ['action'],
  },
  async handler(input) {
    const { action } = input;
    const family = pickFamily(input);
    if (family === 'sy15') {
      if (!SY15_ACTIONS.includes(action)) return { ok: false, error: `unknown sy15 action ${action}; one of ${SY15_ACTIONS.join(', ')}` };
      if (!existsSync(CLI)) return { ok: false, error: `ring-cli not found at ${CLI} (clone github.com/cagataycali/lord-the-ring, python3 -m venv .venv, pip install -e .; or set RING_CLI)` };
      const args = ['sy15', action];
      if (action === 'scan' && input.seconds) args.push('--seconds', String(input.seconds));
      if (['hr', 'spo2', 'hrv', 'stress', 'temp', 'listen'].includes(action) && input.seconds) args.push('--seconds', String(input.seconds));
      if (action === 'find' && input.level != null) args.push('--level', String(input.level));
      if (action === 'vibrate' && input.mode != null) args.push('--mode', String(input.mode));
      if (action === 'sync') { if (input.kinds) args.push('--kinds', input.kinds); if (input.delete) args.push('--delete'); }
      if (action === 'raw') {
        if (!input.key) return { ok: false, error: 'sy15 raw needs key (hex u16, e.g. 0203)' };
        args.push(input.key);
        if (input.key_flag) args.push('--key-flag', input.key_flag);
        if (input.payload_hex) args.push('--payload-hex', input.payload_hex);
      }
      if (action !== 'scan') { if (input.address) args.push('--address', input.address); }
      args.push('--evidence', SY15_EVIDENCE);
      const secs = input.seconds ?? (action === 'sync' ? 90 : 40);
      const timeoutMs = Math.min(300, input.timeout_s ?? secs + 40) * 1000;
      const t0 = Date.now();
      const r = await run(args, timeoutMs);
      const data = parseJson(r.out);
      const res = { ok: r.code === 0, family, action, args, ms: Date.now() - t0, data: data ?? r.out, log: r.err.split('\n').filter((l) => !/^\s+(->|<-) /.test(l)).slice(-12).join('\n') };
      if (!res.ok) res.error = r.code === null || r.code === -1 ? 'ring-cli crashed or timed out' : `ring-cli exit ${r.code}`;
      if (data && data.not_worn) res.hint = 'the ring reported the measurement complete instantly with no samples — it is not on a finger';
      return res;
    }
    if (!ACTIONS.includes(action)) return { ok: false, error: `unknown action ${action}; one of ${ACTIONS.join(', ')}` };
    if (!existsSync(CLI)) return { ok: false, error: `ring-cli not found at ${CLI} (clone github.com/cagataycali/lord-the-ring, python3 -m venv .venv, pip install -e .; or set RING_CLI)` };
    const args = [action];
    if (action === 'scan' && input.seconds) args.push('--seconds', String(input.seconds));
    if (['hr', 'listen'].includes(action) && input.seconds) args.push('--seconds', String(input.seconds));
    if (action === 'find' && input.mode != null) args.push('--mode', String(input.mode));
    if (action === 'sync' && input.days != null) args.push('--days', String(input.days));
    if (action === 'raw') {
      if (input.cmd == null) return { ok: false, error: 'raw needs cmd' };
      args.push(String(input.cmd));
      if (input.payload_hex) args.push('--payload-hex', input.payload_hex);
      if (input.reply != null) args.push('--reply', String(input.reply));
    }
    if (NEEDS_ADDRESS.has(action)) {
      if (input.address) args.push('--address', input.address);
      args.push('--evidence', EVIDENCE);
    }
    const secs = input.seconds ?? (action === 'scan' ? 20 : 30);
    const timeoutMs = Math.min(300, input.timeout_s ?? secs + 40) * 1000;
    const t0 = Date.now();
    const r = await run(args, timeoutMs);
    const data = parseJson(r.out);
    const res = { ok: r.code === 0, action, args, ms: Date.now() - t0, data: data ?? r.out, log: r.err.split('\n').slice(-12).join('\n') };
    if (!res.ok) res.error = r.code === null || r.code === -1 ? 'ring-cli crashed or timed out' : `ring-cli exit ${r.code}`;
    if (!res.ok && /not found|no ring|timeout|TimeoutError/i.test(r.err)) res.hint = 'ring not visible: it is probably still connected to LoraFit on a phone — turn that phone\'s Bluetooth off or unpair, wait 5 s, retry';
    return res;
  },
};
