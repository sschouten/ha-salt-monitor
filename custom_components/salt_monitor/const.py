"""Constants for Salt Monitor."""

from __future__ import annotations

DOMAIN = "salt_monitor"
DEFAULT_NAME = "Salt Monitor"

# Source
CONF_LEVEL_ENTITY = "level_entity"

# Notifications
CONF_NOTIFY_TARGETS = "notify_targets"
CONF_NOTIFY_EVENTS = "notify_events"
CONF_REMIND_DAYS = "remind_days"
CONF_QUIET_START = "quiet_start"
CONF_QUIET_END = "quiet_end"
# Removed in config entry version 3 (one list instead of switches)
CONF_NOTIFY_LOW = "notify_low"
CONF_NOTIFY_EMPTY = "notify_empty"
CONF_NOTIFY_FORECAST = "notify_forecast"
CONF_NOTIFY_REFILL = "notify_refill"
CONF_NOTIFY_HEALTH = "notify_health"
CONF_NOTIFY_BRIDGE = "notify_bridge"
CONF_NOTIFY_MONTHLY = "notify_monthly"
OLD_NOTIFY_SWITCHES = {
    "forecast": CONF_NOTIFY_FORECAST,
    "low": CONF_NOTIFY_LOW,
    "empty": CONF_NOTIFY_EMPTY,
    "refill": CONF_NOTIFY_REFILL,
    "bridge": CONF_NOTIFY_BRIDGE,
    "health": CONF_NOTIFY_HEALTH,
    "monthly": CONF_NOTIFY_MONTHLY,
}

NOTIFY_EVENTS = ["forecast", "low", "empty", "refill", "bridge", "health", "monthly"]

# Removed in config entry version 2 (one target list instead of two pairs)
CONF_NOTIFY_ACTION = "notify_action"
CONF_NOTIFY_TARGET = "notify_target"
CONF_NOTIFY_ACTION_2 = "notify_action_2"
CONF_NOTIFY_TARGET_2 = "notify_target_2"

# Salt in kilograms
CONF_CAPACITY_KG = "capacity_kg"
CONF_BAG_KG = "bag_kg"
CONF_BAG_PRICE = "bag_price"
CONF_CAPACITY_LEARNED = "capacity_learned"

# Water usage (salt bridge detection)
CONF_WATER_ENTITY = "water_entity"
CONF_BRIDGE_LITERS = "bridge_liters"

# Extras
CONF_PRESENCE_ENTITY = "presence_entity"
CONF_AUTO_PRESENCE = "auto_presence"
CONF_TODO_ENTITY = "todo_entity"
CONF_TODO_ITEM = "todo_item"

# Advanced
CONF_EMPTY_LEVEL = "empty_level"
CONF_MIN_DAYS = "min_days"
CONF_HISTORY_DAYS = "history_days"
CONF_WARN_DAYS = "warn_days"
CONF_REFILL_JUMP = "refill_jump"
CONF_REFILL_CONFIRM = "refill_confirm"
CONF_SMOOTHING = "smoothing_samples"
CONF_HEALTH_GRACE = "health_grace"
CONF_DROP_JUMP = "drop_jump"
CONF_DROP_HOLD = "drop_hold"
CONF_DROP_COUNT = "drop_count"

DEFAULTS: dict[str, object] = {
    CONF_NOTIFY_TARGETS: [],
    CONF_NOTIFY_EVENTS: list(NOTIFY_EVENTS),
    CONF_REMIND_DAYS: 3,
    CONF_QUIET_START: "",
    CONF_QUIET_END: "",
    CONF_CAPACITY_KG: 0,
    CONF_BAG_KG: 25,
    CONF_BAG_PRICE: 0,
    CONF_CAPACITY_LEARNED: False,
    CONF_WATER_ENTITY: "",
    CONF_BRIDGE_LITERS: 4000,
    CONF_PRESENCE_ENTITY: "",
    CONF_AUTO_PRESENCE: True,
    CONF_TODO_ENTITY: "",
    CONF_TODO_ITEM: "",
    CONF_EMPTY_LEVEL: 5,
    CONF_MIN_DAYS: 7,
    CONF_HISTORY_DAYS: 60,
    CONF_WARN_DAYS: 7,
    CONF_REFILL_JUMP: 10,
    CONF_REFILL_CONFIRM: 30,
    CONF_SMOOTHING: 5,
    CONF_HEALTH_GRACE: 30,
    CONF_DROP_JUMP: 10,
    CONF_DROP_HOLD: 6,
    CONF_DROP_COUNT: 3,
}

