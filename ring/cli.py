"""ring-cli — scan / info / battery / hr --live / spo2 / temp / steps / sleep / history / sync / settime / find / raw."""
from __future__ import annotations

import asyncio
import json
import time

import typer

from . import commands as C
from .transport import Evidence, Ring, decode_mfr, find_ring, system_connected_rings
from .sy15 import sy15_app

app = typer.Typer(no_args_is_help=True, add_completion=False)
app.add_typer(sy15_app, name="sy15", help="RWfit SY15-B ring — docs/PROTOCOL-SY15.md")
ADDR = typer.Option(None, "--address", "-a", help="CoreBluetooth UUID / MAC of the ring (else auto-scan)")
EVID = typer.Option("evidence/raw.jsonl", "--evidence", "-e")


def _run(coro):
    return asyncio.run(coro)


def _out(x):
    print(json.dumps(x, indent=2, default=str))


async def _connect(address, evidence, verbose=True) -> Ring:
    if not address:
        held = await system_connected_rings()
        if held:
            address = held[0].address
            typer.echo(f"attaching to macOS-held {held[0].name} {address}", err=True)
    if not address:
        hit = await find_ring(20)
        if not hit:
            typer.echo("no ring advertising (is it connected to LoraFit? off the charger?)", err=True)
            raise typer.Exit(2)
        dev, adv = hit
        address = dev.address
        typer.echo(f"found {adv.local_name} {address} rssi={adv.rssi}", err=True)
    r = Ring(address, Evidence(evidence), verbose=verbose)
    await r.__aenter__()
    return r


@app.command()
def scan(seconds: float = 20):
    """List ring-like advertisers with decoded manufacturer data."""
    async def go():
        from bleak import BleakScanner
        seen = {}

        def cb(dev, adv):
            from .transport import is_ring
            if is_ring(adv.local_name, adv.service_uuids, adv.manufacturer_data):
                seen[dev.address] = dict(address=dev.address, name=adv.local_name, rssi=adv.rssi,
                                         uuids=adv.service_uuids, mfr=decode_mfr(adv.manufacturer_data))
        async with BleakScanner(cb):
            await asyncio.sleep(seconds)
        _out(list(seen.values()))
    _run(go())


@app.command()
def gatt(address: str = ADDR, evidence: str = EVID):
    """Connect and dump the full GATT table (reads every readable characteristic)."""
    async def go():
        r = await _connect(address, evidence)
        try:
            _out(await r.dump_gatt())
        finally:
            await r.__aexit__(None, None, None)
    _run(go())


@app.command()
def info(address: str = ADDR, evidence: str = EVID, bas: bool = typer.Option(False, help="also read GATT Battery Service 0x2A19 (may trigger a macOS pairing → the ring becomes a bonded 'Mouse' and stops advertising for everyone else)")):
    """Device info + features + battery (JY cmds 37/55/6 + BAS 2A19)."""
    async def go():
        r = await _connect(address, evidence)
        try:
            _out(dict(device_info=await C.get_device_info(r), features=await C.get_features(r),
                      battery=await C.get_battery(r), bas_percent=(await r.read_battery_bas()) if bas else None))
        finally:
            await r.__aexit__(None, None, None)
    _run(go())


@app.command("audio-state")
def audio_state_cmd(address: str = ADDR, evidence: str = EVID):
    """0x2F queryAudioState + 0x3D offline file count."""
    from . import audio
    async def go():
        r = await _connect(address, evidence)
        try:
            return {"state": await audio.query_state(r), "offline_files": await audio.file_count(r)}
        finally:
            await r.__aexit__(None, None, None)
    _out(_run(go()))


@app.command("audio-pull")
def audio_pull(out: str = "captures/memo.opus", address: str = ADDR, evidence: str = EVID, no_clear: bool = False,
               max_s: float = 300.0):
    """Download the on-ring voice memo(s): 0x40 → 0x34 stream → .opus (+ .wav via ffmpeg) → 0x36 clear."""
    from . import audio
    async def go():
        r = await _connect(address, evidence)
        try:
            return await audio.pull_offline(r, out, clear=not no_clear, max_s=max_s)
        finally:
            await r.__aexit__(None, None, None)
    _out(_run(go()))


@app.command("audio-post")
def audio_post(path: str, name: str = typer.Option(None, help="ring name as advertised, e.g. JY-Y3-xxxx"),
               ble_address: str = typer.Option(None, help="ring MAC as `info` reports it")):
    """POST an already-pulled .opus memo to tiny (/api/health/media). Idempotent server-side (sha256)."""
    from . import export as X
    _out(X.post_media(path, {k: v for k, v in {"name": name, "ble_address": ble_address}.items() if v}))


@app.command("audio-record")
def audio_record(seconds: float = 10.0, out: str = "captures/live.opus", mode: int = 1, address: str = ADDR, evidence: str = EVID):
    """Phone-style live recording: 0x30 controlAudioMode(mode) → 0x32/0x33 frames → .opus/.wav → 0x30 stop."""
    from . import audio
    async def go():
        r = await _connect(address, evidence)
        try:
            return await audio.record_online(r, seconds, out, mode=mode)
        finally:
            await r.__aexit__(None, None, None)
    _out(_run(go()))


