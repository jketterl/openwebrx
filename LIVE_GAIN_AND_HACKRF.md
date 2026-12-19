# Shared live gain and HackRF narrowband profiles

## Live gain is opt-in

In the RTL-SDR, SDRplay or HackRF device settings, enable **Allow listeners to adjust shared gain** (`allow_live_gain: true`) only if all listeners should be able to change that device's gain. The default is disabled. The server checks this setting and the active receiver type on every request. The controls affect all listeners on the receiver; they are not independent per-browser gain or volume controls. Changes update the existing `rf_gain` property and are broadcast through the normal receiver configuration subscription. A slider change does not write configuration to disk, although a subsequent administrator save may persist the current property value.

Supported controls:

- R820T/R820T2 RTL-SDR: discrete gain steps from 0 to 49.6 dB. Other RTL tuner gain tables are not supported by this UI.
- SDRplay RSP1A: aggregate manual gain from 0 to 48 dB, not individual RFGR/IFGR stages. Other SDRplay models/ranges are not qualified for this UI.
- HackRF: LNA 0–40 dB in 8 dB steps, AMP 0/14 dB, VGA 0–62 dB in 2 dB steps.

Manual adjustment replaces the current manual/automatic gain selection. Gain updates are sent when a slider change is committed, not continuously while dragging. Invalid values and actions for a different receiver type are rejected without modifying gain.

## HackRF 250 and 500 kS/s output

Profiles can now select 250,000 or 500,000 complex samples/second. These are actual post-filter IQ output rates, not waterfall-only zoom. Both use a 2 MS/s hardware stream and the existing pycsdr `FirDecimate` module (factors 8 and 4 respectively) before any receiver DSP readers. Existing 1–20 MS/s profiles retain their original hardware rate and bypass the extra filter.

Switches into/out of narrowband mode, and between the two narrow rates, restart the source through its normal lifecycle so consumers reconnect to a correctly rated buffer. Frequency/gain changes do not restart it. Repeated narrow-rate property events send the physical rate to the connector, not the output rate.

This patch does not enable native HackRF PPM correction: support depends on the installed SoapyHackRF version. It also does not change SDRplay calibration, install transcription components, change saved profiles, or enable live gain on existing installations.

## Testing

`python3 -m unittest discover -s test -v`

The source tests require the normal OpenWebRX runtime dependencies (including pycsdr) and NumPy for the deterministic IQ fixture. No SDR hardware is opened by these tests. The fixture checks output sample count, wanted-tone amplitude, alias rejection, source transition handling, configuration ranges, gain validation and default-disabled/device-mismatch behavior. With Playwright and Chromium installed, `node test/live_gain_browser.cjs` exercises actual UI gain visibility and emitted messages for all three device types (Chromium executable defaults to `/usr/bin/chromium`).

Hardware provenance: the decimation path has run on a deployed HackRF receiver; the aggregate SDRplay controls have run on an RSP1A. The upstream port adds the opt-in guard and removes automatic configuration persistence. RTL support has validation/browser coverage but no new physical RTL-SDR test in this change. Upstream acceptance remains subject to maintainer review.

## Persistent precise PPM controls

The separate **Allow listeners to adjust shared PPM correction** device setting (`allow_live_ppm`) is disabled by default. When enabled on a supported driver, the receiver page shows an exact numeric PPM field bounded to −6…+6 (−60…+60 for HackRF), ±0.01 PPM adjustment buttons, Apply, and zero reset. The slider is removed. Loading the page does not change or round the saved value. Typing edits a draft; Apply or Enter saves it. Fine-adjustment buttons save immediately, preserving fractional precision; Escape discards a draft. The exact current value is displayed separately.

Corrections are stored per device, not per browser or profile, and survive restart. The server validates the receiver identity, limits and expected previous value to reject stale-tab edits. It atomically replaces the settings file while preserving other settings and file ownership/mode; a failed save rolls back the live property. Changing correction affects every listener on that device.

This does **not** enable PPM support in a driver that lacks it. In particular, upstream SoapyHackRF/OpenWebRX combinations declaring no PPM support will not show the slider; custom installations with native correction support can expose it through their device description. Automated calibration is not included.

Saved legacy corrections outside the receiver-specific range are not clamped or rewritten during loading/upgrades. The exact value is displayed with an out-of-range notice; an explicit slider move replaces it with a value inside its permitted range.
