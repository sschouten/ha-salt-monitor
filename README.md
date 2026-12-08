<h1 align="center">Salt Monitor</h1>

<p align="center"><strong>Know when your water softener needs salt, before it runs out.</strong><br>
A Home Assistant integration with its own dashboard card. Works with any sensor that reports the salt level in percent.</p>

<p align="center">
  <a href="https://github.com/sschouten/ha-salt-monitor/releases"><img alt="Release" src="https://img.shields.io/github/v/release/sschouten/ha-salt-monitor?style=flat-square"></a>
  <a href="https://github.com/sschouten/ha-salt-monitor/actions/workflows/validate.yml"><img alt="Validate" src="https://img.shields.io/github/actions/workflow/status/sschouten/ha-salt-monitor/validate.yml?style=flat-square&label=validate"></a>
  <img alt="HACS custom repository" src="https://img.shields.io/badge/HACS-custom%20repository-41BDF5?style=flat-square">
  <a href="LICENSE"><img alt="License MIT" src="https://img.shields.io/github/license/sschouten/ha-salt-monitor?style=flat-square"></a>
</p>

<p align="center"><a href="README.nl.md">Nederlands</a></p>

<p align="center">
  <img src="images/card-full-light-en.png" alt="The Salt Monitor card in its full layout, light theme" width="390">
  <img src="images/card-full-dark-en.png" alt="The Salt Monitor card in its full layout, dark theme" width="390">
</p>

<p align="center"><sub>Screenshots show demo data.</sub></p>

## Why

A softener without salt keeps running and quietly stops softening. Salt Monitor watches the level, learns how fast you use salt and tells you a week ahead that it is time to buy a bag. It also notices the things a level alone does not show: a refill, a salt bridge, a sensor that stopped reporting.

Everything is in this one repository. The integration brings its own card, and an ESPHome package for a DIY ultrasonic sensor is included.

## At a glance

<p align="center">
  <img src="images/card-states-en.png" alt="The card in six situations: good, learning, low salt, possible salt bridge, paused and sensor fault" width="860">
</p>

| | |
| --- | --- |
| **Forecast from day one** | Reads the recorded history of your level sensor when you add it, so with a few weeks of history you have a forecast and your earlier refills straight away. |
| **Honest forecast** | A robust trend through daily levels. Without enough consistent data it says why instead of guessing. |
| **Refill detection** | A rise within the hour that holds steady for five minutes. An open lid or a level that creeps up does not count. |
| **Salt bridge detection** | With a water meter: water keeps being used but the salt does not drop. |
| **Sudden drops** | A level that falls faster than salt can be used is the sensor or a collapsed salt bridge. The alerts wait until the level is steady again, and you are told when it keeps happening. |
| **Kilograms and cost** | Kilograms left, usage per month, bags that fit and cost per year. The tank capacity is learned from the bags you put in. |
| **Notifications** | Early warning, low salt with a reminder, empty, refill, salt bridge, sensor unreachable and a monthly summary, to as many targets as you like. Quiet hours hold them until the morning. English and Dutch. |
| **Refilled from your phone** | The mobile notification has a button that marks the refill. |
| **Shopping list** | Adds "Buy softener salt" to a to-do list when the salt is about to run low. |
| **Vacation aware** | Pauses while nobody is home for more than a day, using Home Assistant's own home zone. |
| **One card** | Compact, normal or full. The full layout adds the chart, the refill history and the everyday settings. |

## Installation

Needs Home Assistant 2025.6 or newer.

1. HACS → three dots → **Custom repositories** → add `https://github.com/sschouten/ha-salt-monitor`, type **Integration**.
2. Install **Salt Monitor** and restart Home Assistant.
3. **Settings → Devices & services → Add integration → Salt Monitor**.

Manual: copy `custom_components/salt_monitor` to `/config/custom_components/salt_monitor` and restart.

## Setup

The first screen asks for three things:

| Field | What to enter |
| --- | --- |
| Name | Leave as it is, or name your softener |
| Salt level sensor (%) | Pre-filled when a sensor that looks like a salt level is found |
| Send notifications to | Pick notify entities and notify actions from the list; optional |

To notify through another action, type the action followed by its target in that same field:

```
whatsapp.send_message 0000000000@g.us
telegram_bot.send_message 123456789
```

Everything else is optional and lives under **Configure**:

| Section | Settings |
| --- | --- |
| Notifications | Targets, one list of the notifications you want, the reminder interval (default every 3 days), quiet hours (off by default) |
| Kilograms and cost | Bag weight (default 25 kg), bag price, and the salt in a full tank if you would rather type it than have it learned |
| Water meter, presence and shopping list | Water meter and litres without a drop before a salt bridge warning (default 4000 L), pause when nobody is home (on), to-do list. A water meter and a shopping list that are found are filled in for you |
| Advanced | Days needed for a forecast (7), empty level (5 %), refill rise (10 %) and longest confirmation time (30 min), smoothing (5), sensor grace (30 min), drop within the hour that is too fast to be usage (10 %) how long the level must be steady afterwards (6 h) and after how many such drops in 7 days you are notified (3) |

## Dashboard card

Edit a dashboard, choose **Add card** and search for "Salt Monitor". The card finds its entities by itself. If it does not show up right after installing, refresh the browser once.

```yaml
type: custom:salt-monitor-card
layout: full
```

| Option | Default | Meaning |
| --- | --- | --- |
| `layout` | `normal` | `compact`, `normal`, or `full` for everything in one card |
| `device_id` | first Salt Monitor | Which Salt Monitor to show |
| `name` | Salt level | Title |
| `show_details` | `true` | Usage per day and last refill |
| `show_refill_button` | `false` | Refilled button in the compact and normal layout; press twice to confirm |
| `navigation_path` | *(empty)* | View to open on tap; empty opens the level history |

