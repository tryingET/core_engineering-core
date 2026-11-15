---
summary: "Evidence and decision record for the Monkey C (Garmin Connect IQ) pilot lane, mined from the SIGIL fenix 7S sessions in AGNT (2026-09-30 to 2026-10-11)."
read_when:
  - "Deciding whether the monkeyc pilot lane should be promoted, revised or retired."
  - "Checking where a rule in engineering-monkeyc.md came from."
type: "evidence"
---

# Monkey C lane pilot: evidence and decision record (AK8761)

## Sources (read-only, not copied here)

- AGNT session transcripts (unfirehose format) of the SIGIL project: the operator's main
  session (`chat/696378f1`, about 845 KB, 2026-09-30 to 2026-10-03), 12 sub-agent sessions of
  `agent-sigil-engineer` (2026-10-01 to 2026-10-11), and the SIGIL-related parts of three
  more chat sessions (`a25c5bf2`, `56859a91`, `4bb9220d`).
- The SIGIL project docs and probes: the README, the delivery ledger (which takes precedence
  over README completion claims), the release preflight, `watch/build.sh`, the manifest and
  jungle, the `TEST-NOTES.md` files of each repro widget, and the crash-log read-back.
- Mining: four independent readers. Their 157 findings each carry a status (seen on the
  watch / read back from the watch / compiled / mock-run / design / hypothesis) and a
  pointer into the transcript. They are kept in the private device home
  (`softwareco/infra/fenix7s`, `docs/project/2026-11-15-sigil-mining/`) and in AK8761
  evidence. They are not public, because they quote private sessions.

Only findings with status "seen on the watch" or "read back from the watch" are written in
the lane as watch behaviour. Design findings and compiled-only findings are labelled as
such.

## Decision record

- **Problem:** Connect IQ work went wrong repeatedly in the same ways: a widget that was never
  compiled, background code that crashed on the watch every 5 minutes while compiling clean,
  "installed" and "restored" claimed before any read-back, a requirement weakened so a test
  would pass, and guesses where the crash log already had the answer. Each round cost the
  operator physical test cycles.
- **Audience and scope:** repositories that build Connect IQ apps. Non-goals: Garmin Mobile
  SDK companion apps, watch faces and data fields (not exercised), and iOS.
- **Rule:** separate evidence levels for on-watch claims. Read the crash log before
  guessing. Keep `Attention` out of background code. Request the wake, then exit at once.
  Use the one-variable repro ladder. Treat an install as done only when it is read back.
- **Strongest alternative:** keep everything repo-local in the SIGIL project. It was rejected
  because the next watch project would not find it, and the operator asked for
  engineering-core.
- **Counterevidence and exceptions:** one watch (fenix 7S, firmware 27.18), one app type
  (widget/glance) and one operator. Garmin may change background permissions per firmware.
  The sleep-mode prompt suppression rests on few trials, and the exact Garmin rule is
  unknown (support was asked).
- **Falsification:** a firmware or watch where `Attention` works in the background, or where
  the wake prompt appears without an immediate `exit`, narrows the lane to the named
  devices. If a second Connect IQ project finds the evidence levels too costly to keep, the
  rule is revised.
- **Adoption and compatibility:** opt-in pilot in `catalog.pilots.json`. No default changes
  and no lane-conformance fixture: the device packs need a Garmin login, so CI cannot install
  them. Rollback: remove the catalog entry and the lane file.
- **Review trigger:** the next Connect IQ project, or a new major firmware on the fenix 7S, or
  2027-05-15, whichever comes first. An expired pilot stays a proposal.
- **Retirement signal:** no Connect IQ work for a year, or Garmin documentation that covers
  these rules on its own.
- **Promotion to stable** needs evidence from a second, independent Connect IQ project. That
  is an owner decision; this record does not promote anything.
