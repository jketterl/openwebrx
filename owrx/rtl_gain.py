import math


RTL_GAIN_TENTHS = (
    0,
    9,
    14,
    27,
    37,
    77,
    87,
    125,
    144,
    157,
    166,
    197,
    207,
    229,
    254,
    280,
    297,
    328,
    338,
    364,
    372,
    386,
    402,
    421,
    434,
    439,
    445,
    480,
    496,
)


def normalize_rtl_gain(params):
    if not isinstance(params, dict):
        raise TypeError("gain parameters must be an object")
    if "gain" not in params or isinstance(params["gain"], bool):
        raise ValueError("gain must be a number")
    try:
        value = float(params["gain"])
    except (TypeError, ValueError):
        raise ValueError("gain must be a number")
    if not math.isfinite(value):
        raise ValueError("gain must be finite")
    tenths = round(value * 10)
    if abs(value * 10 - tenths) > 1e-6 or tenths not in RTL_GAIN_TENTHS:
        raise ValueError("unsupported R820T gain: {0}".format(value))
    return tenths / 10.0
