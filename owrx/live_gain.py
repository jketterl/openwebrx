"""Opt-in shared receiver gain control; never stores configuration on disk."""
from owrx.rtl_gain import normalize_rtl_gain
from owrx.sdrplay_gain import normalize_sdrplay_gain
from owrx.hackrf_gain import normalize_hackrf_gain
from owrx.form.input import CheckboxInput


GAIN_ACTIONS = {
    "set_rtlsdr_gain": ("RtlSdrSource", normalize_rtl_gain),
    "set_sdrplay_gain": ("SdrplaySource", normalize_sdrplay_gain),
    "set_hackrf_gain": ("HackrfSource", normalize_hackrf_gain),
}


def set_live_gain(source, action, params):
    props = source.getProps()
    if "allow_live_gain" not in props or props["allow_live_gain"] is not True:
        raise ValueError("Live gain control is disabled by the receiver operator")
    if not isinstance(action, str) or action not in GAIN_ACTIONS:
        raise ValueError("Unsupported live gain action")
    source_type, normalize = GAIN_ACTIONS[action]
    if source.__class__.__name__ != source_type:
        raise ValueError("Live gain action does not match the active receiver")
    props["rf_gain"] = normalize(params)


class LiveGainDeviceDescription:
    def getInputs(self):
        return super().getInputs() + [
            CheckboxInput(
                "allow_live_gain",
                "Allow listeners to adjust shared gain",
                infotext="Disabled by default. Changes affect all listeners on this device. "
                + "Live controls support R820T/R820T2 RTL-SDR, RSP1A aggregate gain and HackRF stages. "
                + "Use only with matching hardware. Changes are not automatically saved to disk.",
            ),
            CheckboxInput(
                "allow_live_ppm",
                "Allow listeners to adjust shared PPM correction",
                infotext="Disabled by default. Allows ±6 PPM, or ±150 PPM for HackRF. "
                + "Changes affect all listeners and are remembered per device on disk. "
                + "Only available when the device driver supports PPM correction.",
            )
        ]

    def getDeviceOptionalKeys(self):
        return super().getDeviceOptionalKeys() + ["allow_live_gain", "allow_live_ppm"]
