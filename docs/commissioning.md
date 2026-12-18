# Commissioning ComfyHVAC

Complete [installation and setup](installation.md) first. Keep equipment disconnected during bench tests.

## Pair and synchronize

On an existing member generate a five-minute invite code. On a standalone node enter the member's reserved IP and code, then select Join group. Repeat for up to eight nodes. Any linked dashboard can edit shared or individual schedules. Equipment protection settings remain local. Sync normally runs every 20 seconds per peer; stale status is displayed when updates stop.

## Acceptance checklist

- Verify relay polarity at boot, reset, power loss, sensor disconnect and watchdog reset.
- Verify the physical OFF position interrupts R even with firmware stopped or a relay commanded on.
- Test both window boundaries, compressor restart and changeover delays, configured minimum runs, and sensor recovery.
- Check every output against equipment documentation, including O/B settling and delayed electric AUX. Verify no unsupported terminals are connected.
- Test freeze entry and release with simulated readings. Arrange independent freeze and overheat protection.
- Verify HTTPS rejects an untrusted CA and wrong IP; test PIN rate limiting, session expiry and CSRF protection.
- Test linking, offline operation, schedule convergence and conflicting edits.
- Measure RAM, watchdog and control-loop behavior during concurrent HTTPS traffic on the actual Pico.

A sensor fault releases outputs. With an invalid clock the controller uses a fixed 68–76 °F window. Wi-Fi loss leaves local control running. The prototype has no certified independent safety cutoff.