@app.command()
def bridge(address: str = ADDR, evidence: str = "evidence/bridge.jsonl", days: int = 2, flush_s: float = 30.0,
           resync_s: float = 900.0, post: bool = True, auto_hr_min: int = 5, pidfile: str = "~/.tiny/ring/bridge.pid"):
    """Stay connected: handshake → history sync → live HR/battery/SpO2/temp/button → POST to tiny health; auto-reconnect.
    Refuses to start when the pidfile names a live bridge (two bridges = every frame posted twice)."""
    import os
    from pathlib import Path
    from .bridge import Bridge
    pf = Path(pidfile).expanduser()
    if pf.exists():
        try:
            old = int(pf.read_text().strip() or 0)
            if old and old != os.getpid():
                os.kill(old, 0)
                raise typer.Exit(typer.echo(f"bridge already running (pid {old}); stop it or pass --pidfile", err=True) or 2)
        except (ProcessLookupError, ValueError):
            pass
    pf.parent.mkdir(parents=True, exist_ok=True)
    pf.write_text(str(os.getpid()))
    b = Bridge(address, evidence, days=days, flush_s=flush_s, resync_s=resync_s, post=post, auto_hr_min=auto_hr_min)
    try:
        _run(b.run())
    except KeyboardInterrupt:
        _out(b.stats)


@app.command()
def handshake(address: str = ADDR, evidence: str = EVID):
    """LoraFit's post-connect sequence (time, app-info, auto-HR, features, info, battery)."""
    _run(_simple(address, evidence, lambda r: C.handshake(r, heartbeat=False)))


@app.command()
def battery(address: str = ADDR, evidence: str = EVID):
    _run(_simple(address, evidence, C.get_battery))


@app.command()
def steps(address: str = ADDR, evidence: str = EVID):
    _run(_simple(address, evidence, C.get_steps))


@app.command()
def settime(address: str = ADDR, evidence: str = EVID):
    _run(_simple(address, evidence, C.set_time))


@app.command()
def find(mode: int = 1, address: str = ADDR, evidence: str = EVID):
    """vibrateLED(mode)."""
    _run(_simple(address, evidence, lambda r: C.find_ring(r, mode)))


@app.command()
def alarms(address: str = ADDR, evidence: str = EVID):
    _run(_simple(address, evidence, C.get_alarms))


async def _simple(address, evidence, fn):
    r = await _connect(address, evidence)
    try:
        _out(await fn(r))
    finally:
        await r.__aexit__(None, None, None)


@app.command()
def hr(seconds: float = 30, address: str = ADDR, evidence: str = EVID):
    """Live heart rate for N seconds (cmd 7 → cmd 11 stream → cmd 8)."""
    async def go():
        r = await _connect(address, evidence)
        try:
            s = await C.hr_live(r, seconds, on_sample=lambda d: print(f"{time.strftime('%H:%M:%S')} HR {d['heart_rate']} bpm"))
            _out(dict(samples=len(s), values=[x["heart_rate"] for x in s]))
        finally:
            await r.__aexit__(None, None, None)
    _run(go())


@app.command()
def spo2(seconds: float = 40, address: str = ADDR, evidence: str = EVID):
    _run(_simple(address, evidence, lambda r: C.spo2_measure(r, seconds)))


@app.command()
def temp(seconds: float = 30, address: str = ADDR, evidence: str = EVID):
    _run(_simple(address, evidence, lambda r: C.temperature_measure(r, seconds)))


@app.command()
def sleep(days: int = 1, address: str = ADDR, evidence: str = EVID):
    async def go(r):
        return [await C.get_sleep(r, d) for d in range(days)]
    _run(_simple(address, evidence, go))


@app.command()
def sync(days: int = 1, address: str = ADDR, evidence: str = EVID):
    """History: step buckets, sleep, health records for the last N days."""
    async def go(r):
        return [dict(day=d, steps=await C.get_step_history(r, d), sleep=await C.get_sleep(r, d),
                     health=await C.get_health_record(r, d)) for d in range(days)]
    _run(_simple(address, evidence, go))


@app.command()
def raw(cmd: int, payload_hex: str = "", reply: int = -1, address: str = ADDR, evidence: str = EVID, i_own_this_ring: bool = False):
    """Send an arbitrary JY command; reply=-1 → wait for same cmd id. cmd 39 (reboot/factory reset) and 67 (unbind) need --i-own-this-ring."""
    C.guard_raw(cmd, i_own_this_ring)  # refuse BEFORE touching the radio
    _run(_simple(address, evidence, lambda r: C.raw(r, cmd, payload_hex, None if reply == -1 else reply, i_own_this_ring)))


@app.command()
def listen(seconds: float = 60, address: str = ADDR, evidence: str = EVID):
    """Just subscribe and print every notification (button events, auto-measurements)."""
    async def go(r):
        await asyncio.sleep(seconds)
        return "done"
    _run(_simple(address, evidence, go))


if __name__ == "__main__":
    app()
