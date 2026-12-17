"""Pure control and schedule functions. Temperatures are Fahrenheit."""
def window(value):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError("window must have two limits")
    lo, hi = float(value[0]), float(value[1])
    if not (45 <= lo < hi <= 90 and hi - lo >= 2):
        raise ValueError("limits must be 45–90 F and at least 2 F apart")
    return [lo, hi]


def schedule(value):
    # Seven days, Monday first. Each entry is [minute of day, lower, upper].
    if not isinstance(value, list) or len(value) != 7:
        raise ValueError("seven days required")
    result = []
    for day in value:
        if not isinstance(day, list) or not 1 <= len(day) <= 8:
            raise ValueError("one to eight periods per day")
        clean = []
        last = -1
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
    if temp < limits[0]:
        return "HEAT"
    if temp > limits[1]:
        return "COOL"
    return "IDLE"


class Controller:
    """Time is monotonic seconds since boot. All output names are logical."""
    def __init__(self, equipment):
        if equipment not in ("conventional", "heat_pump"):
            raise ValueError("unknown equipment")
        self.equipment = equipment
        self.mode = "IDLE"
        self.last_mode = "IDLE"
        self.off_at = 0
        self.stopped = -300
        self.started = 0
        self.valve = None
        self.valve_at = 0
        self.reason = "startup lockout"

    def step(self, now, temp, limits, valve_on_heat=False, aux=False, stages=False):
        valid = temp is not None and 35 <= temp <= 110
        want = demand(temp, limits) if valid else "IDLE"
        out = dict(W1=0, W2=0, Y1=0, Y2=0, G=0, OB=0, AUX=0)
        if self.mode != "IDLE" and want != self.mode:
            self.stopped = now
            if self.mode == "COOL" or self.equipment == "heat_pump":
                self.off_at = now
            self.last_mode = self.mode
            self.mode = "IDLE"
        if want == "IDLE":
            self.reason = "in range" if valid else "sensor fault"
        elif self.mode == "IDLE":
            compressor = want == "COOL" or self.equipment == "heat_pump"
            if compressor and now - self.off_at < 300:
                self.reason = "compressor lockout"
            elif self.last_mode not in ("IDLE", want) and now - self.stopped < 300:
                self.reason = "changeover delay"
            elif self.equipment == "heat_pump" and self.valve != (valve_on_heat if want == "HEAT" else not valve_on_heat):
                self.valve = valve_on_heat if want == "HEAT" else not valve_on_heat
                self.valve_at = now
                self.reason = "valve settling"
            elif self.equipment == "heat_pump" and now - self.valve_at < 5:
                self.reason = "valve settling"
            else:
                self.mode = want
                self.started = now
                self.reason = want.lower()
        if self.equipment == "heat_pump" and self.valve is not None:
            out["OB"] = int(self.valve)
        if self.mode == "HEAT":
            if self.equipment == "conventional":
                out["W1"] = 1
                if stages and now - self.started >= 600:
                    out["W2"] = 1
            else:
                out["Y1"] = out["G"] = 1
                if aux and now - self.started >= 900 and temp < limits[0] - 3:
                    out["AUX"] = 1
        elif self.mode == "COOL":
            out["Y1"] = out["G"] = 1
            if stages and self.equipment == "conventional" and now - self.started >= 600:
                out["Y2"] = 1
        return out

