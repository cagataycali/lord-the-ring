# Security

## What this repository is

An interoperability study of a consumer BLE smart ring (SR116 / JY-Y3 family,
sold with the LoraFit app) and a driver that talks to it. The protocol was
recovered from the ring's own radio traffic and the vendor app that ships with
it, so that the owner of a ring can read their own data with software they
control. Nothing here exploits a vulnerability; everything here is what the
vendor app does, written down.

## What we found and how we treat it

- **The ring has no authentication.** Any BLE central in range can connect,
  read vitals, set the time, start a measurement, vibrate it, or pull a stored
  voice memo. This is the vendor's design, not our discovery to fix. The driver
  therefore has no verb for the destructive operations: nothing writes to the
  Dialog SUOTA/OTA service (`FEF5`), and there is no factory-reset, unbind or
  reboot command in `ring-cli`. `ring-cli raw` refuses cmd 39
  (`deviceOperation`: 0 reboot, 2 factory reset) and cmd 67 (unbind) unless you
  pass `--i-own-this-ring`.
- **The ring records audio to flash.** A memo pulled by this driver is written
  to `captures/` (git-ignored) and, if you ask, posted to your own
  tiny.technology account. Nothing is sent anywhere else.
- **Identifiers.** Three ring names appear in the docs (`SR116-088D`,
  `JY-Y3-011A`, `SY15-B`) because they are printed on the boxes and are what the
  rings advertise; no phone addresses, tokens or link keys are committed. Raw
  HCI snoop logs stay out of the tree (they carry the phone↔ring LE key and every
  nearby advertiser); only the decoded ring traffic (`captures/*.att.jsonl`) is
  kept. `evidence/*.jsonl` contain the protocol bytes of the maintainer's own
  rings.

## Reporting

If you find something in this driver that could harm a ring owner — a command
that bricks, a path that leaks a token, a memo that ends up somewhere it
should not — open a GitHub security advisory on this repository or email the
maintainer listed on the GitHub profile of `cagataycali`. Please do not file a
public issue for anything involving audio or credentials. You will get an
acknowledgement within a week.

For issues in the ring firmware itself, contact the vendor; we are not them.
