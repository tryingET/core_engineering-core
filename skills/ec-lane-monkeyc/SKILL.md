---
name: ec-lane-monkeyc
description: "[ec-lane] Pilot lane for Garmin Connect IQ apps in Monkey C: SDK and device-pack setup, signing, sideloading over MTP, background and wake rules on the watch, crash logs, and evidence levels for on-watch claims. Load when: Building, signing or sideloading a Connect IQ app (widget, glance, watch-app) in Monkey C.; Using a Connect IQ background service, temporal events, web requests or requestApplicationWake.; Debugging a Connect IQ app that fails silently on the watch.; Claiming that something works on a Garmin watch."
---

---
summary: "Pilot lane for Garmin Connect IQ apps in Monkey C: SDK and device-pack setup, signing, sideloading over MTP, background and wake rules on the watch, crash logs, and evidence levels for on-watch claims."
read_when:
  - "Building, signing or sideloading a Connect IQ app (widget, glance, watch-app) in Monkey C."
  - "Using a Connect IQ background service, temporal events, web requests or requestApplicationWake."
  - "Debugging a Connect IQ app that fails silently on the watch."
  - "Claiming that something works on a Garmin watch."
type: "guide"
---

# Monkey C lane — Garmin Connect IQ (pilot)

**Status: pilot.** Mined from one project, SIGIL (a fenix 7S widget/glance with a phone
relay, 2026-09-30 to 2026-10-11, SDK 9.2.0, firmware 27.18). Everything marked *seen on the
watch* was seen on that watch. Other watches, firmware and API levels may differ, so record the
device before reusing a rule. There is no lane-conformance fixture: the device packs need a
Garmin login, so CI cannot install the toolchain. Evidence and the decision record are in
`docs/evidence/2026-11-15-monkeyc-lane-pilot.md`.

## Toolchain

- **SDK:** the Linux Connect IQ SDK zip downloads without an account. The SDK path lives in
  `~/.Garmin/ConnectIQ/current-sdk.cfg`, and build scripts read it from there, never a
  hard-coded path. The SDK ships `doc/` (HTML API reference with "Since: API Level" per member;
  use it offline for error codes and availability), `samples/` (`BackgroundTimer`,
  `WebRequest` are known-good starting points) and `bin/` (compiler, simulator).
- **Device packs** need a Garmin account. `connect-iq-sdk-manager` (CLI): accept the
  agreement **first** (it refuses login until then; accepting is the operator's legal act, so
  ask), then log in (browser SSO, or credentials the operator types in their own shell), then
  download the pack. Packs go to `~/.Garmin/ConnectIQ/Devices/<id>`. Without one, `monkeyc`
  stops with `Invalid device id specified: '<id>'`.
- **The latest SDK is not the watch's API level.** The firmware's Connect IQ version decides
  what runs. Record both numbers with their sources, because they can disagree:
  `DeviceSettings.monkeyVersion` said 5.2.0 while the crash log said 6.0.2 on the same watch.
- **Developer key:** RSA 4096 in unencrypted PKCS#8 DER
  (`openssl genrsa 4096 | openssl pkcs8 -topk8 -outform DER -nocrypt`), mode 600, kept outside
  the project (for example `~/.garmin-dev/`). Only the compiler reads it. Agents never print it,
  and keys stay on the machine that made them.

## Build

- `monkeyc -d <device> -f monkey.jungle -y <key.der> -o build/<App>.prg -w`. The smallest
  jungle is one line: `project.manifest = manifest.xml`.
- Declare `<iq:languages>` in the manifest. Without it the build warns "no supported languages
  defined", which is harmless.
- **Type checks:** an API that takes `Dictionary<Object, Object>` rejects a
  `Dictionary<String, Object>` literal; cast it with `as Dictionary<Object, Object>`.
- Every artifact gets its byte size and SHA-256 recorded. A `.prg` with a baked-in secret is a
  secret: never attach or publish it.
