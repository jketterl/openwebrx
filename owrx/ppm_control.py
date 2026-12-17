"""Bounded, device-specific manual PPM with atomic receiver memory."""
import json
import math
import os
from pathlib import Path
import tempfile
import threading

from owrx.config import Config
from owrx.config.core import CoreConfig
from owrx.source import SdrDeviceDescription

_lock = threading.RLock()


def supports_ppm(source):
    if source is None:
        return False
    return SdrDeviceDescription.getByType(source.getProps()["type"]).supportsPpm()


def normalize_ppm(value, limit=6):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("PPM must be a number")
    if not math.isfinite(value) or not -limit <= value <= limit:
        raise ValueError("PPM must be between -{0} and +{0}".format(limit))
    return float(value)


def set_receiver_ppm(source, params, *, allowed):
    if not allowed or not supports_ppm(source):
        raise ValueError("Manual PPM control is unavailable for this receiver")
    if not isinstance(params, dict) or params.get("receiver") != source.getId():
        raise ValueError("Receiver changed; refresh the correction before applying")
    limit = 150 if source.__class__.__name__ == "HackrfSource" else 6
    value = normalize_ppm(params.get("ppm"), limit)
    expected = params.get("expected_ppm")
    if isinstance(expected, bool) or not isinstance(expected, (int, float)) or not math.isfinite(expected):
        raise ValueError("Current correction is required")
    with _lock:
        device = Config.get()["sdrs"][source.getId()]
        old = device["ppm"] if "ppm" in device else 0.0
        effective = source.getProps()["ppm"] if "ppm" in source.getProps() else 0.0
        if abs(float(old) - expected) > 1e-8 or abs(float(effective) - expected) > 1e-8:
            raise ValueError("Correction changed; refresh before applying")
        path = Path(CoreConfig().get_data_directory()) / "settings.json"
        raw = path.read_bytes()
        data = json.loads(raw)
        saved = data["sdrs"][source.getId()]
        if abs(float(saved.get("ppm", 0)) - expected) > 1e-8:
            raise ValueError("Saved correction changed; no setting was overwritten")
        saved["ppm"] = value
        stat = path.stat()
        fd, name = tempfile.mkstemp(prefix=".ppm-slider-", dir=path.parent)
        temporary = Path(name)
        had_ppm = "ppm" in device
        applied = False
        try:
            with os.fdopen(fd, "w") as out:
                json.dump(data, out, indent=4)
                out.write("\n")
                out.flush()
                os.fsync(out.fileno())
            os.chown(temporary, stat.st_uid, stat.st_gid)
            os.chmod(temporary, stat.st_mode & 0o777)
            if path.read_bytes() != raw:
                raise ValueError("Receiver settings changed; retry the correction")
            applied = True
            device["ppm"] = value
            os.replace(temporary, path)
        except Exception:
            if applied:
                if had_ppm:
                    device["ppm"] = old
                else:
                    del device["ppm"]
            raise
        finally:
            if temporary.exists():
                temporary.unlink()
    return value
