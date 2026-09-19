---
description: "Short answers: which rings work, why the scan is empty, why HR is empty, memos, safety."
---

# FAQ

**Which rings work?** — Any ring whose companion app is **LoraFit** and whose
GATT has service `56FF`: the SR116 family (`SR116-xxxx`) and `JY-Y3-xxxx`,
sold under many brands as "AI Recording Ring / AI Translation Ring" with an
HR3918 sensor. The name is a per-unit label; `ring-cli scan` decides by the
manufacturer id `0x594A`. LoraFit's other ring family ("JieTuo", services
`6800/6801/6802`) is a different chip and protocol — not covered.

**Do I need the LoraFit app?** — No. It was used once, as the source of the
protocol. Unpair the ring from it (or the ring will not answer anyone else).

**`ring-cli scan` shows nothing.** — Someone holds the ring (a phone, or macOS
after it bonded the ring as a *Mouse*), or you disconnected less than ~40 s
ago. On a Mac check `/usr/sbin/system_profiler SPBluetoothDataType`; if the
ring is under *Connected*, `ring-cli` will attach to it directly without a
scan. To give it to a phone: Bluetooth settings → ⓘ → Forget.

**`ring-cli hr` returns `[]`.** — The ring does not see a finger: on the
charger, loose, or sensor on the wrong side. There is no error frame in this
protocol; silence is the answer.

**Battery says 100 % but the app said 77 %.** — You read the standard Battery
Service. Use cmd 6 (`ring-cli battery`); the BAS characteristic is not
maintained by this firmware.

**The readings on the charger look like a person.** — They are the cradle (HR
80–103, ~31 °C). Samples carry `charging`; ignore them.

**How long does a memo take to pull?** — About 240 ms of audio per packet at
~50 packets/s: a 6-minute memo streams in ~30 s. Pull before recording the
next one; deletion needs the `0x36` echo.

**Can two rings sync to one phone?** — Yes, each is its own device with its
own label. On a Mac, run one bridge per ring with `-a`.

**Is it safe to point this at my ring?** — Reading is. The driver ships no
reboot, factory-reset, unbind or OTA verb; `ring-cli raw` will send whatever
you type, so do not type 39 or 67. Never write to the `FEF5` service.

**Is this legal?** — It is interoperability research on hardware we own, with
no protection bypassed. See [SECURITY.md](https://github.com/cagataycali/lord-the-ring/blob/main/SECURITY.md).

**Where is the raw ledger?** — [the full ledger](protocol/ledger.md) is the single-file
history of every finding; the reference pages under *Protocol* are the
organised version.
