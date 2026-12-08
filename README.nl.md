<h1 align="center">Salt Monitor</h1>

<p align="center"><strong>Weet wanneer je waterontharder zout nodig heeft, voordat het op is.</strong><br>
Een Home Assistant-integratie met een eigen dashboardkaart. Werkt met elke sensor die het zoutniveau in procenten geeft.</p>

<p align="center">
  <a href="https://github.com/sschouten/ha-salt-monitor/releases"><img alt="Release" src="https://img.shields.io/github/v/release/sschouten/ha-salt-monitor?style=flat-square"></a>
  <a href="https://github.com/sschouten/ha-salt-monitor/actions/workflows/validate.yml"><img alt="Validate" src="https://img.shields.io/github/actions/workflow/status/sschouten/ha-salt-monitor/validate.yml?style=flat-square&label=validate"></a>
  <img alt="HACS custom repository" src="https://img.shields.io/badge/HACS-custom%20repository-41BDF5?style=flat-square">
  <a href="LICENSE"><img alt="License MIT" src="https://img.shields.io/github/license/sschouten/ha-salt-monitor?style=flat-square"></a>
</p>

<p align="center"><a href="README.md">English</a></p>

<p align="center">
  <img src="images/card-full-light-nl.png" alt="De Salt Monitor-kaart in de uitgebreide weergave, licht thema" width="390">
  <img src="images/card-full-dark-nl.png" alt="De Salt Monitor-kaart in de uitgebreide weergave, donker thema" width="390">
</p>

<p align="center"><sub>De screenshots tonen voorbeelddata.</sub></p>

## Waarom

Een ontharder zonder zout draait gewoon door en onthardt ongemerkt niet meer. Salt Monitor bewaakt het niveau, leert hoe snel je zout verbruikt en zegt een week vooraf dat het tijd is om een zak te kopen. Hij ziet ook wat een niveau alleen niet laat zien: een bijvulling, een zoutbrug, een sensor die niets meer doorgeeft.

Alles zit in deze ene repository. De integratie brengt zijn eigen kaart mee, en er zit een ESPHome-pakket bij voor een zelfbouwsensor met ultrasoon.

## In één oogopslag

<p align="center">
  <img src="images/card-states-nl.png" alt="De kaart in zes situaties: goed, aan het leren, bijna op, mogelijke zoutbrug, gepauzeerd en sensorstoring" width="860">
</p>

| | |
| --- | --- |
| **Prognose vanaf dag één** | Leest bij het toevoegen de opgeslagen historie van je niveausensor in, dus met een paar weken historie heb je meteen een prognose en je eerdere bijvullingen. |
| **Eerlijke prognose** | Een robuuste trend door dagwaarden. Zonder genoeg consistente data zegt hij waarom, in plaats van te gokken. |
| **Bijvuldetectie** | Een stijging binnen het uur die vijf minuten stabiel blijft. Een open deksel of een niveau dat langzaam omhoog kruipt telt niet. |
| **Zoutbrug-detectie** | Met een watermeter: er wordt water verbruikt maar het zout zakt niet. |
| **Plotselinge dalingen** | Een niveau dat sneller zakt dan zout verbruikt kan worden, is de sensor of een ingezakte zoutbrug. De meldingen wachten tot het niveau weer stabiel is, en je hoort het als het blijft gebeuren. |
| **Kilo's en kosten** | Kilo's over, verbruik per maand, zakken die erbij passen en kosten per jaar. De inhoud van de bak wordt geleerd uit de zakken die je erin doet. |
| **Meldingen** | Vooraf waarschuwen, bijna op met herinnering, leeg, bijgevuld, zoutbrug, sensor onbereikbaar en een maandoverzicht, naar zoveel doelen als je wilt. Stille uren houden ze vast tot de ochtend. Nederlands en Engels. |
| **Bijgevuld vanaf je telefoon** | De mobiele melding heeft een knop die het bijvullen markeert. |
| **Boodschappenlijst** | Zet "Zout kopen voor de waterontharder" op een to-do-lijst als het zout bijna op raakt. |
| **Rekening met vakantie** | Pauzeert als er langer dan een dag niemand thuis is, via de thuiszone van Home Assistant zelf. |
| **Eén kaart** | Compact, normaal of uitgebreid. De uitgebreide weergave voegt de grafiek, de bijvulhistorie en de dagelijkse instellingen toe. |

## Installatie

Vereist Home Assistant 2025.6 of nieuwer.

1. HACS → drie puntjes → **Custom repositories** → voeg `https://github.com/sschouten/ha-salt-monitor` toe, type **Integration**.
2. Installeer **Salt Monitor** en herstart Home Assistant.
3. **Instellingen → Apparaten & diensten → Integratie toevoegen → Salt Monitor**.

Handmatig: kopieer `custom_components/salt_monitor` naar `/config/custom_components/salt_monitor` en herstart.

## Instellen

Het eerste scherm vraagt drie dingen:

