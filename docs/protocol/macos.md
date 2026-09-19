---
description: "Why macOS bonds the ring as a Mouse, why that breaks phones, and why it is the fastest transport on a Mac."
---

# macOS and the "Mouse"

The ring advertises HID `0x1812` and reports Apple's own PnP ids
(`VID 0x05AC · PID 0x0220`). During any CoreBluetooth session the **ring**
sends an SMP Security Request — a HID habit — and `bluetoothd` pairs
Just-Works, files the ring under *Mouse* and from then on **auto-connects it
whenever it advertises**. It happened within three minutes of "Forget" with
nothing but a subscribe; the driver cannot avoid it.

## Consequences

- **Phones cannot see a ring the Mac holds.** LoraFit and the tiny app scan
  into silence. To hand the ring back: *System Settings → Bluetooth → ⓘ →
  Forget This Device*, then keep CoreBluetooth apps off it. `blueutil` cannot
  remove LE bonds and may hang; read bonds with
  `/usr/sbin/system_profiler SPBluetoothDataType`.
- **On the Mac it is a gift.**
  `CBCentralManager.retrieveConnectedPeripheralsWithServices([56FF])` returns
  the held ring and `BleakClient(device).connect()` attaches in ~10 ms — no
  scan, no advertising, MTU 512. `ring-cli battery` runs end-to-end in
  0.28 s instead of ~10 s. Several processes can attach at once; detaching does
  not drop the system link. `ring.transport.system_connected_rings()` does
  this and `Ring.__aenter__` tries it first (`evidence: via: system_link`).
- The bonded ring stays connected on and off the charger while in range, so a
  bridge on that Mac never reconnects.

## Policy

One ring, one owner-of-the-link. Decide per ring whether the **phone** (tiny
iOS/Android gateway — the default) or a **Mac** holds it; never both. The
owner's rings live on the phone; the Mac driver is the reference and the
capture toolkit, and the bridge is for a ring that lives at a desk.
