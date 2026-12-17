"""Local safety state. The physical interlock must also interrupt HVAC R in hardware."""
import time
from core import Controller
from policy import DEFAULTS, validate
from filtering import TemperatureFilter
from events import Events
from store import load, save
from timezone import epoch


class Runtime:
    def __init__(self, cfg, enable_pin, clock):
        self.cfg = cfg
        self.pin = enable_pin
        self.clock = clock
        try:
            self.policy = validate(load("policy.json"))
        except OSError:
            self.policy = dict(DEFAULTS)
        self.events = Events()
        self.enabled = False
        self.freeze = False
        self.last_sample = None
        self.filter = TemperatureFilter(self.policy["offset"], self.policy["filter_seconds"])
        self.controller = Controller(cfg["equipment"], self.policy)
        self.status = {"action": "IDLE", "reason": "starting", "temperature": None,
                       "humidity": None, "enabled": False, "armed": cfg.get("armed") is True}
        self.base = time.ticks_ms()
        self.elapsed_ms = 0

    def seconds(self):
        now = time.ticks_ms()
        self.elapsed_ms += max(0, time.ticks_diff(now, self.base))
        self.base = now
        return self.elapsed_ms // 1000

    def switch_off(self):
        return self.pin.value() == 0

    def policy_update(self, obj):
        if not self.switch_off():
            raise ValueError("Turn the physical enable switch OFF first")
        clean = validate(obj)
        save("policy.json", clean)
        self.policy = clean
        self.filter = TemperatureFilter(clean["offset"], clean["filter_seconds"])
        self.controller = Controller(self.cfg["equipment"], clean)
        self.freeze = False

    def step(self, raw, humidity, limits):
        now = self.seconds()
        if self.last_sample is not None and now - self.last_sample > 10:
            self.filter.reset()
        self.last_sample = now if raw is not None else None
        enabled = self.cfg.get("armed") is True and not self.switch_off()
        if enabled != self.enabled:
            self.enabled = enabled
            # Restart all protection timers on enable or inhibit.
            self.controller = Controller(self.cfg["equipment"], self.policy)
            self.controller.off_at = now
        temp = self.filter.update(raw, now)
        if temp is None:
            self.freeze = False
        elif self.policy["freeze_enabled"]:
            measured = raw + self.policy["offset"]
            if measured <= self.policy["freeze_temp"]:
                self.freeze = True
            elif measured >= self.policy["freeze_temp"] + 3:
                self.freeze = False
        else:
            self.freeze = False
        out = self.controller.step(now, temp, limits,
                    self.cfg.get("valve_on_heat", False), self.cfg.get("electric_aux", False),
                    self.cfg.get("second_stage", False), self.cfg.get("fan_on_heat", False),
                    self.freeze)
        reason = self.controller.reason
        if temp is None:
            reason = "sensor fault / recovering"
        elif self.freeze:
            reason = "freeze protection · " + reason
        action = self.controller.mode
        self.status.update({"temperature": round(temp, 1) if temp is not None else None,
                            "raw_temperature": round(raw + self.policy["offset"], 1) if raw is not None else None,
                            "humidity": round(humidity, 1) if humidity is not None else None,
                            "action": action if enabled else "INHIBITED", "requested": action,
                            "reason": reason, "enabled": enabled, "switch_off": self.switch_off(),
                            "freeze": self.freeze, "window": limits})
        # Only record meaningful transitions. Never write flash every control tick.
        event = ("sensor fault" if temp is None else "freeze protection" if self.freeze else
                 "inhibited" if not enabled else reason)
        try:
            utc = self.clock.seconds(time.ticks_ms())
            if utc is not None:
                utc -= epoch(1970, 1, 1, 0)  # browser timestamps use Unix epoch
            self.events.observe(event, now, utc)
        except OSError:
            pass
        if not enabled or temp is None:
            return dict(W1=0, W2=0, Y1=0, Y2=0, G=0, OB=0, AUX=0)
        return out

    def sensor_current(self):
        return self.filter.current(self.seconds())

    def details(self):
        return {"policy": self.policy, "events": self.events.recent(),
                "switch_off": self.switch_off(), "armed": self.cfg.get("armed") is True,
                "equipment": self.cfg["equipment"], "valve_on_heat": self.cfg.get("valve_on_heat", False),
                "electric_aux": self.cfg.get("electric_aux", False),
                "second_stage": self.cfg.get("second_stage", False)}