A common setup is a `compact` card on the main dashboard with `navigation_path` pointing at a view that holds the `full` card.

The full card also holds the everyday settings: the low threshold, how many days ahead you are warned, a switch that silences all notifications, and the question how many bags went in after a refill. Below the refill history the bags of the last refill stay visible, so you can still fill them in or correct them later, in quarter bags.

## Entities

On by default:

| Entity | Description |
| --- | --- |
| `sensor.salt_monitor_level` | Filtered salt level in %; attributes hold the kilograms when a capacity is set |
| `sensor.salt_monitor_status` | Good, low salt, possible salt bridge, sensor fault, unreliable reading or starting |
| `sensor.salt_monitor_days_until_low` | Days until the low threshold; attribute `days_until_empty` |
| `sensor.salt_monitor_expected_low_date` | Date on which the threshold is expected to be reached |
| `sensor.salt_monitor_usage_per_day` | Usage in % per day |
| `sensor.salt_monitor_forecast_status` | Available, learning, paused and so on; attributes explain why |
| `sensor.salt_monitor_last_refill` | Time of the last refill; attribute `history` holds the last ten |
| `binary_sensor.salt_monitor_low_salt` | On when the level is at or below the threshold |
| `binary_sensor.salt_monitor_sensor_problem` | On when the level sensor has been unreachable too long, or after a sudden drop until the level is steady |
| `number.salt_monitor_low_threshold` | Low salt threshold, default 20 % |
| `number.salt_monitor_warn_days` | How many days ahead the early warning is sent, default 7 |
| `number.salt_monitor_bags_added` | Bags put in at the last refill; the tank capacity is learned from it |
| `switch.salt_monitor_notifications` | Off silences every notification; the events still fire |
| `button.salt_monitor_mark_refilled` | Start a new fill by hand |
| `button.salt_monitor_reset_forecast` | Forget what was learned and build it up again from the recorded history; refills found in that history are worked out again |
| `button.salt_monitor_test_notification` | Send a test notification |

Created when you set them up:

| Entity | Needs |
| --- | --- |
| `sensor.salt_monitor_remaining`, `..._usage_per_month`, `..._bags_needed` | Tank capacity in kg, typed in or learned from a bag count |
| `sensor.salt_monitor_yearly_cost` | Tank capacity and bag price |
| `binary_sensor.salt_monitor_salt_bridge`, `sensor.salt_monitor_water_since_level_drop`, `sensor.salt_monitor_usage_per_m3` | Water meter |

Off by default, enable them on the device page if you want them: days until empty, days since refill, average refill interval, forecast confidence, forecast details and forecast samples.

## ESPHome sensor

[`esphome/salt-level.yaml`](esphome/salt-level.yaml) is a D1 mini with an ultrasonic sensor in the lid of the salt tank. The measuring part is a package that ESPHome fetches from this repository, so your own file stays short and improvements arrive with a normal install.

- **Calibration without reflashing.** Fill the tank, close the lid, wait a few minutes and press **Set Current Distance as Full**. Do the same with **Set Current Distance as Empty** at the lowest useful level.
- **No stale levels.** Impossible distances are ignored and the level becomes unknown when no valid reading arrives for 10 minutes.

Changing the calibration shifts all percentages. Press **Mark as refilled** afterwards, so the forecast starts again from the new levels. **Reset forecast** is not meant for this: it reads the old levels back in from the history.

## Events

`salt_monitor_alert` is fired with `type` set to `forecast`, `low`, `low_reminder`, `empty`, `refill`, `salt_bridge`, `sensor_unavailable`, `sensor_recovered`, `sensor_unstable`, `sensor_settled` or `monthly_summary`.

```yaml
triggers:
  - trigger: event
    event_type: salt_monitor_alert
    event_data:
      type: low
```

## How the forecast works

When you add the integration, up to 60 days of recorded history of the level sensor is read in once. From then on the filtered level is stored once an hour, and each day with enough samples becomes one daily value (the median of that day). The usage is a Theil-Sen trend through the daily values since the last refill: the median of the slopes between all pairs of days. One bad day, a shifted lid or the stepwise drop of regenerations therefore barely moves it. A forecast needs 7 daily values, a drop of at least 2 points and readings that follow the trend closely enough; otherwise the status says why. When earlier fills exist, their usage is blended in, with the current fill taking over fully after 21 days. Time on vacation is left out of the trend.

An ultrasonic sensor measures the top of the salt, so an uneven surface shows up in the level; level the salt after refilling for the best result.

## Upgrading

From 0.5: a drop of 10 points or more within the hour no longer counts as usage. Low and empty alerts then wait until the level has been steady for 6 hours; set the drop to 0 under Advanced for the old behaviour.

From 0.3: the notification switches became one list and the warning days became a number entity; both are converted automatically.

From 0.2:

- The two notification action and target fields became one list; your settings are converted automatically.
- Status and forecast states are now translated values (`good`, `low`, `available`, `learning`, ...) instead of fixed English texts. Automations that compare these states need the new values. The entities no longer mimic the SaltWatch firmware, so saltwatch-card is not supported anymore; use the bundled card.

## Credits

The forecast approach (daily values, robust trend, refill confirmation, learning across fills) follows [SaltWatch](https://github.com/thomasgregg/saltwatch) by Thomas Gregg, which does the same on dedicated hardware. Salt Monitor brings it to any level sensor in Home Assistant.

## License

MIT
