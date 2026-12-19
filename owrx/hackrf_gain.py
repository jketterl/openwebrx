HACKRF_GAIN_VALUES = {
    "LNA": range(0, 41, 8),
    "AMP": (0, 14),
    "VGA": range(0, 63, 2),
}


def normalize_hackrf_gain(params):
    if not isinstance(params, dict):
        raise TypeError("gain parameters must be an object")

    normalized = {}
    for stage, allowed in HACKRF_GAIN_VALUES.items():
        if stage not in params:
            raise ValueError("missing {0} gain".format(stage))
        raw_value = params[stage]
        if isinstance(raw_value, bool):
            raise ValueError("{0} gain must be an integer".format(stage))
        try:
            value = int(raw_value)
        except (TypeError, ValueError, OverflowError):
            raise ValueError("{0} gain must be an integer".format(stage))
        if isinstance(raw_value, float) and not raw_value.is_integer():
            raise ValueError("{0} gain must be an integer".format(stage))
        if isinstance(raw_value, str) and raw_value.strip() != str(value):
            raise ValueError("{0} gain must be an integer".format(stage))
        if value not in allowed:
            raise ValueError("invalid {0} gain: {1}".format(stage, value))
        normalized[stage] = value

    return "LNA={LNA},AMP={AMP},VGA={VGA}".format(**normalized)
