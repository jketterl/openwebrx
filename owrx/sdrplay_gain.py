import math


SDRPLAY_GAIN_MIN = 0
SDRPLAY_GAIN_MAX = 48


def normalize_sdrplay_gain(params):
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
    if value < SDRPLAY_GAIN_MIN or value > SDRPLAY_GAIN_MAX:
        raise ValueError("RSP1A gain must be between 0 and 48 dB")
    return round(value, 1)