- **Experiments** get their own app UUID and `.prg` name, so they install beside the product and
  never replace it. The same UUID replaces the installed app in place.

## Settings and secrets

Sideloaded apps get **no settings screen** in Garmin Connect (only store apps do). Per-user
values such as a relay token are injected at build time into a **staged copy** of the sources;
the repository keeps an empty value. Keep the stage's layout the same as the source tree: crash
logs report staged paths and line numbers.

## Install over USB (MTP)

- Copy the `.prg` to `GARMIN/Apps/` over MTP. The watch installs it **when unplugged**. No
  unlock or developer mode is needed.
- **No host MTP stack or root is required.** Run libmtp in a throwaway container that gets only
  the watch's node (`--device /dev/bus/usb/BBB/DDD`), and mount tmpfs over the sysfs entries of
  every other USB device. Otherwise libmtp takes the first MTP device it finds (a phone).
  Alpine: `apk add libmtp-examples`. A pure pyusb MTP client also works for reading.
- `mtp-sendfile` was rejected by the fenix 7S. A small libmtp helper that sets the parent's
  storage ID explicitly and the file type to unknown works.
- **An install is shown only by reading it back:** the file listed at the expected size, after
  a bounded retry for USB enumeration right after plug-in. An install script's exit code proves
  nothing (one exited 0 with no device attached).
- Installed `.prg` files are **not visible** over MTP afterwards. Remove test apps in the
  watch's app menu. Never delete by guessed object ID, and never touch `OUT.BIN`. The watch's
  MTP object list can go stale within one connection (duplicate names, silent or wrong
  deletes): unplug and let it rebuild.
- **Identify the hardware variant by part number,** not by the USB/libmtp label or the build
  target. "fenix 7S" and "fenix 7S Pro" are separate SDK targets.

## Background, timers and wake (seen on the watch unless marked)

- **`Toybox.Attention` is not available to the background process.** Even
  `Attention has :vibrate` raises `Permission Required: Module 'Toybox.Attention' not available
  to 'Background'`, outside any `try`, so the rest of the callback is lost. The compiler accepts
  the code. Keep `Attention` out of background code and guard it with a source test.
- **Alert from the background:** finish everything (fetch, store the card in
  `Application.Storage`, bookkeeping), then call `Background.requestApplicationWake(msg)` and
  **immediately** `Background.exit(null)`. The system then shows its own "open app?" prompt with
  a short vibration of fixed length. This works for a watch-app and a widget/glance, from one-shot
  and recurring temporal events, and from inside a `makeWebRequest` callback. A second request,
  or any work between wake and exit, suppressed the prompt. Don't pass the card through the exit
  payload, and a null exit must not erase the stored card.
- **`requestApplicationWake` returns Void.** A return is not a display receipt. With Do Not
  Disturb / Sleep Mode on, the call returned and nothing appeared. There is no priority or
  bypass parameter, and DND is read-only to apps. Defer while DND is on, with bounded retries.
- **Sleep signals disagree.** Manually started Sleep Mode showed as `doNotDisturb = true`,
  while the deprecated `ActivityMonitor.Info.isSleepMode` and the profile's sleep window both
  said no. Record each signal separately, never as one "quiet" bit.
- **Temporal events:** the floor is 5 minutes. `registerForTemporalEvent(Moment)` fires once;
  `registerForTemporalEvent(Duration)` repeats until `deleteTemporalEvent()`. The registration
  is per app, overwrites the previous one and **survives closing the app; BACK does not stop
  it**. Register only on an explicit start, give every recurring experiment a stop control,
  and stop it before the next experiment.
- After installing a new build, open the app once and press BACK: that registers the
  background event again.
- **Glance data** must come from the background (`onBackgroundData` → Storage). Data written
  only while the app is open leaves the glance empty (design finding from a defect).

## Web requests and the phone

- The watch's `makeWebRequest` goes through **whichever phone's Garmin Connect currently holds
  the Bluetooth connection.** Check which one before debugging a timeout: one was traced to a
  tablet, not the phone running the relay. Only Garmin Connect is needed on the phone. On
  Android, `http://127.0.0.1:<port>` reached a relay on that phone.
