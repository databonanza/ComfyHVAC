"""Pure control and schedule logic. All temperatures are Fahrenheit."""
from policy import DEFAULTS


def window(value):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError("window must have two limits")
    lo, hi = float(value[0]), float(value[1])
    if not (45 <= lo < hi <= 90 and hi - lo >= 2):
        raise ValueError("limits must be 45–90 F and at least 2 F apart")
    return [lo, hi]


def schedule(value):
    if not isinstance(value, list) or len(value) != 7:
        raise ValueError("seven days required")
    result = []
    for day in value:
        if not isinstance(day, list) or not 1 <= len(day) <= 8:
            raise ValueError("one to eight periods per day")
        clean, last = [], -1
        for entry in day:
            if not isinstance(entry, list) or len(entry) != 3:
                raise ValueError("invalid period")
            minute = entry[0]
            if type(minute) is not int or not last < minute < 1440:
                raise ValueError("times must be increasing")
            if last == -1 and minute != 0:
                raise ValueError("first period must start at midnight")
            lo, hi = window(entry[1:])
            clean.append([minute, lo, hi])
            last = minute
        result.append(clean)
    return result


def default_schedule():
    return [[[0, 68, 76], [360, 68, 75], [510, 62, 80],
             [1020, 68, 75], [1350, 65, 74]] for _ in range(7)]


def scheduled(days, weekday, minute):
    for entry in reversed(days[weekday]):
        if minute >= entry[0]:
            return entry[1:]
    return days[weekday][0][1:]


def demand(temp, limits):
    return "HEAT" if temp < limits[0] else "COOL" if temp > limits[1] else "IDLE"


class Controller:
    def __init__(self, equipment, policy=None):
        if equipment not in ("conventional", "heat_pump"):
            raise ValueError("unknown equipment")
        self.equipment = equipment
        self.p = dict(DEFAULTS if policy is None else policy)
        self.mode = self.last_mode = "IDLE"
        self.off_at = 0  # full compressor lockout after every boot
        self.stopped = -self.p["changeover"]
        self.started = 0
        self.valve = None
        self.valve_at = 0
        self.reason = "startup lockout"

    def step(self, now, temp, limits, valve_on_heat=False, aux=False, stages=False,
             fan_on_heat=False, force_heat=False):
        out = dict(W1=0, W2=0, Y1=0, Y2=0, G=0, OB=0, AUX=0)
        valid = temp is not None and -20 <= temp <= 140
        held = False
        want = ("HEAT" if force_heat else demand(temp, limits)) if valid else "IDLE"
        hp = self.equipment == "heat_pump"
        if self.mode != "IDLE" and want != self.mode:
            compressor = hp or self.mode == "COOL"
            minimum = self.p["compressor_min_run" if compressor else "heat_min_run"]
            # Hold only for an explicitly configured minimum run. Faults and
            # opposing demand override it. Default zero preserves strict windows.
            if valid and want == "IDLE" and now - self.started < minimum:
                want = self.mode
                held = True
                self.reason = "minimum run"
            else:
                self.stopped = now
                if compressor:
                    self.off_at = now
                self.last_mode = self.mode
                self.mode = "IDLE"
        if not valid:
            self.valve = None
            self.reason = "sensor fault"
            return out
        if want == "IDLE":
            self.reason = "in range"
        elif self.mode == "IDLE":
            compressor = want == "COOL" or hp
            if compressor and now - self.off_at < self.p["compressor_off"]:
                self.reason = "compressor lockout"
            elif self.last_mode not in ("IDLE", want) and now - self.stopped < self.p["changeover"]:
                self.reason = "changeover delay"
            elif hp and self.valve != (valve_on_heat if want == "HEAT" else not valve_on_heat):
                self.valve = valve_on_heat if want == "HEAT" else not valve_on_heat
                self.valve_at = now
                self.reason = "valve settling"
            elif hp and now - self.valve_at < self.p["valve_settle"]:
                self.reason = "valve settling"
            else:
                self.mode = want
                self.started = now
                self.reason = want.lower()
        else:
            if not held:
                self.reason = self.mode.lower()
        if hp and self.valve is not None:
            out["OB"] = int(self.valve)
        if self.mode == "HEAT":
            if not hp:
                out["W1"] = 1
                out["G"] = int(fan_on_heat)
                if stages and now - self.started >= self.p["stage_delay"]:
                    out["W2"] = 1
            else:
                out["Y1"] = out["G"] = 1
                if aux and now - self.started >= self.p["aux_delay"] and temp < limits[0] - self.p["aux_delta"]:
                    out["AUX"] = 1
        elif self.mode == "COOL":
            out["Y1"] = out["G"] = 1
            if stages and not hp and now - self.started >= self.p["stage_delay"]:
                out["Y2"] = 1
        return out