| Veld | Wat je invult |
| --- | --- |
| Naam | Laten staan, of de naam van je ontharder |
| Zoutniveausensor (%) | Al ingevuld als er een sensor is die op een zoutniveau lijkt |
| Meldingen sturen naar | Kies notify-entiteiten en notify-acties uit de lijst; optioneel |

Wil je via een andere actie melden, typ dan in datzelfde veld de actie gevolgd door het doel:

```
whatsapp.send_message 0000000000@g.us
telegram_bot.send_message 123456789
```

Al het andere is optioneel en staat onder **Configureren**:

| Onderdeel | Instellingen |
| --- | --- |
| Meldingen | Doelen, één lijst met de meldingen die je wilt, het herinneringsinterval (standaard elke 3 dagen), stille uren (standaard uit) |
| Kilo's en kosten | Zakgewicht (standaard 25 kg), prijs per zak, en het zout in een volle bak als je dat liever intypt dan laat leren |
| Watermeter, aanwezigheid en boodschappenlijst | Watermeter en liters zonder daling voor een zoutbrug-waarschuwing (standaard 4000 L), pauzeren als er niemand thuis is (aan), to-do-lijst. Een gevonden watermeter en boodschappenlijst zijn al ingevuld |
| Geavanceerd | Dagen nodig voor een prognose (7), leeg-niveau (5 %), stijging voor bijvullen (10 %) en langste bevestigingstijd (30 min), afvlakking (5), sensormarge (30 min), daling binnen het uur die te snel is voor verbruik (10 %) hoe lang het niveau daarna stabiel moet zijn (6 uur) en na hoeveel van zulke dalingen in 7 dagen je een melding krijgt (3) |

## Dashboardkaart

Bewerk een dashboard, kies **Kaart toevoegen** en zoek op "Salt Monitor". De kaart vindt zijn entiteiten zelf. Zie je hem niet direct na het installeren, ververs dan één keer je browser.

```yaml
type: custom:salt-monitor-card
layout: full
```

| Optie | Standaard | Betekenis |
| --- | --- | --- |
| `layout` | `normal` | `compact`, `normal`, of `full` voor alles in één kaart |
| `device_id` | eerste Salt Monitor | Welke Salt Monitor je toont |
| `name` | Zoutniveau | Titel |
| `show_details` | `true` | Verbruik per dag en laatste bijvulling |
| `show_refill_button` | `false` | Knop Bijgevuld in de compacte en normale weergave; twee keer drukken om te bevestigen |
| `navigation_path` | *(leeg)* | View die opent bij tikken; leeg opent het verloop van het niveau |

Een gangbare opzet is een `compact` kaartje op je hoofddashboard met `navigation_path` naar een view met de `full` kaart.

De uitgebreide kaart bevat ook de dagelijkse instellingen: de drempel, hoeveel dagen vooraf je gewaarschuwd wordt, een schakelaar die alle meldingen stilzet, en de vraag hoeveel zakken erin gingen na het bijvullen. Onder de bijvulhistorie blijven de zakken van de laatste bijvulling staan, zodat je ze later nog kunt invullen of verbeteren, in kwart zakken.

## Entiteiten

Standaard aan:

| Entiteit | Omschrijving |
| --- | --- |
| `sensor.salt_monitor_level` | Gefilterd zoutniveau in %; de attributen bevatten de kilo's als je een inhoud hebt ingesteld |
| `sensor.salt_monitor_status` | Goed, bijna op, mogelijk zoutbrug, sensorstoring, meting onbetrouwbaar of opstarten |
| `sensor.salt_monitor_days_until_low` | Dagen tot de drempel; attribuut `days_until_empty` |
| `sensor.salt_monitor_expected_low_date` | Datum waarop de drempel naar verwachting wordt bereikt |
| `sensor.salt_monitor_usage_per_day` | Verbruik in % per dag |
| `sensor.salt_monitor_forecast_status` | Beschikbaar, aan het leren, gepauzeerd enzovoort; de attributen zeggen waarom |
| `sensor.salt_monitor_last_refill` | Tijdstip van de laatste bijvulling; attribuut `history` bevat de laatste tien |
| `binary_sensor.salt_monitor_low_salt` | Aan als het niveau op of onder de drempel is |
| `binary_sensor.salt_monitor_sensor_problem` | Aan als de niveausensor te lang onbereikbaar is, of na een plotselinge daling tot het niveau stabiel is |
| `number.salt_monitor_low_threshold` | Drempel zout bijna op, standaard 20 % |
| `number.salt_monitor_warn_days` | Hoeveel dagen vooraf de waarschuwing komt, standaard 7 |
| `number.salt_monitor_bags_added` | Zakken bij de laatste bijvulling; hieruit wordt de inhoud van de bak geleerd |
| `switch.salt_monitor_notifications` | Uit zet alle meldingen stil; de events blijven komen |
| `button.salt_monitor_mark_refilled` | Handmatig een nieuwe vulling starten |
| `button.salt_monitor_reset_forecast` | Vergeten wat geleerd is en het opnieuw opbouwen uit de opgeslagen historie; bijvullingen uit die historie worden opnieuw bepaald |
| `button.salt_monitor_test_notification` | Testmelding versturen |

