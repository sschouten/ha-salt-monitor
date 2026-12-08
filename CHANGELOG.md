# Changelog

## 0.5.1

- The "dropped suddenly" notification only comes after the third sudden drop within 7 days, because one drop can be a glitch of the sensor. The alerts about the level still wait after every drop. The number is under Advanced.

## 0.5.0

- Sudden drops: a level that falls 10 points or more within the hour is not usage but the sensor or a collapsed salt bridge. The status becomes "Unreliable reading" and the low and empty alerts wait until the level has been steady for 6 hours. A rise back to the old level is not counted as a refill. Both values are under Advanced; 0 turns it off.
- Quiet hours: between two times of your choice nothing is sent. When they end you get what still holds, at most one notification per kind. Off until you set the times under Notifications.
- New events `sensor_unstable` and `sensor_settled`.

## 0.4.4

- The bags of the last refill can always be entered or corrected under the refill history on the card, also for refills that came from the history import.

## 0.4.3

- README with screenshots of the card.
- Example names in the ESPHome file and the tests are generic.

## 0.4.2

- A refill is a rise within the hour. A level that creeps up over many hours no longer counts, live or in the history import.
- Reset forecast rebuilds from the recorded history and works out imported refills again.
- The chart also shows the levels the forecast is built on, and is drawn at the real width of the card.
- The bag question is not asked for refills that came from the history import.

## 0.4.1

- Bags can be entered in quarters, with the kilograms shown, and a top-up of 5 points or more is enough to ask for it and to learn the capacity from.

## 0.4.0

Faster:

- A forecast from day one: the recorded history of the level sensor is read once when the integration starts, including earlier refills.
- A refill is confirmed as soon as the readings are steady for five minutes instead of always after thirty.
- The trend is recalculated when a sample is added instead of on every reading, and the card only asks for its chart once it is on screen.

Simpler, with every option still there:

- Vacation detection needs no setup: it follows Home Assistant's home zone. An own entity can still be chosen, and it can be switched off.
- The water meter and the shopping list are suggested.
- One list for the notifications you want instead of seven switches.
- The tank capacity is learned from the number of bags you put in, asked on the card after a refill.
- The full card holds the everyday settings: low threshold, warning days and a switch that silences all notifications.

## 0.3.0

Simpler:

- One card for everything: `layout: full` adds the forecast, a chart, the refill history and the settings. The separate dashboard view files are gone.
- Fewer entities by default; the less used ones can be enabled on the device page.
- Setup suggests the salt level sensor and has one notification field for any number of targets. Existing settings are converted.
- Status and forecast are translated states instead of fixed English texts.
- The ESPHome sensor is a package fetched from this repository.

New:

- Salt bridge detection with a water meter, plus salt usage per m³ of water.
- Kilograms, bags and yearly cost from the tank capacity.
- Shopping list item when the salt is about to run low.
- Refilled button in mobile app notifications.
- The forecast pauses while nobody is home for more than a day.
- Monthly summary.

Breaking: automations that compare the status or forecast states need the new values, and saltwatch-card is no longer supported.

## 0.2.2

- Card option `navigation_path`: tapping the card opens a view of your choice.
- Extended dashboard view: forecast with confidence, refill history table, settings and maintenance buttons.

## 0.2.1

- Card drawing is now a water softener cabinet filled with salt tablets.

## 0.2.0

- Own dashboard card (`custom:salt-monitor-card`), served and registered by the integration. No separate card repository needed.
- Notification action and target are dropdowns of what Home Assistant knows.
- Dashboard views use the new card.

## 0.1.0

First version.

- Forecast: days until low, days until empty, expected date, usage per day and a confidence level, from a Theil-Sen trend through daily values.
- Quality gates: no forecast without enough days, enough decline and consistent readings.
- Refill detection with a confirmation time and history, plus a button for manual refills.
- Usage learned from earlier cycles, blended with the current cycle.
- Median filtering of the level against outliers.
- Notifications through up to two actions, in English and Dutch, with a repeating low-salt reminder.
- Entities compatible with saltwatch-card.
- Dashboard view, single card and an ESPHome example sensor with calibration buttons and stale-reading protection.
