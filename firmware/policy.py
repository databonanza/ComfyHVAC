"""Local installer settings. Changes require the physical enable switch OFF."""
DEFAULTS = {
    "heat_min_run": 0, "compressor_min_run": 0, "compressor_off": 300,
    "changeover": 300, "valve_settle": 5, "stage_delay": 600,
    "aux_delay": 900, "aux_delta": 3.0, "offset": 0.0,
    "filter_seconds": 10, "freeze_enabled": True, "freeze_temp": 45.0,
    "timezone": "UTC"
}
ZONES = ("UTC", "US/Eastern", "US/Central", "US/Mountain", "US/Arizona", "US/Pacific")
RANGES = {
    "heat_min_run": (0, 600), "compressor_min_run": (0, 600),
    "compressor_off": (300, 1800), "changeover": (300, 1800),
    "valve_settle": (5, 60), "stage_delay": (300, 3600),
    "aux_delay": (300, 3600), "aux_delta": (2, 15),
    "offset": (-5, 5), "filter_seconds": (0, 60), "freeze_temp": (38, 55)
}
INTEGER = ("heat_min_run", "compressor_min_run", "compressor_off",
           "changeover", "valve_settle", "stage_delay", "aux_delay", "filter_seconds")


def validate(obj):
    if not isinstance(obj, dict) or set(obj) != set(DEFAULTS):
        raise ValueError("all installer settings required")
    out = dict(obj)
    for key, (lo, hi) in RANGES.items():
        val = obj[key]
        if type(val) not in (int, float) or not lo <= val <= hi:
            raise ValueError("invalid " + key)
        if key in INTEGER and int(val) != val:
            raise ValueError("integer required: " + key)
        if key in INTEGER:
            out[key] = int(val)
    if type(obj["freeze_enabled"]) is not bool or obj["timezone"] not in ZONES:
        raise ValueError("invalid freeze or timezone setting")
    return out
