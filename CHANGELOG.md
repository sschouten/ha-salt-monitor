# Changelog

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
