# Wonder Dashboard for TRMNL

Who’s doing pickup? What’s for dinner? Do the plants need covering tonight?

![Fictional Monday in Foxbridge: school runs, dinner, five upcoming events, weather and recycling](docs/demo.png)

One full-screen household planner for the **800 × 480 TRMNL OG**. The picture is a local render with fictional data. The school run switches to tomorrow at 6 pm, while dinner stays on tonight. An alternating collection schedule and a short daily quote round out the screen.

A Python script prepares the display fields. A hosted TRMNL private plugin renders them using two Liquid templates. No AI service is needed. A calendar and weather are optional.

## Try it without a device

On macOS or Linux, open a terminal in this repository with Python 3.12 or newer installed:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p "$HOME/.wonder-dashboard"
chmod 700 "$HOME/.wonder-dashboard"
python dashboard.py --preview "$HOME/.wonder-dashboard/demo.html"
```

Open `demo.html` in a browser. The demo uses a fixed date, no accounts and no webhook. It downloads the official [TRMNL 3.4.6 stylesheet](https://raw.githubusercontent.com/usetrmnl/trmnl-framework/main/public/css/3.4.6/plugins.css) from GitHub and checks its SHA-256. For offline previews, save that file and add `--css /path/to/plugins.css`. Previews use system fonts and never overwrite an existing file.

## Put it on a display

[Follow the setup guide](docs/setup.md) to create a private configuration, connect a read-only iCalendar feed, add a forecast, install the templates and schedule updates. Start with a calendar created specifically for the display. **Event titles are visible on the device and sent to TRMNL** when you publish.

## Change the layout

- [Shared](templates/shared.liquid) controls typography, spacing and contrast.
- [Full](templates/full.liquid) controls what appears on screen. Keep the `escape` filters on dynamic fields.
- [dashboard.py](dashboard.py) prepares the data. To change providers, return the same fields from `agenda()` or `forecast()` rather than sending whole provider responses.
- Run `python -m unittest -v` for offline checks. Test long titles, a weekend and a cold night in the hosted preview before relying on a modified layout.

Weather data: [Open-Meteo](https://open-meteo.com/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Temperatures are rounded and hourly forecasts are summarised locally. Check [API terms](https://open-meteo.com/en/terms) for your use. This project targets the free, non-commercial endpoint.
