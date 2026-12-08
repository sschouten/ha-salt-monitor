"""Core logic: tracks the salt level, detects refills and forecasts the next one."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from datetime import date, datetime, timedelta
import logging
import re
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
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    AWAY_STATES,
    CONF_AUTO_PRESENCE,
    CONF_BAG_KG,
    CONF_BAG_PRICE,
    CONF_BRIDGE_LITERS,
    CONF_CAPACITY_KG,
    CONF_CAPACITY_LEARNED,
    CONF_DROP_COUNT,
    CONF_DROP_HOLD,
    CONF_DROP_JUMP,
    CONF_EMPTY_LEVEL,
    CONF_HEALTH_GRACE,
    CONF_HISTORY_DAYS,
    CONF_LEVEL_ENTITY,
    CONF_MIN_DAYS,
    CONF_NOTIFY_EVENTS,
    CONF_NOTIFY_TARGETS,
    CONF_PRESENCE_ENTITY,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_REFILL_CONFIRM,
    CONF_REFILL_JUMP,
    CONF_REMIND_DAYS,
    CONF_SMOOTHING,
    CONF_TODO_ENTITY,
    CONF_TODO_ITEM,
    CONF_WARN_DAYS,
    CONF_WATER_ENTITY,
    DEFAULT_LOW_THRESHOLD,
    DEFAULTS,
    DETAIL_CONFIRMING,
    DETAIL_INCONSISTENT,
    DETAIL_INSUFFICIENT,
    DETAIL_INVALID,
    DETAIL_LEARNING,
    DETAIL_LOW,
    DETAIL_MEASURED,
    DETAIL_PAUSED,
    DETAIL_PREVIOUS,
    DETAIL_UNSTABLE,
    DETAIL_WAITING,
    DOMAIN,
    DROP_STEP,
    DROP_WINDOW_DAYS,
    EVENT_ALERT,
    EVENT_MOBILE_ACTION,
    FORECAST_AVAILABLE,
    FORECAST_CONFIRMING,
    FORECAST_PAUSED,
    FORECAST_WAITING,
    HOME_ZONE,
    HYSTERESIS,
    JUMP_BAND,
    JUMP_WINDOW_HOURS,
    MAX_PENDING,
    MAX_REFILLS_KEPT,
    MIN_CYCLE_LITERS,
    MIN_LEARN_POINTS,
    MOBILE_ACTION_PREFIX,
    REFILL_KEEP,
    STABLE_BAND,
    STABLE_MINUTES,
    STABLE_READINGS,
    STATUS_BRIDGE,
    STATUS_FAULT,
    STATUS_GOOD,
    STATUS_INITIALIZING,
    STATUS_LOW,
    STATUS_UNSTABLE,
    STORAGE_VERSION,
    SUMMARY_HOUR,
    TICK_MINUTES,
    VACATION_HOURS,
)
from .forecast import DAY, Forecast, Trend, compute, trend
from .history import async_load_history, replay

_LOGGER = logging.getLogger(__name__)

MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "low": "🧂⚠️ Salt is running low: {level:.0f}% left (threshold {threshold:.0f}%).{eta}{bags}",
        "low_eta": "\nEmpty in about {days:.0f} days at the current usage.",
        "bags": "\nRoom for {bags} bag(s) of {bag:g} kg.",
        "reminder": "🧂⏰ Salt is still low: {level:.0f}% for {days:.0f} days now. Time to refill.",
        "empty": "🧂🚨 The salt tank is (almost) empty: {level:.0f}%. Refill it now, the softener stops softening without salt.",
        "forecast": "🧂📅 Salt will be low in about {days:.0f} days (around {date}). Now {level:.0f}%, usage {rate:.1f}% per day.{bags}",
        "refill": "🧂✅ Salt refilled: from {before:.0f}% to {after:.0f}%.{kg}{interval}",
        "refill_kg": " That is about {kg:.0f} kg.",
        "refill_interval": "\nThe previous fill lasted {days:.0f} days.",
        "bridge": "🧂🧱 Possible salt bridge: {liters:.0f} L of water used while the salt level stayed at {level:.0f}%. Check whether the salt has caked together or whether the softener still regenerates.",
        "health_bad": "📡⚠️ Salt level sensor ({entity}) has been unreachable for {minutes} minutes. The salt level is not being monitored.",
        "health_ok": "✅ Salt level sensor is reachable again.",
        "unstable": "🧂📡 The salt level dropped suddenly {count}× in the last {days} days, most recently from {before:.0f}% to {after:.0f}%. That is too fast for normal use: check the sensor and the salt (a collapsed salt bridge looks like this too). Alerts about the level wait until it has been steady for {hours:g} hours.",
        "summary": "🧂📊 Salt in {month}: {used:.0f}% used{used_kg}, {refills} refill(s). Now {level:.0f}%.{forecast}",
        "summary_kg": " (about {kg:.0f} kg)",
        "summary_forecast": " Refill in about {days:.0f} days.",
        "test": "🧂 Test notification from {name}.",
        "action_refilled": "Refilled",
        "todo_item": "Buy softener salt",
        "detail_measured": "Based on {days} days of data",
        "detail_previous_cycle": "Based on the previous refill cycle",
        "detail_learning": "{days} of {needed} days collected",
        "detail_insufficient": "Not enough salt usage yet",
        "detail_inconsistent": "Readings are too inconsistent",
        "detail_low": "Low threshold reached",
        "detail_confirming": "Checking a possible refill",
        "detail_waiting": "Waiting for the first reading",
        "detail_invalid": "Waiting for valid readings",
        "detail_paused": "Paused while nobody is home",
        "detail_unstable": "Level dropped suddenly; waiting until it is steady",
    },
    "nl": {
        "low": "🧂⚠️ Het zout raakt op: nog {level:.0f}% (drempel {threshold:.0f}%).{eta}{bags}",
        "low_eta": "\nBij dit verbruik leeg over ongeveer {days:.0f} dagen.",
        "bags": "\nEr passen {bags} zak(ken) van {bag:g} kg in.",
        "reminder": "🧂⏰ Het zout is nog steeds bijna op: al {days:.0f} dagen {level:.0f}%. Tijd om bij te vullen.",
        "empty": "🧂🚨 De zoutbak is (bijna) leeg: {level:.0f}%. Vul nu bij, zonder zout onthardt de ontharder niet meer.",
        "forecast": "🧂📅 Over ongeveer {days:.0f} dagen is het zout bijna op (rond {date}). Nu {level:.0f}%, verbruik {rate:.1f}% per dag.{bags}",
        "refill": "🧂✅ Zout bijgevuld: van {before:.0f}% naar {after:.0f}%.{kg}{interval}",
        "refill_kg": " Dat is ongeveer {kg:.0f} kg.",
        "refill_interval": "\nDe vorige vulling ging {days:.0f} dagen mee.",
        "bridge": "🧂🧱 Mogelijk een zoutbrug: {liters:.0f} L water verbruikt terwijl het zoutniveau op {level:.0f}% bleef staan. Controleer of het zout is samengeklonterd en of de ontharder nog regenereert.",
        "health_bad": "📡⚠️ Zoutniveausensor ({entity}) is al {minutes} minuten niet bereikbaar. Het zoutniveau wordt niet bewaakt.",
        "health_ok": "✅ Zoutniveausensor is weer bereikbaar.",
        "unstable": "🧂📡 Het zoutniveau zakte de afgelopen {days} dagen {count}× plotseling, het laatst van {before:.0f}% naar {after:.0f}%. Dat is te snel voor normaal verbruik: controleer de sensor en het zout (een ingezakte zoutbrug ziet er ook zo uit). Meldingen over het niveau wachten tot het {hours:g} uur stabiel is.",
        "summary": "🧂📊 Zout in {month}: {used:.0f}% verbruikt{used_kg}, {refills} keer bijgevuld. Nu {level:.0f}%.{forecast}",
        "summary_kg": " (ongeveer {kg:.0f} kg)",
        "summary_forecast": " Bijvullen over ongeveer {days:.0f} dagen.",
        "test": "🧂 Testmelding van {name}.",
        "action_refilled": "Bijgevuld",
        "todo_item": "Zout kopen voor de waterontharder",
        "detail_measured": "Gebaseerd op {days} dagen data",
        "detail_previous_cycle": "Gebaseerd op de vorige vulling",
        "detail_learning": "{days} van {needed} dagen verzameld",
        "detail_insufficient": "Nog te weinig zoutverbruik",
        "detail_inconsistent": "Metingen zijn te wisselend",
        "detail_low": "Drempel bereikt",
        "detail_confirming": "Mogelijke bijvulling wordt gecontroleerd",
        "detail_waiting": "Wachten op de eerste meting",
        "detail_invalid": "Wachten op geldige metingen",
        "detail_paused": "Gepauzeerd zolang er niemand thuis is",
        "detail_unstable": "Niveau zakte plotseling; wachten tot het stabiel is",
    },
}

MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December"],
    "nl": ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus",
           "september", "oktober", "november", "december"],
}

_SPLIT = re.compile(r"[\s|=>]+")


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _dt(value: str | None) -> datetime | None:
    return dt_util.parse_datetime(value) if value else None


def _number(state: State | None) -> float | None:
    if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN, ""):
        return None
    try:
        value = float(state.state)
    except (TypeError, ValueError):
        return None
    return None if value != value else value  # NaN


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
        self.refill_pending: bool = False
        self._last_reading: datetime | None = None
        self._computed: Forecast = Forecast(status=FORECAST_WAITING)
        self._trend: Trend | None = None
        self._trend_key: tuple[int, float] | None = None
        # Run of steady readings, used to confirm a refill early
        self._run_value: float | None = None
        self._run_start: datetime | None = None
        self._run_count: int = 0
        self.water: float | None = None  # litres

        # Persisted values
        self.level: float | None = None
        self.threshold: float = DEFAULT_LOW_THRESHOLD
        self.warn_days: float = self._num(CONF_WARN_DAYS)
        self.muted: bool = False
        self.history_imported: bool = False
        self.home_seen: bool = False
        self.samples: list[list[float]] = []
        self.refills: list[dict[str, Any]] = []
        self.previous_rate: float | None = None
        self.candidate: dict[str, Any] | None = None
        self.bad_since: datetime | None = None
        self.low_notified: bool = False
        self.low_notified_at: datetime | None = None
        self.low_since: datetime | None = None
        self.empty_notified: bool = False
        self.forecast_notified: bool = False
        self.health_notified: bool = False
        self.todo_added: bool = False
        # A sudden drop: alerts wait until the level has been steady again
        self.unstable: dict[str, Any] | None = None
        self.drops: list[str] = []  # times of recent sudden drops
        self.hour_ref: list[float] | None = None  # [timestamp, level]
        # Notifications held back during quiet hours
        self.pending: list[dict[str, Any]] = []
        # Vacation: the forecast clock stops while nobody is home
        self.away_since: datetime | None = None
        self.paused_total: float = 0.0
        # Salt bridge: water used since the level last dropped
        self.level_ref: float | None = None
        self.water_ref: float | None = None
        self.bridge_notified: bool = False
        self.cycle_level_start: float | None = None
        self.cycle_water_start: float | None = None
        # Monthly summary
        self.month: dict[str, Any] = {}
        self.last_summary: str | None = None

    # ------------------------------------------------------------------ config
    def opt(self, key: str) -> Any:
        return {**DEFAULTS, **self.entry.data, **self.entry.options}.get(key)

    def _num(self, key: str) -> float:
        return float(self.opt(key) or 0)

    def _entity(self, key: str) -> str | None:
        return self.opt(key) or None

    def _wants(self, kind: str) -> bool:
        return kind in (self.opt(CONF_NOTIFY_EVENTS) or [])

    @property
    def level_entity(self) -> str:
        return self.entry.data[CONF_LEVEL_ENTITY]

    @property
    def water_entity(self) -> str | None:
        return self._entity(CONF_WATER_ENTITY)

    @property
    def presence_entity(self) -> str | None:
        return self._entity(CONF_PRESENCE_ENTITY)

    @property
    def capacity_kg(self) -> float:
        return self._num(CONF_CAPACITY_KG)

    @property
    def bag_kg(self) -> float:
        return self._num(CONF_BAG_KG)

    @property
    def bag_price(self) -> float:
        return self._num(CONF_BAG_PRICE)

    @property
    def language(self) -> str:
        return "nl" if (self.hass.config.language or "").startswith("nl") else "en"

    @property
    def mobile_action(self) -> str:
        return f"{MOBILE_ACTION_PREFIX}{self.entry.entry_id}"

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
        self.warn_days = float(stored.get("warn_days", self._num(CONF_WARN_DAYS)))
        self.muted = bool(stored.get("muted", False))
        self.history_imported = bool(stored.get("history_imported", False))
        self.home_seen = bool(stored.get("home_seen", False))
        self.samples = stored.get("samples", [])
        self.refills = stored.get("refills", [])
        self.previous_rate = stored.get("previous_rate")
        self.candidate = stored.get("candidate")
        self.bad_since = _dt(stored.get("bad_since"))
        self.low_notified = bool(stored.get("low_notified", False))
        self.low_notified_at = _dt(stored.get("low_notified_at"))
        self.low_since = _dt(stored.get("low_since"))
        self.empty_notified = bool(stored.get("empty_notified", False))
        self.forecast_notified = bool(stored.get("forecast_notified", False))
        self.health_notified = bool(stored.get("health_notified", False))
        self.todo_added = bool(stored.get("todo_added", False))
        self.unstable = stored.get("unstable")
        self.drops = stored.get("drops") or []
        self.hour_ref = stored.get("hour_ref")
        self.pending = stored.get("pending") or []
        self.away_since = _dt(stored.get("away_since"))
        self.paused_total = float(stored.get("paused_total", 0.0))
        self.level_ref = stored.get("level_ref")
        self.water_ref = stored.get("water_ref")
        self.bridge_notified = bool(stored.get("bridge_notified", False))
        self.cycle_level_start = stored.get("cycle_level_start")
        self.cycle_water_start = stored.get("cycle_water_start")
        self.month = stored.get("month") or {}
        self.last_summary = stored.get("last_summary")

        now = dt_util.utcnow()
        if not self.history_imported:
            await self._async_import_history()
        self._read_water()
        self._update_presence(now)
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
        extra = [e for e in (self.water_entity, self._presence_source()) if e]
        if extra:
            self._unsubs.append(
                async_track_state_change_event(self.hass, extra, self._handle_extra_event)
            )
        self._unsubs.append(
            async_track_time_interval(
                self.hass, self._handle_tick, timedelta(minutes=TICK_MINUTES)
            )
        )
        self._unsubs.append(
            async_track_time_change(
                self.hass, self._handle_summary_time, hour=SUMMARY_HOUR, minute=0, second=0
            )
        )
        self._unsubs.append(
            self.hass.bus.async_listen(EVENT_MOBILE_ACTION, self._handle_mobile_action)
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
            "warn_days": self.warn_days,
            "muted": self.muted,
            "history_imported": self.history_imported,
            "home_seen": self.home_seen,
            "samples": self.samples,
            "refills": self.refills[-MAX_REFILLS_KEPT:],
            "previous_rate": self.previous_rate,
            "candidate": self.candidate,
            "bad_since": _iso(self.bad_since),
            "low_notified": self.low_notified,
            "low_notified_at": _iso(self.low_notified_at),
            "low_since": _iso(self.low_since),
            "empty_notified": self.empty_notified,
            "forecast_notified": self.forecast_notified,
            "health_notified": self.health_notified,
            "todo_added": self.todo_added,
            "unstable": self.unstable,
            "drops": self.drops,
            "hour_ref": self.hour_ref,
            "pending": self.pending,
            "away_since": _iso(self.away_since),
            "paused_total": self.paused_total,
            "level_ref": self.level_ref,
            "water_ref": self.water_ref,
            "bridge_notified": self.bridge_notified,
            "cycle_level_start": self.cycle_level_start,
            "cycle_water_start": self.cycle_water_start,
            "month": self.month,
            "last_summary": self.last_summary,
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
    def _handle_extra_event(self, event: Event[EventStateChangedData]) -> None:
        now = dt_util.utcnow()
        self._read_water()
        self._update_presence(now)
        self._evaluate(now)
        self._notify_listeners()

    @callback
    def _process_state(self, state: State | None, now: datetime) -> None:
        value = _number(state)
        if value is None:
            if self.source_ok or self.bad_since is None:
                self.bad_since = now
            self.source_ok = False
            self._evaluate(now)
            return

        value = min(100.0, max(0.0, value))
        self.source_ok = True
        self.bad_since = None
        self._last_reading = now
        self._raw.append(value)
        stable = median(self._raw)
        if self._run_value is None or abs(value - self._run_value) > STABLE_BAND:
            self._run_value, self._run_start, self._run_count = value, now, 1
        else:
            self._run_count += 1

        if not self._check_refill(now, stable, value):
            self.level = stable
            self._check_jump(now, stable)
            if self.candidate is None and self.unstable is None and not self.on_vacation(now):
                # A possible refill, a sudden drop and a vacation stay out of the trend.
                self._add_sample(now)
        self._track_drop()
        self._track_month(now)
        self._evaluate(now)

    def _active_ts(self, now: datetime) -> float:
        """Clock for the trend: real time minus the time spent on vacation."""
        return now.timestamp() - self.paused_total

    def _reference(self) -> float | None:
        """Level before a possible refill: the latest hourly sample.

        A refill is a rise within the hour. A level that creeps up over many
        hours is the sensor or the brine moving, not somebody pouring salt.
        """
        return self.samples[-1][1] if self.samples else None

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
            # Steady readings mean the lid is back on: no need to wait it out.
            steady = (
                self._run_start is not None
                and self._run_value is not None
                and self._run_count >= STABLE_READINGS
                and self._run_value - before >= jump * REFILL_KEEP
                and now - self._run_start >= timedelta(minutes=STABLE_MINUTES)
            )
            if now - since >= confirm or steady:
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

    def _check_jump(self, now: datetime, stable: float) -> None:
        """Hold the alerts when the level drops faster than salt can be used.

        Salt goes down by a few points per regeneration. A drop of many points
        within the hour is the sensor picking up another echo, a moved sensor
        or a salt bridge that collapsed. The level is shown as it is measured,
        but it only counts again after it has been steady for a while.
        """
        ts = now.timestamp()
        if self.unstable is not None:
            before = float(self.unstable["before"])
            anchor = float(self.unstable["anchor"])
            if abs(stable - before) <= JUMP_BAND:
                # Back where it was: nothing happened to the salt.
                self._settle(now, keep_trend=True)
            elif abs(stable - anchor) > JUMP_BAND:
                self.unstable["anchor"] = stable
                self.unstable["anchor_since"] = now.isoformat()
                self._schedule_save()
            elif now - (_dt(self.unstable["anchor_since"]) or now) >= timedelta(
                hours=self._num(CONF_DROP_HOLD)
            ):
                self._settle(now, keep_trend=False)
            return

        jump = self._num(CONF_DROP_JUMP)
        ref = self.hour_ref
        settled = len(self._raw) >= min(self._raw.maxlen or 1, 3)
        if (
            jump > 0
            and ref is not None
            and settled
            and self.candidate is None
            and ts - ref[0] <= JUMP_WINDOW_HOURS * 3600
            and ref[1] - stable >= jump
        ):
            self.unstable = {
                "since": now.isoformat(),
                "before": ref[1],
                "anchor": stable,
                "anchor_since": now.isoformat(),
            }
            self._schedule_save()
            self._fire("sensor_unstable", before=round(ref[1], 1), after=round(stable, 1))
            # Once can be a glitch; a notification follows when it keeps happening.
            cutoff = now - timedelta(days=DROP_WINDOW_DAYS)
            self.drops = [t for t in self.drops if (_dt(t) or now) >= cutoff]
            self.drops.append(now.isoformat())
            if len(self.drops) >= max(1, int(self._num(CONF_DROP_COUNT))):
                count, self.drops = len(self.drops), []
                if self._wants("health"):
                    self._send(
                        self._msg(
                            "unstable",
                            count=count,
                            days=DROP_WINDOW_DAYS,
                            before=ref[1],
                            after=stable,
                            hours=self._num(CONF_DROP_HOLD),
                        ),
                        kind="unstable",
                    )
            return
        if ref is None or int(ref[0] // 3600) != int(ts // 3600):
            self.hour_ref = [ts, stable]

    def _settle(self, now: datetime, keep_trend: bool) -> None:
        """The level is steady again after a sudden drop."""
        self.unstable = None
        self.hour_ref = [now.timestamp(), self.level or 0.0]
        if not keep_trend and self.level is not None:
            # What happened was not usage: the trend starts again from here.
            self.samples = [[self._active_ts(now), round(self.level, 2)]]
            self.level_ref = self.level
            self.water_ref = self.water
            self.cycle_level_start = self.level
            self.cycle_water_start = self.water
            self.forecast_notified = False
        self._schedule_save()
        self._fire("sensor_settled", level=round(self.level or 0.0, 1))

    def _add_sample(self, now: datetime) -> None:
        if self.level is None:
            return
        ts = self._active_ts(now)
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
        added = max(0.0, after - before)

        record: dict[str, Any] = {
            "time": now.isoformat(),
            "before": round(before, 1),
            "after": round(after, 1),
            "added": round(added, 1),
            "lasted_days": round(lasted, 1) if lasted is not None else None,
            "manual": manual,
        }
        if self.capacity_kg > 0:
            record["added_kg"] = round(added / 100 * self.capacity_kg, 1)
        self.refills.append(record)
        self.refills = self.refills[-MAX_REFILLS_KEPT:]

        self._month(now)
        self.month["added"] = round(self.month.get("added", 0.0) + added, 2)
        self.month["refills"] = int(self.month.get("refills", 0)) + 1

        self.level = after
        self.candidate = None
        self.refill_pending = False
        self.unstable = None
        self.hour_ref = [now.timestamp(), after]
        self.samples = [[self._active_ts(now), round(after, 2)]]
        self.low_notified = False
        self.low_notified_at = None
        self.low_since = None
        self.empty_notified = False
        self.forecast_notified = False
        self.todo_added = False
        self.level_ref = after
        self.water_ref = self.water
        self.bridge_notified = False
        self.cycle_level_start = after
        self.cycle_water_start = self.water
        self._schedule_save()

        self._fire("refill", before=round(before, 1), after=round(after, 1), manual=manual)
        if self._wants("refill"):
            kg = self._msg("refill_kg", kg=record["added_kg"]) if record.get("added_kg") else ""
            interval = self._msg("refill_interval", days=lasted) if lasted and lasted >= 1 else ""
            self._send(
                self._msg("refill", before=before, after=after, kg=kg, interval=interval),
                kind="refill",
            )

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

    # ------------------------------------------------------------------ water
    def _read_water(self) -> None:
        entity = self.water_entity
        if not entity:
            self.water = None
            return
        state = self.hass.states.get(entity)
        value = _number(state)
        if value is None:
            return
        unit = (state.attributes.get("unit_of_measurement") or "").lower() if state else ""
        litres = value if unit in ("l", "liter", "litre") else value * 1000.0
        if self.water_ref is not None and litres < self.water_ref:
            # Meter was replaced or reset
            self.water_ref = litres
            self.cycle_water_start = litres
        self.water = litres
        if self.water_ref is None:
            self.water_ref = litres
        if self.cycle_water_start is None:
            self.cycle_water_start = litres
            self.cycle_level_start = self.level

    def _track_drop(self) -> None:
        """Remember when the level last really went down."""
        if self.level is None:
            return
        if self.level_ref is None:
            self.level_ref = self.level
        if self.cycle_level_start is None:
            self.cycle_level_start = self.level
        if self.level <= self.level_ref - DROP_STEP:
            self.level_ref = self.level
            self.water_ref = self.water
            if self.bridge_notified:
                self.bridge_notified = False
            self._schedule_save()

    @property
    def water_since_drop(self) -> float | None:
        if self.water is None or self.water_ref is None:
            return None
        return max(0.0, self.water - self.water_ref)

    @property
    def salt_bridge(self) -> bool:
        limit = self._num(CONF_BRIDGE_LITERS)
        used = self.water_since_drop
        return bool(limit > 0 and used is not None and used >= limit and self.current_level)

    @property
    def usage_per_m3(self) -> float | None:
        """Salt used per m3 of water in this cycle; % or kg when a capacity is set."""
        if (
            self.water is None
            or self.cycle_water_start is None
            or self.cycle_level_start is None
            or self.level is None
        ):
            return None
        litres = self.water - self.cycle_water_start
        if litres < MIN_CYCLE_LITERS:
            return None
        points = max(0.0, self.cycle_level_start - self.level)
        per_m3 = points / (litres / 1000.0)
        return per_m3 / 100 * self.capacity_kg if self.capacity_kg > 0 else per_m3

    # --------------------------------------------------------------- presence
    def _presence_source(self) -> str | None:
        """The chosen presence entity, or the home zone when none is chosen."""
        if self.presence_entity:
            return self.presence_entity
        if self.opt(CONF_AUTO_PRESENCE) and self.hass.states.get(HOME_ZONE) is not None:
            return HOME_ZONE
        return None

    def _is_away(self) -> bool:
        entity = self._presence_source()
        if not entity:
            return False
        state = self.hass.states.get(entity)
        if state is None:
            return False
        away = state.state.lower() in AWAY_STATES
        if entity == HOME_ZONE and not self.presence_entity:
            # The home zone counts people. Without tracked people it always
            # says 0, so only trust it after it has seen somebody home.
            if not away and state.state not in ("unknown", "unavailable"):
                if not self.home_seen:
                    self.home_seen = True
                    self._schedule_save()
            return away and self.home_seen
        return away

    def _update_presence(self, now: datetime) -> None:
        if self._is_away():
            if self.away_since is None:
                self.away_since = now
                self._schedule_save()
            return
        if self.away_since is not None:
            start = self.away_since + timedelta(hours=VACATION_HOURS)
            if now > start:
                self.paused_total += (now - start).total_seconds()
            self.away_since = None
            self._schedule_save()

    def on_vacation(self, now: datetime | None = None) -> bool:
        if self.away_since is None:
            return False
        now = now or dt_util.utcnow()
        return now - self.away_since >= timedelta(hours=VACATION_HOURS)

    # ------------------------------------------------------------- kilograms
    @property
    def remaining_kg(self) -> float | None:
        level = self.current_level
        if self.capacity_kg <= 0 or level is None:
            return None
        return level / 100 * self.capacity_kg

    @property
    def bags_needed(self) -> int | None:
        """Whole bags that fit in the tank right now."""
        level = self.current_level
        if self.capacity_kg <= 0 or self.bag_kg <= 0 or level is None:
            return None
        return int((100 - level) / 100 * self.capacity_kg // self.bag_kg)

    @property
    def kg_per_month(self) -> float | None:
        rate = self.forecast.rate
        if self.capacity_kg <= 0 or not rate:
            return None
        return rate / 100 * self.capacity_kg * 30.4

    @property
    def yearly_cost(self) -> float | None:
        monthly = self.kg_per_month
        if monthly is None or self.bag_kg <= 0 or self.bag_price <= 0:
            return None
        return monthly * 12 / self.bag_kg * self.bag_price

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
        return level is not None and self.unstable is None and level <= self.threshold

    @property
    def status(self) -> str:
        if self.faulted():
            return STATUS_FAULT
        if self.level is None:
            return STATUS_INITIALIZING
        if self.unstable is not None:
            return STATUS_UNSTABLE
        if self.low:
            return STATUS_LOW
        return STATUS_BRIDGE if self.salt_bridge else STATUS_GOOD

    @property
    def forecast(self) -> Forecast:
        if self.faulted():
            return Forecast(status=FORECAST_WAITING, detail=DETAIL_INVALID)
        if self.refill_pending:
            return Forecast(status=FORECAST_CONFIRMING, detail=DETAIL_CONFIRMING)
        if self.unstable is not None:
            return Forecast(status=FORECAST_WAITING, detail=DETAIL_UNSTABLE)
        return self._computed

    @property
    def forecast_status(self) -> str:
        fc = self.forecast
        if fc.status == FORECAST_AVAILABLE and self.on_vacation():
            return FORECAST_PAUSED
        return fc.status

    @property
    def forecast_detail(self) -> str | None:
        if self.forecast_status == FORECAST_PAUSED:
            return DETAIL_PAUSED
        return self.forecast.detail

    @property
    def forecast_text(self) -> str | None:
        """The detail as a sentence in the language of Home Assistant."""
        detail = self.forecast_detail
        if detail is None:
            return None
        fc = self.forecast
        return self._msg(
            f"detail_{detail}",
            days=min(fc.days_collected, fc.days_needed) if detail == DETAIL_LEARNING else fc.days_collected,
            needed=fc.days_needed,
        )

    @property
    def expected_low_date(self) -> date | None:
        days = self.forecast.days_low
        if days is None or self.on_vacation():
            return None
        return dt_util.as_local(dt_util.utcnow() + timedelta(days=days)).date()

    # ------------------------------------------------------------- evaluation
    @callback
    def _evaluate(self, now: datetime) -> None:
        key = (len(self.samples), self.samples[-1][0] if self.samples else 0.0)
        if key != self._trend_key:
            # The trend only changes when a sample is added, about once an hour.
            self._trend, self._trend_key = trend(self.samples), key
        self._computed = compute(
            self.samples,
            self.level,
            self.threshold,
            self._num(CONF_MIN_DAYS),
            self.previous_rate,
            self._trend,
        )
        self._health_check(now)
        level = self.current_level
        if level is None or self.candidate is not None or self.unstable is not None:
            # No alerts on a level that is missing, being confirmed or not steady.
            return
        fc = self._computed
        empty_level = self._num(CONF_EMPTY_LEVEL)
        vacation = self.on_vacation(now)

        if level <= self.threshold:
            remind = self._num(CONF_REMIND_DAYS)
            if not self.low_notified:
                self.low_notified = True
                self.low_notified_at = now
                self.low_since = now
                self._schedule_save()
                self._fire("low", level=round(level, 1), threshold=self.threshold)
                self._add_todo()
                if self._wants("low"):
                    eta = self._msg("low_eta", days=fc.days_empty) if fc.days_empty else ""
                    self._send(
                        self._msg(
                            "low",
                            level=level,
                            threshold=self.threshold,
                            eta=eta,
                            bags=self._bags_text(),
                        ),
                        refill_action=True,
                        kind="low",
                    )
            elif (
                remind > 0
                and not vacation
                and self.low_notified_at is not None
                and now - self.low_notified_at >= timedelta(days=remind)
            ):
                low_since = self.low_since or self.low_notified_at
                self.low_notified_at = now
                self._schedule_save()
                self._fire("low_reminder", level=round(level, 1))
                if self._wants("low"):
                    self._send(
                        self._msg(
                            "reminder",
                            level=level,
                            days=(now - low_since).total_seconds() / DAY,
                        ),
                        refill_action=True,
                        kind="low",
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
                if self._wants("empty"):
                    self._send(self._msg("empty", level=level), refill_action=True, kind="empty")
        elif self.empty_notified and level > empty_level + HYSTERESIS:
            self.empty_notified = False
            self._schedule_save()

        if (
            not self.forecast_notified
            and not self.refill_pending
            and not vacation
            and fc.status == FORECAST_AVAILABLE
            and fc.days_low is not None
            and fc.days_low <= self.warn_days
        ):
            self.forecast_notified = True
            self._schedule_save()
            self._fire("forecast", days=round(fc.days_low, 1), level=round(level, 1))
            self._add_todo()
            if self._wants("forecast"):
                when = self.expected_low_date
                self._send(
                    self._msg(
                        "forecast",
                        days=fc.days_low,
                        date=when.strftime("%d-%m") if when else "?",
                        level=level,
                        rate=fc.rate or 0,
                        bags=self._bags_text(),
                    ),
                    kind="forecast",
                )

        if self.salt_bridge and not vacation and not self.bridge_notified:
            self.bridge_notified = True
            self._schedule_save()
            self._fire("salt_bridge", litres=round(self.water_since_drop or 0), level=round(level, 1))
            if self._wants("bridge"):
                self._send(
                    self._msg("bridge", liters=self.water_since_drop or 0, level=level),
                    kind="bridge",
                )

    def _bags_text(self) -> str:
        bags = self.bags_needed
        return self._msg("bags", bags=bags, bag=self.bag_kg) if bags else ""

    def _health_check(self, now: datetime) -> None:
        if self.faulted(now) and not self.health_notified:
            self.health_notified = True
            self._schedule_save()
            self._fire("sensor_unavailable")
            if self._wants("health"):
                self._send(
                    self._msg(
                        "health_bad",
                        entity=self.level_entity,
                        minutes=int(self._num(CONF_HEALTH_GRACE)),
                    ),
                    kind="health_bad",
                )
        elif self.source_ok and self.health_notified:
            self.health_notified = False
            self._schedule_save()
            self._fire("sensor_recovered")
            if self._wants("health"):
                self._send(self._msg("health_ok"), kind="health_ok")

    @callback
    def _handle_tick(self, now: datetime) -> None:
        now = dt_util.utcnow()
        self._read_water()
        self._update_presence(now)
        quiet = self._last_reading is None or now - self._last_reading >= timedelta(
            minutes=TICK_MINUTES
        )
        if quiet or not self.source_ok:
            # Sources that stay silent while unchanged still count as a held reading.
            self._process_state(self.hass.states.get(self.level_entity), now)
        else:
            self._evaluate(now)
        self._flush_pending(now)
        self._notify_listeners()

    # ---------------------------------------------------------------- monthly
    def _month(self, now: datetime) -> None:
        """Make sure the bookkeeping for the current month exists."""
        key = dt_util.as_local(now).strftime("%Y-%m")
        if self.month.get("key") != key:
            self.month = {
                "key": key,
                "start_level": self.level,
                "added": 0.0,
                "refills": 0,
                "previous": self._month_result() if self.month.get("key") else None,
            }
            self._schedule_save()
        elif self.month.get("start_level") is None and self.level is not None:
            self.month["start_level"] = self.level

    def _month_result(self) -> dict[str, Any] | None:
        start = self.month.get("start_level")
        if start is None or self.level is None:
            return None
        used = max(0.0, start + self.month.get("added", 0.0) - self.level)
        return {
            "key": self.month["key"],
            "used": round(used, 1),
            "refills": int(self.month.get("refills", 0)),
        }

    def _track_month(self, now: datetime) -> None:
        self._month(now)

    @callback
    def _handle_summary_time(self, now: datetime) -> None:
        local = dt_util.as_local(dt_util.utcnow())
        self._month(dt_util.utcnow())
        previous = self.month.get("previous")
        if local.day != 1 or not previous or self.last_summary == previous["key"]:
            return
        self.last_summary = previous["key"]
        self._schedule_save()
        self._fire("monthly_summary", **previous)
        if not self._wants("monthly") or self.level is None:
            return
        month_index = int(previous["key"][5:7]) - 1
        used_kg = (
            self._msg("summary_kg", kg=previous["used"] / 100 * self.capacity_kg)
            if self.capacity_kg > 0
            else ""
        )
        days = self.forecast.days_low
        self._send(
            self._msg(
                "summary",
                month=MONTHS[self.language][month_index],
                used=previous["used"],
                used_kg=used_kg,
                refills=previous["refills"],
                level=self.level,
                forecast=self._msg("summary_forecast", days=days) if days else "",
            ),
            kind="summary",
        )

    # ---------------------------------------------------------- notifications
    def _msg(self, key: str, **data: Any) -> str:
        return MESSAGES[self.language][key].format(**data)

    def _fire(self, kind: str, **data: Any) -> None:
        self.hass.bus.async_fire(
            EVENT_ALERT, {"type": kind, "entry_id": self.entry.entry_id, **data}
        )

    def _send(self, message: str, refill_action: bool = False, kind: str = "info") -> None:
        if self.muted:
            return  # events still fire, so your own automations keep working
        if self.in_quiet_hours():
            self._hold(kind, message, refill_action)
            return
        self.hass.async_create_task(self._async_send(message, refill_action))

    def in_quiet_hours(self, now: datetime | None = None) -> bool:
        """Between the quiet start and end time notifications wait."""
        start = dt_util.parse_time(str(self.opt(CONF_QUIET_START) or ""))
        end = dt_util.parse_time(str(self.opt(CONF_QUIET_END) or ""))
        if start is None or end is None or start == end:
            return False
        current = dt_util.as_local(now or dt_util.utcnow()).time()
        if start < end:
            return start <= current < end
        return current >= start or current < end

    def _hold(self, kind: str, message: str, refill_action: bool) -> None:
        """Keep a notification for after the quiet hours; the newest per kind."""
        if kind == "health_ok" and any(p["kind"] == "health_bad" for p in self.pending):
            # Gone and back within one night: nothing to tell.
            self.pending = [p for p in self.pending if p["kind"] != "health_bad"]
            self._schedule_save()
            return
        self.pending = [p for p in self.pending if p["kind"] != kind]
        self.pending.append({"kind": kind, "message": message, "refill_action": refill_action})
        self.pending = self.pending[-MAX_PENDING:]
        self._schedule_save()

    def _still_true(self, kind: str) -> bool:
        """Whether a held notification still describes the situation."""
        level = self.current_level
        if kind == "low":
            return self.low
        if kind == "empty":
            return (
                level is not None
                and self.unstable is None
                and level <= self._num(CONF_EMPTY_LEVEL)
            )
        if kind == "forecast":
            return not self.low and self.unstable is None
        if kind == "health_bad":
            return not self.source_ok
        return True

    def _flush_pending(self, now: datetime) -> None:
        if not self.pending or self.in_quiet_hours(now):
            return
        pending, self.pending = self.pending, []
        self._schedule_save()
        if self.muted:
            return
        for item in pending:
            if self._still_true(item["kind"]):
                self.hass.async_create_task(
                    self._async_send(item["message"], bool(item.get("refill_action")))
                )

    def _add_todo(self) -> None:
        entity = self._entity(CONF_TODO_ENTITY)
        if not entity or self.todo_added:
            return
        self.todo_added = True
        self._schedule_save()
        item = (self.opt(CONF_TODO_ITEM) or "").strip() or self._msg("todo_item")
        self.hass.async_create_task(self._async_call("todo", "add_item", {"item": item}, entity))

    async def _async_call(
        self, domain: str, service: str, data: dict[str, Any], entity_id: str | None = None
    ) -> None:
        try:
            await self.hass.services.async_call(
                domain,
                service,
                data,
                target={"entity_id": entity_id} if entity_id else None,
                blocking=False,
            )
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Calling %s.%s failed", domain, service)

    async def _async_send(self, message: str, refill_action: bool = False) -> None:
        """Send to every configured target.

        A target is a notify entity, a notify action such as
        notify.mobile_app_phone, or another action followed by its target:
        "whatsapp.send_message <group id>".
        """
        for item in self.opt(CONF_NOTIFY_TARGETS) or []:
            parts = _SPLIT.split(str(item).strip(), maxsplit=1)
            action = parts[0]
            target = parts[1].strip() if len(parts) > 1 else ""
            if "." not in action:
                continue
            domain, service = action.split(".", 1)

            is_entity = (
                domain == "notify"
                and not target
                and self.hass.states.get(action) is not None
                and not self.hass.services.has_service("notify", service)
            )
            if is_entity:
                await self._async_call(
                    "notify", "send_message", {"message": message, "title": self.entry.title}, action
                )
                continue

            data: dict[str, Any] = {"message": message}
            if domain == "notify":
                data["title"] = self.entry.title
                if refill_action and service.startswith("mobile_app_"):
                    data["data"] = {
                        "actions": [
                            {"action": self.mobile_action, "title": self._msg("action_refilled")}
                        ]
                    }
            if target:
                if domain == "telegram_bot" and target.lstrip("-").isdigit():
                    data["target"] = [int(target)]
                else:
                    data["target"] = target
            await self._async_call(domain, service, data)

    @callback
    def _handle_mobile_action(self, event: Event) -> None:
        if event.data.get("action") == self.mobile_action:
            self.hass.async_create_task(self.async_mark_refilled())

    # ----------------------------------------------------------------- actions
    async def async_send_test(self) -> None:
        await self._async_send(self._msg("test", name=self.entry.title), refill_action=True)

    async def async_mark_refilled(self) -> None:
        """Manual refill, for top-ups too small to be detected automatically."""
        if self.level is None:
            return
        now = dt_util.utcnow()
        before = self._reference()
        self._register_refill(
            now,
            before=self.level if before is None else min(before, self.level),
            after=self.level,
            manual=True,
        )
        self._evaluate(now)
        self._notify_listeners()

    async def async_reset_forecast(self) -> None:
        """Forget what was learned and build it up again from the recorded history.

        Refills you entered or that were detected live are kept; refills that
        came out of an earlier history import are worked out again.
        """
        now = dt_util.utcnow()
        self.previous_rate = None
        self.samples = []
        self.refills = [r for r in self.refills if not r.get("imported")]
        self.unstable = None
        self.hour_ref = None
        self.forecast_notified = False
        self._trend_key = None
        await self._async_import_history()
        if not self.samples:
            self._add_sample(now)
        self._evaluate(now)
        self._schedule_save()
        self._notify_listeners()

    async def async_set_threshold(self, value: float) -> None:
        self.threshold = float(value)
        self._evaluate(dt_util.utcnow())
        self._schedule_save()
        self._notify_listeners()

    async def async_set_warn_days(self, value: float) -> None:
        self.warn_days = float(value)
        self._evaluate(dt_util.utcnow())
        self._schedule_save()
        self._notify_listeners()

    async def async_set_muted(self, muted: bool) -> None:
        self.muted = muted
        self._schedule_save()
        self._notify_listeners()

    # ------------------------------------------------------- learn capacity
    @property
    def last_refill_bags(self) -> float | None:
        return self.refills[-1].get("bags") if self.refills else None

    async def async_set_bags(self, bags: float) -> None:
        """Record how many bags went in; the tank capacity follows from that.

        Three bags of 25 kg that raised the level by 60 points mean the tank
        holds 125 kg between empty and full.
        """
        if not self.refills or bags <= 0 or self.bag_kg <= 0:
            return
        record = self.refills[-1]
        record["bags"] = bags
        record["added_kg"] = round(bags * self.bag_kg, 1)
        if record.get("added", 0) >= MIN_LEARN_POINTS:
            record["capacity_estimate"] = round(record["added_kg"] / (record["added"] / 100), 1)
        self._schedule_save()
        self._notify_listeners()

        estimates = [r["capacity_estimate"] for r in self.refills if r.get("capacity_estimate")]
        if estimates and (self.capacity_kg <= 0 or self.opt(CONF_CAPACITY_LEARNED)):
            learned = round(median(estimates))
            if learned != round(self.capacity_kg):
                await self._store.async_save(self._data())
                self.hass.config_entries.async_update_entry(
                    self.entry,
                    options={
                        **self.entry.options,
                        CONF_CAPACITY_KG: learned,
                        CONF_CAPACITY_LEARNED: True,
                    },
                )

    # ------------------------------------------------------- history import
    async def _async_import_history(self) -> None:
        """Replay the level sensor's recorded history, once, for a quick start."""
        self.history_imported = True
        real_refills = [r for r in self.refills if not (r.get("manual") and r.get("added", 0) < 1)]
        if real_refills:
            return  # already has a history of its own
        try:
            points = await async_load_history(
                self.hass, self.level_entity, self._num(CONF_HISTORY_DAYS)
            )
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Reading the history of %s failed", self.level_entity)
            return
        if len(points) < 24:
            return
        samples, refills, finished = replay(points, self._num(CONF_REFILL_JUMP), REFILL_KEEP)
        if len(samples) <= len(self.samples):
            return
        for cycle in finished:
            rate = compute(cycle, cycle[-1][1], 0.0, self._num(CONF_MIN_DAYS)).measured_rate
            if rate:
                self.previous_rate = round(
                    rate if self.previous_rate is None else 0.5 * self.previous_rate + 0.5 * rate,
                    4,
                )
        self.samples = samples
        self.refills = refills[-MAX_REFILLS_KEPT:]
        self._trend_key = None
        self._schedule_save()
        _LOGGER.info(
            "Imported %s hourly levels and %s refills from the history of %s",
            len(samples),
            len(refills),
            self.level_entity,
        )
