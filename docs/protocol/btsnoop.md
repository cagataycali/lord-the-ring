---
description: "tools/btsnoop_att.py — a dependency-free btsnoop → ATT decoder with handle→UUID recovery."
---

# btsnoop decoder

`tools/btsnoop_att.py` turns a btsnoop (HCI H4) log — from the Android snoop
socket or a bugreport — into the ATT conversation: every write, notification
and read with direction, handle and payload hex. No dependencies beyond
Python 3.

```sh
python3 tools/btsnoop_att.py capture.log                 # writes + notifies, human-readable
python3 tools/btsnoop_att.py capture.log --all           # every ATT PDU (MTU, discovery, reads)
python3 tools/btsnoop_att.py capture.log --handles       # the recovered handle → UUID map
python3 tools/btsnoop_att.py capture.log --json out.att.jsonl
```

Output line:

```
15:05:23.412 TX WRITE_REQ h=0017  fe fc 01 00 01 00 01 00 07 00 b7 7e ae 6a 00 00 00
15:05:23.501 RX NOTIFY    h=0019  fe fc 01 00 01 00 01 00 07 00 ea 07 09 13 0b 05 19
```

## What it does

- Walks btsnoop records (timestamps are µs since year 0; the epoch constant
  is `0x00E03AB44A676000`), keeps HCI ACL packets, reassembles L2CAP
  fragments, and decodes CID 4 (ATT).
- Recovers the **handle → UUID** map from Find-Information / Read-By-Type /
  Read-By-Group responses when the phone discovered services in-band. Android
  caches GATT for bonded peers, so a capture may have no discovery at all —
  then handles stay numeric (the JY handles are constant anyway).
- `--json` emits one object per PDU: `{ts, dir, op, handle, uuid?, hex}` —
  the `captures/*.att.jsonl` files in the repo.

## Reading JY frames in the output

Every JY frame starts `fe fc`; the cmd is the next byte (LE u16, high byte 0).
Payload begins at offset 10. The 13-byte headerless block after device info
(`0c 98 00 <mac> 3a 00 48 00`) is not a JY frame — it is the advertising
manufacturer data echoed on the link.

Pair the decoded lines with `captures/markers.jsonl` (`tools/capture.sh mark`)
to attribute a frame to a UI action.
