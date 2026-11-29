"""Constants for Salt Monitor."""

from __future__ import annotations

DOMAIN = "salt_monitor"
DEFAULT_NAME = "Salt Monitor"

# Source
CONF_LEVEL_ENTITY = "level_entity"

# Notifications
CONF_NOTIFY_ACTION = "notify_action"
CONF_NOTIFY_TARGET = "notify_target"
CONF_NOTIFY_ACTION_2 = "notify_action_2"
CONF_NOTIFY_TARGET_2 = "notify_target_2"
CONF_NOTIFY_LOW = "notify_low"
CONF_NOTIFY_EMPTY = "notify_empty"
CONF_NOTIFY_FORECAST = "notify_forecast"
CONF_NOTIFY_REFILL = "notify_refill"
CONF_NOTIFY_HEALTH = "notify_health"
CONF_REMIND_DAYS = "remind_days"

# Levels
CONF_EMPTY_LEVEL = "empty_level"

# Forecast
CONF_MIN_DAYS = "min_days"
CONF_HISTORY_DAYS = "history_days"
CONF_WARN_DAYS = "warn_days"

# Refill detection
CONF_REFILL_JUMP = "refill_jump"
CONF_SMOOTHING = "smoothing_samples"
CONF_REFILL_CONFIRM = "refill_confirm"

# Health
CONF_HEALTH_GRACE = "health_grace"

DEFAULTS: dict[str, object] = {
    CONF_NOTIFY_ACTION: "",
    CONF_NOTIFY_TARGET: "",
    CONF_NOTIFY_ACTION_2: "",
    CONF_NOTIFY_TARGET_2: "",
    CONF_NOTIFY_LOW: True,
    CONF_NOTIFY_EMPTY: True,
    CONF_NOTIFY_FORECAST: True,
    CONF_NOTIFY_REFILL: True,
    CONF_NOTIFY_HEALTH: True,
    CONF_REMIND_DAYS: 3,
    CONF_EMPTY_LEVEL: 5,
    CONF_MIN_DAYS: 7,
    CONF_HISTORY_DAYS: 60,
    CONF_WARN_DAYS: 7,
    CONF_REFILL_JUMP: 10,
    CONF_SMOOTHING: 5,
    CONF_REFILL_CONFIRM: 30,
    CONF_HEALTH_GRACE: 30,
}

DEFAULT_LOW_THRESHOLD = 20.0
EVENT_ALERT = "salt_monitor_alert"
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

# State strings, kept identical to the SaltWatch firmware so that
# saltwatch-card understands them without extra mapping.
STATUS_GOOD = "Good"
STATUS_LOW = "Low Salt"
STATUS_FAULT = "Sensor Fault"
STATUS_INITIALIZING = "Initializing"

FORECAST_AVAILABLE = "Available"
FORECAST_LEARNING = "Learning"
FORECAST_LOW = "Low Salt"
FORECAST_INSUFFICIENT = "Insufficient Change"
FORECAST_CONFIRMING = "Confirming Refill"
FORECAST_WAITING = "Waiting for Measurement"

DETAIL_INSUFFICIENT = "Not enough salt usage yet"
DETAIL_INCONSISTENT = "Readings are too inconsistent"
DETAIL_PREVIOUS = "Based on previous refill cycle"
DETAIL_LOW = "Low threshold reached"
DETAIL_CONFIRMING = "Checking possible refill"
DETAIL_WAITING = "Waiting for first reading"
DETAIL_INVALID = "Waiting for valid readings"

BASIS_MEASURED = "measured"
BASIS_PREVIOUS = "previous_cycle"
BASIS_BLENDED = "blended"

CONFIDENCE_LOW = "Low"
CONFIDENCE_MEDIUM = "Medium"
CONFIDENCE_HIGH = "High"
