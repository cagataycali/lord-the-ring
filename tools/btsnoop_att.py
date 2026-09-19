#!/usr/bin/env python3
"""Minimal btsnoop (HCI H4) → ATT parser. No deps.

Usage: btsnoop_att.py capture.log [--json out.jsonl] [--handles] [--all]
Prints every ATT PDU (writes, notifications, reads) with direction, handle, payload hex,
plus a handle→UUID map recovered from Find-Information / Read-By-Type / Read-By-Group responses.
Handles the Android "HCI snoop socket" stream (same btsnoop framing as btsnoop_hci.log).
"""
import json
import struct
import sys
from datetime import datetime, timedelta, timezone


ATT_OPS = {
    0x01: "ERR", 0x02: "MTU_REQ", 0x03: "MTU_RSP", 0x04: "FIND_INFO_REQ", 0x05: "FIND_INFO_RSP",
    0x06: "FIND_BY_TYPE_REQ", 0x07: "FIND_BY_TYPE_RSP", 0x08: "READ_BY_TYPE_REQ", 0x09: "READ_BY_TYPE_RSP",
    0x0A: "READ_REQ", 0x0B: "READ_RSP", 0x0C: "READ_BLOB_REQ", 0x0D: "READ_BLOB_RSP",
    0x10: "READ_BY_GROUP_REQ", 0x11: "READ_BY_GROUP_RSP", 0x12: "WRITE_REQ", 0x13: "WRITE_RSP",
    0x16: "PREP_WRITE_REQ", 0x17: "PREP_WRITE_RSP", 0x18: "EXEC_WRITE_REQ", 0x19: "EXEC_WRITE_RSP",
    0x1B: "NOTIFY", 0x1D: "INDICATE", 0x1E: "CONFIRM", 0x52: "WRITE_CMD", 0xD2: "SIGNED_WRITE",
}


def epoch(us: int) -> datetime:
    # btsnoop timestamps: microseconds since 0000-01-01; 0x00E03AB44A676000 == 1970-01-01
    return datetime.fromtimestamp((us - 0x00E03AB44A676000) / 1e6, tz=timezone.utc)


def records(data: bytes):
    if data[:8] != b"btsnoop\x00":
        raise SystemExit("not a btsnoop file")
    off = 16
    while off + 24 <= len(data):
        olen, ilen, flags, drops, ts = struct.unpack(">IIIIq", data[off:off + 24])
        off += 24
        pkt = data[off:off + ilen]
        off += olen
        if len(pkt) < ilen:
            break
        yield ts, flags, pkt


def uuid_str(b: bytes) -> str:
    if len(b) == 2:
        return "%04x" % struct.unpack("<H", b)[0]
    if len(b) == 16:
        h = b[::-1].hex()
        return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}"
    return b.hex()


def parse(path: str):
    data = open(path, "rb").read()
    acl_buf = {}  # (handle, dir) -> (expected_len, bytes)
    handles = {}  # att handle -> uuid
    events = []
    for ts, flags, pkt in records(data):
        if not pkt or pkt[0] != 0x02:  # H4 ACL data only
            continue
        direction = "TX" if (flags & 1) == 0 else "RX"  # bit0: 0 = host→controller
        hdl_flags, dlen = struct.unpack("<HH", pkt[1:5])
        conn = hdl_flags & 0x0FFF
        pb = (hdl_flags >> 12) & 0x3
        body = pkt[5:5 + dlen]
        key = (conn, direction)
        if pb in (0, 2):  # first fragment
            if len(body) < 4:
                continue
            l2len, cid = struct.unpack("<HH", body[:4])
            acl_buf[key] = [l2len, cid, bytearray(body[4:])]
        elif key in acl_buf:
            acl_buf[key][2] += body
        else:
            continue
        l2len, cid, buf = acl_buf[key]
        if len(buf) < l2len:
            continue
        del acl_buf[key]
        if cid != 0x0004:  # ATT
            continue
        att = bytes(buf[:l2len])
        op = att[0]
        ev = {"t": epoch(ts).isoformat(timespec="milliseconds"), "dir": direction, "conn": conn,
              "op": ATT_OPS.get(op, "0x%02x" % op)}
        if op in (0x12, 0x52, 0x1B, 0x1D, 0x0A, 0x0B, 0x13, 0x0D):
            if op in (0x12, 0x52, 0x1B, 0x1D, 0x0A):
                ev["handle"] = struct.unpack("<H", att[1:3])[0]
                ev["data"] = att[3:].hex()
            else:
                ev["data"] = att[1:].hex()
            if "handle" in ev and ev["handle"] in handles:
                ev["uuid"] = handles[ev["handle"]]
        elif op == 0x05:  # FIND_INFO_RSP: fmt, (handle, uuid)*
            fmt = att[1]
            step = 4 if fmt == 1 else 18
            for i in range(2, len(att) - step + 1, step):
                h = struct.unpack("<H", att[i:i + 2])[0]
                handles[h] = uuid_str(att[i + 2:i + step])
            ev["data"] = att[1:].hex()
        elif op == 0x09:  # READ_BY_TYPE_RSP (characteristic decls): len, (handle, props, valhandle, uuid)*
            ln = att[1]
            for i in range(2, len(att) - ln + 1, ln):
                h, props, vh = struct.unpack("<HBH", att[i:i + 5])
                u = uuid_str(att[i + 5:i + ln])
                handles[vh] = u
                handles[h] = "char-decl:" + u
                ev.setdefault("chars", []).append({"handle": vh, "props": props, "uuid": u})
        elif op == 0x11:  # READ_BY_GROUP_RSP (services): len, (start, end, uuid)*
            ln = att[1]
            for i in range(2, len(att) - ln + 1, ln):
                s, e = struct.unpack("<HH", att[i:i + 4])
                ev.setdefault("services", []).append({"start": s, "end": e, "uuid": uuid_str(att[i + 4:i + ln])})
        elif op == 0x01:
            ev["data"] = att[1:].hex()
        else:
            ev["data"] = att[1:].hex()
        events.append(ev)
    return events, handles


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    events, handles = parse(argv[1])
    show_all = "--all" in argv
    if "--handles" in argv:
        for h in sorted(handles):
            print("0x%04x  %s" % (h, handles[h]))
        return 0
    if "--json" in argv:
        out = argv[argv.index("--json") + 1]
        with open(out, "w") as f:
            for ev in events:
                f.write(json.dumps(ev) + "\n")
        print(f"{len(events)} ATT events → {out}")
    for ev in events:
        if not show_all and ev["op"] not in ("WRITE_REQ", "WRITE_CMD", "NOTIFY", "INDICATE", "READ_RSP", "READ_REQ"):
            continue
        h = ev.get("handle")
        print(ev["t"][11:23], ev["dir"], ev["op"].ljust(9), ("0x%04x" % h if h is not None else "      "),
              (ev.get("uuid") or "").ljust(8), ev.get("data", ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
