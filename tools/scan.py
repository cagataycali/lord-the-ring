"""Scan for SR116 / JY rings. Prints every advertiser with name, RSSI, service UUIDs, manufacturer data."""
import asyncio
import json
import sys
from bleak import BleakScanner

DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 15
seen = {}

def cb(dev, adv):
    md = {f"{k:04X}": v.hex() for k, v in adv.manufacturer_data.items()}
    rec = dict(address=dev.address, name=adv.local_name, rssi=adv.rssi, uuids=adv.service_uuids, mfr=md)
    key = dev.address
    hit = (adv.local_name or "").upper().startswith(("SR","JY")) or any("56ff" in u for u in adv.service_uuids) or "22EB" in md
    if key not in seen or hit:
        seen[key] = rec
        if hit:
            print("HIT", json.dumps(rec), flush=True)

async def main():
    async with BleakScanner(cb):
        await asyncio.sleep(DUR)
    print(f"--- {len(seen)} advertisers in {DUR}s")
    for r in seen.values():
        if r["name"] or r["mfr"]:
            print(json.dumps(r))

asyncio.run(main())