Worden aangemaakt als je ze instelt:

| Entiteit | Vereist |
| --- | --- |
| `sensor.salt_monitor_remaining`, `..._usage_per_month`, `..._bags_needed` | Inhoud van de bak in kg, ingetypt of geleerd uit een aantal zakken |
| `sensor.salt_monitor_yearly_cost` | Inhoud van de bak en prijs per zak |
| `binary_sensor.salt_monitor_salt_bridge`, `sensor.salt_monitor_water_since_level_drop`, `sensor.salt_monitor_usage_per_m3` | Watermeter |

Standaard uit; zet ze aan op de apparaatpagina als je ze wilt: dagen tot leeg, dagen sinds bijvullen, gemiddeld bijvulinterval, betrouwbaarheid, toelichting en prognosemetingen.

## ESPHome-sensor

[`esphome/salt-level.yaml`](esphome/salt-level.yaml) is een D1 mini met een ultrasone sensor in het deksel van de zoutbak. Het meetgedeelte is een pakket dat ESPHome uit deze repository haalt, dus je eigen bestand blijft kort en verbeteringen komen mee met een gewone installatie.

- **Kalibreren zonder flashen.** Vul de bak, sluit het deksel, wacht een paar minuten en druk op **Set Current Distance as Full**. Doe hetzelfde met **Set Current Distance as Empty** bij het laagste bruikbare niveau.
- **Geen verouderde niveaus.** Onmogelijke afstanden worden genegeerd en het niveau wordt onbekend als er 10 minuten geen geldige meting komt.

Een andere kalibratie verschuift alle percentages. Druk daarna op **Markeer als bijgevuld**, zodat de prognose opnieuw begint met de nieuwe niveaus. **Prognose resetten** is hier niet voor bedoeld: die leest de oude niveaus weer in uit de historie.

## Events

`salt_monitor_alert` wordt gegeven met `type` gelijk aan `forecast`, `low`, `low_reminder`, `empty`, `refill`, `salt_bridge`, `sensor_unavailable`, `sensor_recovered`, `sensor_unstable`, `sensor_settled` of `monthly_summary`.

```yaml
triggers:
  - trigger: event
    event_type: salt_monitor_alert
    event_data:
      type: low
```

## Hoe de prognose werkt

Bij het toevoegen wordt één keer tot 60 dagen opgeslagen historie van de niveausensor ingelezen. Daarna wordt het gefilterde niveau één keer per uur opgeslagen, en elke dag met genoeg metingen wordt één dagwaarde (de mediaan van die dag). Het verbruik is een Theil-Sen-trend door de dagwaarden sinds de laatste bijvulling: de mediaan van de hellingen tussen alle paren dagen. Eén slechte dag, een verschoven deksel of de stapsgewijze daling door regeneraties heeft daardoor nauwelijks invloed. Een prognose vraagt 7 dagwaarden, een daling van minstens 2 procentpunt en metingen die de trend goed genoeg volgen; anders zegt de status waarom. Zijn er eerdere vullingen, dan wordt hun verbruik meegewogen; na 21 dagen telt alleen de huidige. Tijd op vakantie telt niet mee in de trend.

Een ultrasone sensor meet de bovenkant van het zout, dus een scheef oppervlak zie je terug in het niveau; strijk het zout glad na het bijvullen voor het beste resultaat.

## Upgraden

Vanaf 0.5: een daling van 10 punten of meer binnen het uur telt niet meer als verbruik. Meldingen voor bijna op en leeg wachten dan tot het niveau 6 uur stabiel is; zet de daling onder Geavanceerd op 0 voor het oude gedrag.

Vanaf 0.3: de meldingsschakelaars zijn één lijst geworden en de waarschuwingsdagen een number-entiteit; beide worden automatisch omgezet.

Vanaf 0.2:

- De twee velden voor meldingsactie en -doel zijn één lijst geworden; je instellingen worden automatisch omgezet.
- Status en prognose zijn nu vertaalde waarden (`good`, `low`, `available`, `learning`, ...) in plaats van vaste Engelse teksten. Automations die deze waarden vergelijken hebben de nieuwe waarden nodig. De entiteiten doen de SaltWatch-firmware niet meer na, dus saltwatch-card wordt niet meer ondersteund; gebruik de meegeleverde kaart.

## Met dank aan

De prognose-aanpak (dagwaarden, robuuste trend, bevestiging van bijvullen, leren over vullingen) volgt [SaltWatch](https://github.com/thomasgregg/saltwatch) van Thomas Gregg, dat hetzelfde doet op eigen hardware. Salt Monitor brengt het naar elke niveausensor in Home Assistant.

## Licentie

MIT
