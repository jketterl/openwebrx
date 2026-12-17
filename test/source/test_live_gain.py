import unittest
from owrx.live_gain import set_live_gain
from owrx.rtl_gain import normalize_rtl_gain, RTL_GAIN_TENTHS
from owrx.sdrplay_gain import normalize_sdrplay_gain
from owrx.hackrf_gain import normalize_hackrf_gain


class LiveGainTests(unittest.TestCase):
    def source(self, name, enabled=None):
        props = {"rf_gain": 12}
        if enabled is not None:
            props["allow_live_gain"] = enabled
        return type(name, (), {"getProps": lambda self: props})()

    def test_disabled_and_wrong_device_do_not_change_gain(self):
        for enabled in (None, False, "true", 1):
            source = self.source("RtlSdrSource", enabled)
            with self.assertRaises(ValueError):
                set_live_gain(source, "set_rtlsdr_gain", {"gain": 49.6})
            self.assertEqual(source.getProps()["rf_gain"], 12)
        source = self.source("HackrfSource", True)
        with self.assertRaises(ValueError):
            set_live_gain(source, "set_rtlsdr_gain", {"gain": 49.6})
        self.assertEqual(source.getProps()["rf_gain"], 12)

    def test_supported_actions_update_only_gain(self):
        for name, action, params, expected in [
            ("RtlSdrSource", "set_rtlsdr_gain", {"gain": 49.6}, 49.6),
            ("SdrplaySource", "set_sdrplay_gain", {"gain": 25}, 25.0),
            ("HackrfSource", "set_hackrf_gain", {"LNA": 24, "AMP": 0, "VGA": 62}, "LNA=24,AMP=0,VGA=62"),
        ]:
            source = self.source(name, True)
            set_live_gain(source, action, params)
            self.assertEqual(source.getProps(), {"rf_gain": expected, "allow_live_gain": True})

    def test_rtl_supported_steps_and_invalid_values(self):
        for value in RTL_GAIN_TENTHS:
            self.assertEqual(normalize_rtl_gain({"gain": value / 10}), value / 10)
        for value in (-1, 0.1, 50, True, None, float("nan"), float("inf"), {}, []):
            with self.assertRaises((ValueError, TypeError)):
                normalize_rtl_gain({"gain": value})

    def test_sdrplay_range_and_non_finite_values(self):
        for value in (0, 10, 48):
            self.assertEqual(normalize_sdrplay_gain({"gain": value}), value)
        for value in (-1, 49, True, None, float("nan"), float("inf"), {}, []):
            with self.assertRaises((ValueError, TypeError)):
                normalize_sdrplay_gain({"gain": value})

    def test_hackrf_stage_ranges_and_types(self):
        for stage, invalid in [("LNA", 7), ("AMP", 1), ("VGA", 63)]:
            params = {"LNA": 0, "AMP": 0, "VGA": 0, stage: invalid}
            with self.assertRaises(ValueError):
                normalize_hackrf_gain(params)
        for value in (float("inf"), float("nan"), True, None, 2.5, "2.5", [], {}):
            with self.assertRaises(ValueError):
                normalize_hackrf_gain({"LNA": 0, "AMP": 0, "VGA": value})
        with self.assertRaises(ValueError):
            normalize_hackrf_gain({"LNA": 0, "VGA": 0})

    def test_malformed_actions_and_parameters_leave_gain_unchanged(self):
        source = self.source("RtlSdrSource", True)
        for action, params in [(None, {}), ([], {}), ("missing", {}), ("set_rtlsdr_gain", None), ("set_rtlsdr_gain", {})]:
            with self.assertRaises((ValueError, TypeError)):
                set_live_gain(source, action, params)
            self.assertEqual(source.getProps()["rf_gain"], 12)


if __name__ == "__main__":
    unittest.main()
