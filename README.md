# Wonder Dashboard for TRMNL

Who’s doing pickup? What’s for dinner? Do the plants need covering tonight?

![Fictional Monday in Foxbridge: school runs, dinner, five upcoming events, weather and recycling](docs/demo.png)

One full-screen household planner for the **800 × 480 TRMNL OG**. The picture is a local render with fictional data. The school run switches to tomorrow at 6 pm, while dinner stays on tonight. An alternating collection schedule and a short daily quote round out the screen.

A Python script prepares the display fields. A hosted TRMNL private plugin renders them using two Liquid templates. No AI service is needed. A calendar and weather are optional.

## Which display?

I use a [Seeed Studio reTerminal E1001](https://www.seeedstudio.com/reTerminal-E1001-p-6534.html). It has the same 7.5-inch, 800 × 480 screen format as the [TRMNL OG](https://shop.trmnl.com/products/trmnl), so the same layout fits both.

- **TRMNL OG:** Check whether you already have [Developer Edition](https://shop.trmnl.com/products/developer-edition). You need private plugin access for this dashboard.
- **Seeed E1001:** Follow [Seeed’s TRMNL firmware guide](https://wiki.seeedstudio.com/reterminal_e10xx_trmnl/). To use TRMNL’s hosted service, you’ll need a [BYOD licence](https://shop.trmnl.com/products/byod). It’s a one-time purchase per device and [includes private plugin access](https://docs.trmnl.com/go/diy/byod). You don’t need to buy Developer Edition as well.

You can try the local preview without buying hardware or a licence.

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

## Make it yours

What do you find yourself asking every morning? Start there. If nobody in your house does a school run, give that space to the next bus, the tide times or whose turn it is to walk the dog.

Feel free to give this repo to your coding agent and ask it to remix the dashboard. Here’s a prompt to get started:

> Read the README and run the demo. Ask me what I want to know at a glance, what I’d happily leave off the screen and where that information comes from. Then adapt the dashboard in a local copy. Use fictional data, run the tests and show me an 800 × 480 preview before connecting any accounts or sending anything to TRMNL.

Share the repo, not your private config, calendar link or webhook.

In New Zealand? The dashboard uses Open-Meteo out of the box. If you’d prefer a local forecast model, [here’s where to start with MetService](docs/setup.md#using-metservice-in-new-zealand).

### Where to make changes

- [Shared](templates/shared.liquid) controls typography, spacing and contrast.
- [Full](templates/full.liquid) controls what appears on screen. Keep the `escape` filters on dynamic fields.
- [dashboard.py](dashboard.py) prepares the data. To change providers, return the same fields from `agenda()` or `forecast()` rather than sending whole provider responses.
- Run `python -m unittest -v` for offline checks. Test long titles, a weekend and a cold night in the hosted preview before relying on a modified layout.

Weather data: [Open-Meteo](https://open-meteo.com/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Temperatures are rounded and hourly forecasts are summarised locally. Check [API terms](https://open-meteo.com/en/terms) for your use. This project targets the free, non-commercial endpoint.