- While Garmin Connect is disconnected, background requests stop **silently**. Give test
  questions a time-to-live longer than such gaps.
- Negative response codes are SDK constants, not HTTP: `-104` = `BLE_CONNECTION_UNAVAILABLE`.
  "Bluetooth connected" in Garmin Connect does not mean the relay is listening: check the port.
- Heart rate from `Activity.getActivityInfo()` is null outside an activity; fall back to
  `SensorHistory` (fallback compiled, not seen on the watch).
- Instant alerts with the app closed need a companion phone app (Mobile SDK messages).
  Otherwise latency is up to the 5-minute background interval (design).

## Debugging

- **Read the crash log first:** `GARMIN/APPS/LOGS/CIQ_LOG.YML` (rotating to `CIQ_LOG.BAK`),
  over MTP, with no reinstall. It names the error, the file, line and function, the firmware and
  the part number. In SIGIL, several rounds of guessing (sleep, DND) happened before it was read.
- Show the last request's status on screen (`HTTP 200 JSON OK`, `HTTP <code>`, `REQUEST THREW`)
  so a silent exit becomes visible.
- Diagnostics sent with the next background check are one cycle late. Read logs with that in mind.

## Tests and evidence levels

Keep these levels apart in every report. Never claim more than the level reached:

1. **compiled** — `monkeyc` succeeded;
2. **source-checked** — `node --test` checks over the `.mc` source (for example: no
   `Attention` in background code; wake directly followed by `exit(null)`). These are
   regression guards, not behaviour tests;
3. **mock-run** — extracted function bodies run in Node against mocked Toybox modules. This is
   not a simulator and not firmware;
4. **transferred** — read back on the watch at the expected size;
5. **API returned** — on-watch diagnostics show the call returned;
6. **seen on the watch** — the operator saw or felt it, recorded in their words and scoped
   ("it worked" after one prompt is not two recurring prompts).

The simulator and browser mock-ups test UI and state machines; they prove nothing about firmware.

**Repro ladder.** When behaviour on the watch is in question, start from the SDK sample that
works and add **one variable per build**, each build its own app ID and notes:
watch-app → widget/glance → recurring timer → web-request callback → product. Stop at the
first boundary that fails. Do not strip down the failing product instead. Test one mechanism
per experiment (prompt and vibration are separate observations), with a checkpoint between
calls, not only around them. A mock fixture once passed while the real endpoint returned a
different title and the app exited silently for an hour: check mocks against real responses.

## Working with the operator on a watch

- Automate what a machine can see: USB attach, install read-back, background check arrived,
  answer recorded. Ask the operator only to plug, unplug, open, and say what they saw or felt.
- Read results after the operator has acted. Check the relay's record before asking them.
- When the watch is attached and the next step is in scope, build, install and verify in one go.
  Stop only for physical actions or authorizations.
- Never weaken a requirement to make a test pass. After an unexplained failure, add
  instrumentation or read the crash log rather than rebuild on a guess.
- Upstream reports: a minimal repro, the exact watch/firmware/Connect IQ/SDK versions, an
  expected-versus-observed table, sanitized logs, and the caveat that an API return is not a
  display receipt. Ask the Connect IQ developer forum first; file a bug report once the
  behaviour is confirmed.

## Conditionally loaded addenda

### Justfile addendum

Read the lane-specific Justfile addendum only when:
- `Justfile` is missing
- the standardized targets are absent or drifting
- you are explicitly establishing or reconciling the repo-local `Justfile`

Otherwise, do not load the addendum by default.

Companion doc:
- `engineering-monkeyc.justfile.md`

## Discipline candidates

The evidence levels, the one-variable repro ladder, "read the device log first" and "stop
recurring experiments" are not Monkey C specific. They belong in `disciplines/testing.md`
once a second device project (Android, firmware) gives independent evidence.
