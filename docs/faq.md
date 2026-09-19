---
description: "Short answers: which rings work, why the scan is empty, why HR is empty, memos, safety."
---

# FAQ

!!! tldr "In 10 seconds"
    Any **LoraFit** ring with GATT service `56FF` works, no app needed. Empty scan = somebody holds the ring. Empty HR
    = no finger. 100 % battery = you read the wrong service. Charger readings are the cradle. Reading is safe; never
    type `raw 39` / `67` or touch `FEF5`.

| question | answer |
|---|---|
| **Which rings work?** | any ring whose app is LoraFit and whose GATT has `56FF`: `SR116-xxxx`, `JY-Y3-xxxx`, sold under many brands as "AI Recording / Translation Ring" with an HR3918. `ring-cli scan` decides by manufacturer id `0x594A`. LoraFit's other family ("JieTuo", `6800/6801/6802`) is a different chip — not covered |
| **Do I need LoraFit?** | no — it was used once, as the source of the protocol. Unpair the ring from it or it will not answer anyone else |
| **`scan` shows nothing** | a phone or macOS holds it, or you disconnected < 40 s ago. Mac: `/usr/sbin/system_profiler SPBluetoothDataType` — if the ring is under *Connected*, `ring-cli` attaches without a scan. To hand it to a phone: Bluetooth settings → ⓘ → Forget |
| **`hr` returns `[]`** | the ring sees no finger: charger, loose, sensor on the wrong side. No error frame exists; silence is the answer |
| **battery 100 % but the app said 77 %** | you read the Battery Service; use cmd 6 (`ring-cli battery`) |
| **charger readings look like a person** | HR 80–103, ~31 °C is the cradle. Samples carry `charging`; summaries exclude them |
| **how long does a memo take to pull?** | ~50 packets/s × 240 ms of audio each: a 6-minute memo streams in ~30 s. Deletion needs the `0x36` echo |
| **two rings, one phone?** | yes — each is its own device with its own label. On a Mac, one bridge per ring with `-a` |
| **is it safe?** | reading is. No reboot / factory-reset / unbind / OTA verb ships; `ring-cli raw 39|67` is refused without `--i-own-this-ring`. Never write to `FEF5` |
| **is it legal?** | interoperability research on hardware we own, nothing bypassed — [SECURITY.md](https://github.com/cagataycali/lord-the-ring/blob/main/SECURITY.md) |
| **where is the raw ledger?** | [the full ledger](protocol/ledger.md); the *Protocol* pages are the organised version |
