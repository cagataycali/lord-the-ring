// use_ring — talk to the LoraFit / JY smart ring (JY-Y3-011A, SR116-088D) from tiny over BLE.
// Thin wrapper around lane R's `ring-cli` (repo cagataycali/lord-the-ring, venv ~/lord-the-ring-lane/.venv).
// JSON on stdout is passed through; stderr (progress) is attached as `log`. The ring holds ONE central:
// it must be disconnected from LoraFit (phone BT off / unpaired) before the Mac can reach it.
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';

const CLI = process.env.RING_CLI || join(homedir(), 'lord-the-ring-lane', '.venv', 'bin', 'ring-cli');
const CWD = process.env.RING_CWD || join(homedir(), 'lord-the-ring-lane');
const EVIDENCE = process.env.RING_EVIDENCE || join(homedir(), '.tiny', 'lord-the-ring-20260919', 'evidence.jsonl');
const ACTIONS = ['scan', 'gatt', 'info', 'battery', 'steps', 'settime', 'find', 'alarms', 'hr', 'spo2', 'temp', 'sleep', 'sync', 'raw', 'listen'];
const NEEDS_ADDRESS = new Set(ACTIONS.filter((a) => a !== 'scan'));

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
    'Smart ring (LoraFit JY-Y3-011A / SR116-088D) over BLE from this Mac: scan, gatt, info, battery, steps, settime, find (vibrate), alarms, hr (live N s), spo2, temp, sleep, sync (history N days), raw (hex cmd), listen (notifications). The ring holds one central — it must be off its phone first. Wraps ring-cli from cagataycali/lord-the-ring; evidence appended to a JSONL.',
  inputSchema: {
    type: 'object',
    properties: {
      action: { type: 'string', enum: ACTIONS, description: 'what to do' },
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
    if (!ACTIONS.includes(action)) return { ok: false, error: `unknown action ${action}; one of ${ACTIONS.join(', ')}` };
    if (!existsSync(CLI)) return { ok: false, error: `ring-cli not found at ${CLI} (clone cagataycali/lord-the-ring, create .venv, pip install -e .)` };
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
