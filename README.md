# Salt Monitor

[Nederlands](README.nl.md)

Salt level forecast and refill tracking for water softeners in Home Assistant.

Salt Monitor takes any sensor that reports the salt level as a percentage, learns how fast the salt is used and tells you when to refill. It works with a DIY ultrasonic sensor (an ESPHome example is included) or with a softener integration that already reports a level.

It is built to pair with [saltwatch-card](https://github.com/thomasgregg/saltwatch-card): the entities use the same states as the SaltWatch firmware, so the card shows level, status and forecast without extra templates.

## What it does

- **Forecast.** Days until the salt is low, days until empty, expected refill date and usage per day, from a trend line through the hourly levels since the last refill.
- **Refill detection.** A rise in the level counts as a refill, starts a new cycle and is logged with the amount added and how long the previous fill lasted. Small top-ups can be marked with a button.
- **Quick restart after a refill.** The usage of the previous cycle is reused until the new cycle has enough data, so the forecast does not disappear for a week after every refill.
- **Outlier filtering.** The level is the median of the last readings, so a single bad ultrasonic reading does not move the level or fake a refill.
- **Notifications.** A warning some days ahead, low salt, empty, refill detected and level sensor unreachable. Up to two notification actions (for example WhatsApp plus the mobile app), in English or Dutch following the language of Home Assistant.
- **Events.** Every alert also fires `salt_monitor_alert` for your own automations.

## Installation

### HACS (custom repository)

1. HACS → three dots → **Custom repositories**.
2. Add `https://github.com/sschouten/ha-salt-monitor`, type **Integration**.
3. Install **Salt Monitor** and restart Home Assistant.
4. **Settings → Devices & services → Add integration → Salt Monitor**.

### Manual

Copy `custom_components/salt_monitor` to `/config/custom_components/salt_monitor` and restart Home Assistant.

## Setup

Pick the sensor that reports the salt level in % (0 to 100) and, optionally, where notifications go.

| Notification action | Notification target |
| --- | --- |
| `whatsapp.send_message` | `120363...@g.us` (group id) |
| `notify.mobile_app_iphone` | *(empty)* |
| `notify.send_message` | `notify.my_notifier` (entity) |

The second action and target work the same way and are optional. Use the **Send test notification** button to check both.

All other settings are under **Configure** on the integration:

| Setting | Default | Meaning |
| --- | --- | --- |
| Days of data needed before forecasting | 7 | Shorter is faster but less reliable |
| Maximum days of history used | 60 | Older samples are dropped |
| Warn this many days before salt is low | 7 | The early warning, sent once per fill |
| Level that counts as empty | 5 % | Triggers the empty alert |
| Rise that counts as a refill | 10 % | Smaller top-ups: use the button |
| Readings used for smoothing | 5 | Median filter; use 1 for sensors that update rarely |
| Minutes unreachable before alerting | 30 | Level sensor health |

The low salt threshold is a number entity (`number.salt_monitor_low_threshold`, default 20 %) so it can be changed from a dashboard.

## Entities

| Entity | Description |
| --- | --- |
| `sensor.salt_monitor_level` | Filtered salt level in % |
| `sensor.salt_monitor_status` | `Good`, `Low Salt`, `Sensor Fault` or `Initializing` |
| `sensor.salt_monitor_days_until_low` | Days until the low threshold is reached |
| `sensor.salt_monitor_days_until_empty` | Days until 0 % |
| `sensor.salt_monitor_expected_low_date` | Date on which the threshold is expected to be reached |
| `sensor.salt_monitor_usage_per_day` | Usage in % per day; attribute `basis` is `measured` or `previous_cycle` |
| `sensor.salt_monitor_forecast_status` | `Available`, `Learning`, `Low Salt`, `Insufficient Change`, `Confirming Refill` or `Waiting for Measurement` |
| `sensor.salt_monitor_forecast_details` | Why there is no forecast yet, for example `4 of 7 days collected` |
| `sensor.salt_monitor_last_refill` | Time of the last refill; attributes hold the amount and the history |
| `sensor.salt_monitor_days_since_refill` | Days since the last refill |
| `sensor.salt_monitor_average_refill_interval` | Average number of days a fill lasts |
| `binary_sensor.salt_monitor_low_salt` | On when the level is at or below the threshold |
| `binary_sensor.salt_monitor_sensor_problem` | On when the level sensor has been unreachable too long |
| `number.salt_monitor_low_threshold` | Low salt threshold |
| `button.salt_monitor_mark_refilled` | Start a new cycle by hand |
| `button.salt_monitor_reset_forecast` | Forget the learned usage |
| `button.salt_monitor_test_notification` | Send a test notification |

The status and forecast states are English on purpose: saltwatch-card reads these exact texts and translates them itself.

## Dashboard

Install [saltwatch-card](https://github.com/thomasgregg/saltwatch-card) through HACS (custom repository, type **Dashboard**). Then use one of:

- [`dashboards/salt-card.yaml`](dashboards/salt-card.yaml): the single card, to paste anywhere.
- [`dashboards/salt-view.yaml`](dashboards/salt-view.yaml): a complete view (tab) with the card, forecast, refills and history. A Dutch version is in [`dashboards/salt-view.nl.yaml`](dashboards/salt-view.nl.yaml).

## ESPHome sensor

[`esphome/salt-level.yaml`](esphome/salt-level.yaml) is a D1 mini with an ultrasonic sensor in the lid of the salt tank. The full and empty distances are number entities, so calibration needs no reflash.

## Events

`salt_monitor_alert` is fired with `type` set to `forecast`, `low`, `empty`, `refill`, `sensor_unavailable` or `sensor_recovered`.

```yaml
triggers:
  - trigger: event
    event_type: salt_monitor_alert
    event_data:
      type: low
```

## How the forecast works

Once an hour the filtered level is stored. The usage is the slope of a least-squares line through the samples since the last refill, which copes with the stepwise drop of regenerations and with sensor noise. Days until low is the distance to the threshold divided by that usage. An ultrasonic sensor measures the top of the salt, so salt bridges or an uneven surface show up in the level; stir or level the salt after refilling for the best result.

## License

MIT
