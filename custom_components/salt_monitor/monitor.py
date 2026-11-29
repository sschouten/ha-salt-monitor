"""Core logic: tracks the salt level, detects refills and forecasts the next one."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from datetime import date, datetime, timedelta
import logging
from statistics import median
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import (
    Event,
    EventStateChangedData,
    EventStateReportedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_state_report_event,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_EMPTY_LEVEL,
    CONF_HEALTH_GRACE,
    CONF_HISTORY_DAYS,
    CONF_LEVEL_ENTITY,
    CONF_MIN_DAYS,
    CONF_NOTIFY_ACTION,
    CONF_NOTIFY_ACTION_2,
    CONF_NOTIFY_EMPTY,
    CONF_NOTIFY_FORECAST,
    CONF_NOTIFY_HEALTH,
    CONF_NOTIFY_LOW,
    CONF_NOTIFY_REFILL,
    CONF_NOTIFY_TARGET,
    CONF_NOTIFY_TARGET_2,
    CONF_REFILL_CONFIRM,
    CONF_REFILL_JUMP,
    CONF_REMIND_DAYS,
    CONF_SMOOTHING,
    CONF_WARN_DAYS,
    DEFAULT_LOW_THRESHOLD,
    DEFAULTS,
    DETAIL_CONFIRMING,
    DETAIL_INVALID,
    DOMAIN,
    EVENT_ALERT,
    FORECAST_AVAILABLE,
    FORECAST_CONFIRMING,
    FORECAST_WAITING,
    HYSTERESIS,
    MAX_REFILLS_KEPT,
    REFILL_KEEP,
    STATUS_FAULT,
    STATUS_GOOD,
    STATUS_INITIALIZING,
    STATUS_LOW,
    STORAGE_VERSION,
    TICK_MINUTES,
)
from .forecast import DAY, Forecast, compute

_LOGGER = logging.getLogger(__name__)

MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "low": "🧂⚠️ Salt is running low: {level:.0f}% left (threshold {threshold:.0f}%).{eta}",
        "low_eta": "\nEmpty in about {days:.0f} days at the current usage.",
        "reminder": "🧂⏰ Salt is still low: {level:.0f}% for {days:.0f} days now. Time to refill.",
        "empty": "🧂🚨 The salt tank is (almost) empty: {level:.0f}%. Refill it now, the softener stops softening without salt.",
        "forecast": "🧂📅 Salt will be low in about {days:.0f} days (around {date}). Now {level:.0f}%, usage {rate:.1f}% per day.",
        "refill": "🧂✅ Salt refilled: from {before:.0f}% to {after:.0f}%.{interval}",
        "refill_interval": "\nThe previous fill lasted {days:.0f} days.",
        "health_bad": "📡⚠️ Salt level sensor ({entity}) has been unreachable for {minutes} minutes. The salt level is not being monitored.",
        "health_ok": "✅ Salt level sensor is reachable again.",
        "test": "🧂 Test notification from {name}.",
    },
    "nl": {
        "low": "🧂⚠️ Het zout raakt op: nog {level:.0f}% (drempel {threshold:.0f}%).{eta}",
        "low_eta": "\nBij dit verbruik leeg over ongeveer {days:.0f} dagen.",
        "reminder": "🧂⏰ Het zout is nog steeds bijna op: al {days:.0f} dagen {level:.0f}%. Tijd om bij te vullen.",
        "empty": "🧂🚨 De zoutbak is (bijna) leeg: {level:.0f}%. Vul nu bij, zonder zout onthardt de ontharder niet meer.",
        "forecast": "🧂📅 Over ongeveer {days:.0f} dagen is het zout bijna op (rond {date}). Nu {level:.0f}%, verbruik {rate:.1f}% per dag.",
        "refill": "🧂✅ Zout bijgevuld: van {before:.0f}% naar {after:.0f}%.{interval}",
        "refill_interval": "\nDe vorige vulling ging {days:.0f} dagen mee.",
        "health_bad": "📡⚠️ Zoutniveausensor ({entity}) is al {minutes} minuten niet bereikbaar. Het zoutniveau wordt niet bewaakt.",
        "health_ok": "✅ Zoutniveausensor is weer bereikbaar.",
        "test": "🧂 Testmelding van {name}.",
    },
}


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _dt(value: str | None) -> datetime | None:
    return dt_util.parse_datetime(value) if value else None


class SaltMonitor:
    """Tracks one salt level sensor."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self._listeners: list[Callable[[], None]] = []
        self._unsubs: list[Callable[[], None]] = []

        # Live values
        self._raw: deque[float] = deque(maxlen=max(1, int(self._num(CONF_SMOOTHING))))
        self.source_ok: bool = False
        self.bad_since: datetime | None = None
        self.refill_pending: bool = False
        self.candidate: dict[str, Any] | None = None
        self._last_reading: datetime | None = None
        self._computed: Forecast = Forecast(status=FORECAST_WAITING)

        # Persisted values
        self.level: float | None = None
        self.threshold: float = DEFAULT_LOW_THRESHOLD
        self.samples: list[list[float]] = []
        self.refills: list[dict[str, Any]] = []
        self.previous_rate: float | None = None
        self.low_notified: bool = False
        self.low_notified_at: datetime | None = None
        self.low_since: datetime | None = None
        self.empty_notified: bool = False
        self.forecast_notified: bool = False
        self.health_notified: bool = False

    # ------------------------------------------------------------------ config
    def opt(self, key: str) -> Any:
        return {**DEFAULTS, **self.entry.data, **self.entry.options}.get(key)

    def _num(self, key: str) -> float:
        return float(self.opt(key))

    @property
    def level_entity(self) -> str:
        return self.entry.data[CONF_LEVEL_ENTITY]

    @property
    def language(self) -> str:
        return "nl" if (self.hass.config.language or "").startswith("nl") else "en"

    # ------------------------------------------------------------- listeners
    @callback
    def async_add_listener(self, update: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(update)

        @callback
        def remove() -> None:
            self._listeners.remove(update)

        return remove

    @callback
    def _notify_listeners(self) -> None:
        for update in list(self._listeners):
            update()

    # ------------------------------------------------------------- lifecycle
    async def async_start(self) -> None:
        stored = await self._store.async_load() or {}
        self.level = stored.get("level")
        self.threshold = float(stored.get("threshold", DEFAULT_LOW_THRESHOLD))
        self.samples = stored.get("samples", [])
        self.refills = stored.get("refills", [])
        self.previous_rate = stored.get("previous_rate")
        self.low_notified = bool(stored.get("low_notified", False))
        self.low_notified_at = _dt(stored.get("low_notified_at"))
        self.low_since = _dt(stored.get("low_since"))
        self.candidate = stored.get("candidate")
        self.empty_notified = bool(stored.get("empty_notified", False))
        self.forecast_notified = bool(stored.get("forecast_notified", False))
        self.health_notified = bool(stored.get("health_notified", False))
        self.bad_since = _dt(stored.get("bad_since"))

        now = dt_util.utcnow()
        self._process_state(self.hass.states.get(self.level_entity), now)

        self._unsubs.append(
            async_track_state_change_event(
                self.hass, [self.level_entity], self._handle_source_event
            )
        )
        # Unchanged values are readings too: a tank refilled to 100 % keeps
        # reporting 100 and still has to confirm the refill.
        self._unsubs.append(
            async_track_state_report_event(
                self.hass, [self.level_entity], self._handle_source_report
            )
        )
        self._unsubs.append(
            async_track_time_interval(
                self.hass, self._handle_tick, timedelta(minutes=TICK_MINUTES)
            )
        )

    async def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        await self._store.async_save(self._data())

    def _data(self) -> dict[str, Any]:
        return {
            "level": self.level,
            "threshold": self.threshold,
            "samples": self.samples,
            "refills": self.refills[-MAX_REFILLS_KEPT:],
            "previous_rate": self.previous_rate,
            "low_notified": self.low_notified,
            "low_notified_at": _iso(self.low_notified_at),
            "low_since": _iso(self.low_since),
            "candidate": self.candidate,
            "empty_notified": self.empty_notified,
            "forecast_notified": self.forecast_notified,
            "health_notified": self.health_notified,
            "bad_since": _iso(self.bad_since),
        }

    @callback
    def _schedule_save(self) -> None:
        self._store.async_delay_save(self._data, 5)

    # ------------------------------------------------------------ source data
    @callback
    def _handle_source_event(self, event: Event[EventStateChangedData]) -> None:
        self._process_state(event.data["new_state"], dt_util.utcnow())
        self._notify_listeners()

    @callback
    def _handle_source_report(self, event: Event[EventStateReportedData]) -> None:
        self._process_state(self.hass.states.get(self.level_entity), dt_util.utcnow())
        self._notify_listeners()

    @callback
    def _process_state(self, state: State | None, now: datetime) -> None:
        value = self._parse(state)
        if value is None:
            if self.source_ok or self.bad_since is None:
                self.bad_since = now
            self.source_ok = False
            self._evaluate(now)
            return

        self.source_ok = True
        self.bad_since = None
        self._last_reading = now
        self._raw.append(value)
        stable = median(self._raw)

        if not self._check_refill(now, stable, value):
            self.level = stable
            if self.candidate is None:
                # A possible refill stays out of the trend until it is confirmed.
                self._add_sample(now)
        self._evaluate(now)

    @staticmethod
    def _parse(state: State | None) -> float | None:
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN, ""):
            return None
        try:
            value = float(state.state)
        except (TypeError, ValueError):
            return None
        if value != value:  # NaN
            return None
        return min(100.0, max(0.0, value))

    def _reference(self) -> float | None:
        """Level before a possible refill: the lowest sample of the last day.

        Using the lowest value means a refill done in several small steps
        still adds up to a detectable rise.
        """
        if not self.samples:
            return None
        cutoff = self.samples[-1][0] - DAY
        return min(s[1] for s in self.samples if s[0] >= cutoff)

    def _check_refill(self, now: datetime, stable: float, latest: float) -> bool:
        """Detect a refill; return True when one was registered just now."""
        jump = self._num(CONF_REFILL_JUMP)
        confirm = timedelta(minutes=self._num(CONF_REFILL_CONFIRM))
        settled = len(self._raw) >= min(self._raw.maxlen or 1, 3)

        if self.candidate is not None:
            before = float(self.candidate["before"])
            since = _dt(self.candidate["since"]) or now
            if stable - before < jump * REFILL_KEEP:
                # Fell back: an open lid or a shifted salt surface, not a refill.
                self.candidate = None
                self.refill_pending = False
                self._schedule_save()
                return False
            if now - since >= confirm:
                self.candidate = None
                self.refill_pending = False
                self._register_refill(now, before=before, after=stable, manual=False)
                return True
            self.refill_pending = True
            return False

        reference = self._reference()
        if reference is None:
            self.refill_pending = False
            return False
        if stable - reference >= jump and settled:
            if confirm <= timedelta(0):
                self.refill_pending = False
                self._register_refill(now, before=reference, after=stable, manual=False)
                return True
            self.candidate = {"since": now.isoformat(), "before": reference}
            self.refill_pending = True
            self._schedule_save()
            return False
        self.refill_pending = latest - reference >= jump
        return False

    def _add_sample(self, now: datetime) -> None:
        if self.level is None:
            return
        ts = now.timestamp()
        if self.samples and int(self.samples[-1][0] // 3600) == int(ts // 3600):
            return
        self.samples.append([ts, round(self.level, 2)])
        cutoff = ts - self._num(CONF_HISTORY_DAYS) * DAY
        self.samples = [s for s in self.samples if s[0] >= cutoff]
        self._schedule_save()

    # ---------------------------------------------------------------- refills
    def _register_refill(self, now: datetime, before: float, after: float, manual: bool) -> None:
        cycle_rate = self._computed.measured_rate
        if cycle_rate:
            # Learn from the finished cycle; older cycles keep half the weight.
            learned = cycle_rate if self.previous_rate is None else (
                0.5 * self.previous_rate + 0.5 * cycle_rate
            )
            self.previous_rate = round(learned, 4)
        previous = self.last_refill
        lasted = (now - previous).total_seconds() / DAY if previous else None

        self.refills.append(
            {
                "time": now.isoformat(),
                "before": round(before, 1),
                "after": round(after, 1),
                "added": round(after - before, 1),
                "lasted_days": round(lasted, 1) if lasted is not None else None,
                "manual": manual,
            }
        )
        self.refills = self.refills[-MAX_REFILLS_KEPT:]
        self.level = after
        self.candidate = None
        self.refill_pending = False
        self.samples = [[now.timestamp(), round(after, 2)]]
        self.low_notified = False
        self.low_notified_at = None
        self.low_since = None
        self.empty_notified = False
        self.forecast_notified = False
        self._schedule_save()

        self._fire("refill", before=round(before, 1), after=round(after, 1), manual=manual)
        if self.opt(CONF_NOTIFY_REFILL):
            interval = self._msg("refill_interval", days=lasted) if lasted and lasted >= 1 else ""
            self._send(self._msg("refill", before=before, after=after, interval=interval))

    @property
    def last_refill(self) -> datetime | None:
        return _dt(self.refills[-1]["time"]) if self.refills else None

    @property
    def days_since_refill(self) -> float | None:
        last = self.last_refill
        if last is None:
            return None
        return (dt_util.utcnow() - last).total_seconds() / DAY

    @property
    def average_refill_interval(self) -> float | None:
        values = [r["lasted_days"] for r in self.refills if r.get("lasted_days")]
        return sum(values) / len(values) if values else None

    # ---------------------------------------------------------------- derived
    def faulted(self, now: datetime | None = None) -> bool:
        """Source has been invalid for longer than the grace period."""
        if self.source_ok or self.bad_since is None:
            return False
        now = now or dt_util.utcnow()
        return now - self.bad_since >= timedelta(minutes=self._num(CONF_HEALTH_GRACE))

    @property
    def current_level(self) -> float | None:
        return None if self.faulted() else self.level

    @property
    def low(self) -> bool:
        level = self.current_level
        return level is not None and level <= self.threshold

    @property
    def status(self) -> str:
        if self.faulted():
            return STATUS_FAULT
        if self.level is None:
            return STATUS_INITIALIZING
        return STATUS_LOW if self.low else STATUS_GOOD

    @property
    def forecast(self) -> Forecast:
        if self.faulted():
            return Forecast(status=FORECAST_WAITING, details=DETAIL_INVALID)
        if self.refill_pending:
            return Forecast(status=FORECAST_CONFIRMING, details=DETAIL_CONFIRMING)
        return self._computed

    @property
    def expected_low_date(self) -> date | None:
        days = self.forecast.days_low
        if days is None:
            return None
        return dt_util.as_local(dt_util.utcnow() + timedelta(days=days)).date()

    # ------------------------------------------------------------- evaluation
    @callback
    def _evaluate(self, now: datetime) -> None:
        self._computed = compute(
            self.samples,
            self.level,
            self.threshold,
            self._num(CONF_MIN_DAYS),
            self.previous_rate,
        )
        self._health_check(now)
        level = self.current_level
        if level is None or self.candidate is not None:
            # No alerts on a level that is missing or still being confirmed.
            return
        fc = self._computed
        empty_level = self._num(CONF_EMPTY_LEVEL)

        if level <= self.threshold:
            remind = self._num(CONF_REMIND_DAYS)
            if not self.low_notified:
                self.low_notified = True
                self.low_notified_at = now
                self.low_since = now
                self._schedule_save()
                self._fire("low", level=round(level, 1), threshold=self.threshold)
                if self.opt(CONF_NOTIFY_LOW):
                    eta = self._msg("low_eta", days=fc.days_empty) if fc.days_empty else ""
                    self._send(
                        self._msg("low", level=level, threshold=self.threshold, eta=eta)
                    )
            elif (
                remind > 0
                and self.low_notified_at is not None
                and now - self.low_notified_at >= timedelta(days=remind)
            ):
                low_since = self.low_since or self.low_notified_at
                self.low_notified_at = now
                self._schedule_save()
                self._fire("low_reminder", level=round(level, 1))
                if self.opt(CONF_NOTIFY_LOW):
                    self._send(
                        self._msg(
                            "reminder",
                            level=level,
                            days=(now - low_since).total_seconds() / DAY,
                        )
                    )
        elif self.low_notified and level > self.threshold + HYSTERESIS:
            self.low_notified = False
            self.low_notified_at = None
            self.low_since = None
            self._schedule_save()

        if level <= empty_level:
            if not self.empty_notified:
                self.empty_notified = True
                self._schedule_save()
                self._fire("empty", level=round(level, 1))
                if self.opt(CONF_NOTIFY_EMPTY):
                    self._send(self._msg("empty", level=level))
        elif self.empty_notified and level > empty_level + HYSTERESIS:
            self.empty_notified = False
            self._schedule_save()

        if (
            not self.forecast_notified
            and not self.refill_pending
            and fc.status == FORECAST_AVAILABLE
            and fc.days_low is not None
            and fc.days_low <= self._num(CONF_WARN_DAYS)
        ):
            self.forecast_notified = True
            self._schedule_save()
            self._fire("forecast", days=round(fc.days_low, 1), level=round(level, 1))
            if self.opt(CONF_NOTIFY_FORECAST):
                when = self.expected_low_date
                self._send(
                    self._msg(
                        "forecast",
                        days=fc.days_low,
                        date=when.strftime("%d-%m") if when else "?",
                        level=level,
                        rate=fc.rate or 0,
                    )
                )

    def _health_check(self, now: datetime) -> None:
        if self.faulted(now) and not self.health_notified:
            self.health_notified = True
            self._schedule_save()
            self._fire("sensor_unavailable")
            if self.opt(CONF_NOTIFY_HEALTH):
                self._send(
                    self._msg(
                        "health_bad",
                        entity=self.level_entity,
                        minutes=int(self._num(CONF_HEALTH_GRACE)),
                    )
                )
        elif self.source_ok and self.health_notified:
            self.health_notified = False
            self._schedule_save()
            self._fire("sensor_recovered")
            if self.opt(CONF_NOTIFY_HEALTH):
                self._send(self._msg("health_ok"))

    @callback
    def _handle_tick(self, now: datetime) -> None:
        now = dt_util.utcnow()
        quiet = self._last_reading is None or now - self._last_reading >= timedelta(
            minutes=TICK_MINUTES
        )
        if quiet or not self.source_ok:
            # Sources that stay silent while unchanged still count as a held reading.
            self._process_state(self.hass.states.get(self.level_entity), now)
        else:
            self._evaluate(now)
        self._notify_listeners()

    # ---------------------------------------------------------- notifications
    def _msg(self, key: str, **data: Any) -> str:
        return MESSAGES[self.language][key].format(**data)

    def _fire(self, kind: str, **data: Any) -> None:
        self.hass.bus.async_fire(
            EVENT_ALERT, {"type": kind, "entry_id": self.entry.entry_id, **data}
        )

    def _send(self, message: str) -> None:
        self.hass.async_create_task(self._async_send(message))

    async def _async_send(self, message: str) -> None:
        for action_key, target_key in (
            (CONF_NOTIFY_ACTION, CONF_NOTIFY_TARGET),
            (CONF_NOTIFY_ACTION_2, CONF_NOTIFY_TARGET_2),
        ):
            action = (self.opt(action_key) or "").strip()
            target = (self.opt(target_key) or "").strip()
            if not action or "." not in action:
                continue
            domain, service = action.split(".", 1)
            data: dict[str, Any] = {"message": message}
            service_target: dict[str, Any] | None = None
            if domain == "notify":
                data["title"] = self.entry.title
            if target:
                if action == "notify.send_message":
                    service_target = {"entity_id": target}
                else:
                    data["target"] = target
            try:
                await self.hass.services.async_call(
                    domain, service, data, target=service_target, blocking=False
                )
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Sending notification via %s failed", action)

    # ----------------------------------------------------------------- actions
    async def async_send_test(self) -> None:
        await self._async_send(self._msg("test", name=self.entry.title))

    async def async_mark_refilled(self) -> None:
        """Manual refill, for top-ups too small to be detected automatically."""
        if self.level is None:
            return
        before = self._reference()
        self._register_refill(
            dt_util.utcnow(),
            before=self.level if before is None else before,
            after=self.level,
            manual=True,
        )
        self._evaluate(dt_util.utcnow())
        self._notify_listeners()

    async def async_reset_forecast(self) -> None:
        """Forget the learned usage and start learning again."""
        self.previous_rate = None
        self.samples = []
        self.forecast_notified = False
        self._add_sample(dt_util.utcnow())
        self._evaluate(dt_util.utcnow())
        self._schedule_save()
        self._notify_listeners()

    async def async_set_threshold(self, value: float) -> None:
        self.threshold = float(value)
        self._evaluate(dt_util.utcnow())
        self._schedule_save()
        self._notify_listeners()