DEFAULT_LOW_THRESHOLD = 20.0
EVENT_ALERT = "salt_monitor_alert"
EVENT_MOBILE_ACTION = "mobile_app_notification_action"
MOBILE_ACTION_PREFIX = "SALT_MONITOR_REFILLED_"
STORAGE_VERSION = 1
TICK_MINUTES = 5
MAX_REFILLS_KEPT = 20
# Level must climb this far above the threshold before a new low alert can fire
HYSTERESIS = 2.0
# Below this drop per day a rate is not used for a forecast
MIN_RATE = 0.02
# A day counts for the trend when it has at least this many hourly samples
MIN_SAMPLES_PER_DAY = 6
# The fitted line must drop at least this many points before forecasting
MIN_DECLINE = 2.0
# Median distance (points) between daily values and the trend line
MAX_RESIDUAL = 5.0
# After this many days the current cycle fully outweighs earlier cycles
BLEND_DAYS = 21.0
# A refill candidate is dropped when the rise shrinks below this share of the jump
REFILL_KEEP = 0.75
# The level counts as "dropped" for salt bridge detection after this many points
DROP_STEP = 2.0
# Being away this long counts as a vacation; the forecast clock then pauses
VACATION_HOURS = 24
# Usage per m3 of water is only reported after this much water in the cycle
MIN_CYCLE_LITERS = 500.0
SUMMARY_HOUR = 9
# A refill is confirmed early once the readings have been steady this long
STABLE_MINUTES = 5
STABLE_BAND = 2.0
STABLE_READINGS = 3
# A refill must add at least this much before it is used to learn the capacity
MIN_LEARN_POINTS = 5.0
HOME_ZONE = "zone.home"
# After a sudden drop the level counts as steady while it stays within this band
JUMP_BAND = 3.0
# A sudden drop is compared with the level of at most this long ago
JUMP_WINDOW_HOURS = 2
# Sudden drops count towards the notification for this many days
DROP_WINDOW_DAYS = 7
# Notifications held back during quiet hours; one per kind
MAX_PENDING = 10

# Entity states (translated through the translation files)
STATUS_GOOD = "good"
STATUS_LOW = "low"
STATUS_BRIDGE = "salt_bridge"
STATUS_FAULT = "sensor_fault"
STATUS_INITIALIZING = "initializing"
STATUS_UNSTABLE = "sensor_unstable"
STATUSES = [
    STATUS_GOOD,
    STATUS_LOW,
    STATUS_BRIDGE,
    STATUS_FAULT,
    STATUS_UNSTABLE,
    STATUS_INITIALIZING,
]

FORECAST_AVAILABLE = "available"
FORECAST_LEARNING = "learning"
FORECAST_LOW = "low"
FORECAST_INSUFFICIENT = "insufficient_change"
FORECAST_CONFIRMING = "confirming_refill"
FORECAST_WAITING = "waiting"
FORECAST_PAUSED = "paused"
FORECAST_STATES = [
    FORECAST_AVAILABLE,
    FORECAST_LEARNING,
    FORECAST_LOW,
    FORECAST_INSUFFICIENT,
    FORECAST_CONFIRMING,
    FORECAST_WAITING,
    FORECAST_PAUSED,
]

# Why the forecast is what it is
DETAIL_MEASURED = "measured"
DETAIL_PREVIOUS = "previous_cycle"
DETAIL_LEARNING = "learning"
DETAIL_INSUFFICIENT = "insufficient"
DETAIL_INCONSISTENT = "inconsistent"
DETAIL_LOW = "low"
DETAIL_CONFIRMING = "confirming"
DETAIL_WAITING = "waiting"
DETAIL_INVALID = "invalid"
DETAIL_PAUSED = "paused"
DETAIL_UNSTABLE = "unstable"

BASIS_MEASURED = "measured"
BASIS_PREVIOUS = "previous_cycle"
BASIS_BLENDED = "blended"

CONFIDENCE_LOW = "low"
CONFIDENCE_MEDIUM = "medium"
CONFIDENCE_HIGH = "high"
CONFIDENCES = [CONFIDENCE_LOW, CONFIDENCE_MEDIUM, CONFIDENCE_HIGH]

AWAY_STATES = {"not_home", "off", "away", "0", "false"}
