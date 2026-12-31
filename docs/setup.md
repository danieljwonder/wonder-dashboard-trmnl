# Set up Wonder Dashboard

Complete the README demo first. Run the following commands from the project directory with the virtual environment active. The computer that runs Python needs to be awake for scheduled updates. The display does not run Python.

## 1. Make a private copy

```sh
work="$HOME/.wonder-dashboard"
(umask 077; cp -n example.json "$work/config.json")
chmod 600 "$work/config.json"
```

Edit that copy in a text editor. Keep the file, previews and any backups outside Git. Do not put a secret into the example file. The script checks file and directory permissions and rejects paths in a Git checkout.

## 2. Choose what to show

Use [example.json](../example.json) as a guide. JSON needs double quotes and no trailing commas.

| Field | What to enter |
|---|---|
| `timezone` | An IANA name such as `Europe/London`. Use the same timezone in TRMNL. |
| `town` | A short display label. A nickname is fine. |
| `runs` | `Mon` to `Sun`, each with two pairs: drop time and name, then pickup time and name. Omit days with no run. Use 24-hour times and short names. |
| `exceptions` | Dates in `YYYY-MM-DD` format mapped to a short message or a replacement pair of runs. At 18:00 the panel uses tomorrow’s exceptions. |
| `dinners` | Dates mapped to meal names. A dated entry takes priority over a calendar meal. Use `{}` to rely on the calendar. |
| `collection` | Choose a real first collection date and a non-empty list of labels. The list advances weekly, starting with the first label on that date. Collection day stays visible until midnight. |
| `quotes` | Short lines to rotate daily. Include attribution in the line. Use `[]` for a blank footer message. |
| `calendar_url` | Optional direct HTTPS link to a trusted, read-only `.ics` feed. Leave empty to skip. |
| `weather` | `null` to skip, or `[51.51, -0.12]` for central London. Use approximate latitude then longitude in decimal degrees. |
| `webhook` | Leave empty until you have checked your preview. |

### Calendar and meals

Choose a dedicated calendar with just the events you want to share. Copy its private subscription URL, not the sharing page. A `webcal://` subscription requires a working direct HTTPS equivalent. Redirects, interactive logins and feeds over 4 MB are not supported. Anyone with a bearer link may be able to read the feed.

The next five starts in a 31-day window appear in time order. Timed events disappear once started; all-day events remain on their start date. Floating times use the configured timezone. Recurring events are expanded locally. An event titled `Dinner: Vegetable curry` supplies that day’s meal instead of using an agenda row. Use one per day. No task manager is required.

### Weather

Open-Meteo receives the coordinates and timezone. The screen shows model estimates in °C, the next three days and the lowest hourly forecast from 18:00 up to but not including 08:00 local time. Before 08:00 the interval starts yesterday. A forecast of 3°C or below triggers a plant reminder, not a frost prediction. Missing overnight hours disable that forecast rather than silently overstating the low.

### Using MetService in New Zealand

Open-Meteo works in New Zealand without any code changes. If you want to use [MetService’s local models](https://data.metservice.com/), its [Point Forecast API](https://developer.metservice.com/docs/api-catalog/point-forecast-api/) offers hourly forecasts. This is a customisation, not a setting in `example.json`.

Start with `forecast()` in [dashboard.py](../dashboard.py). Keep its return fields so the templates still work. Use `Pacific/Auckland` for mainland New Zealand, convert timestamps to local time before grouping days and check the temperature units. Test the overnight low across both daylight saving changes, including a night with missing data.

The API requires a key. Check access terms and pricing before connecting. Keep the key outside Git and send it only to the MetService API in the `x-api-key` header. Use fictional responses while developing. If you switch providers, update the on-screen weather credit and README attribution too.

## 3. Check the data locally

```sh
python dashboard.py --config "$work/config.json"
python dashboard.py --config "$work/config.json" --preview "$work/check.html"
```

Open `check.html`. These commands read any enabled sources but do not contact the TRMNL webhook. Use a new filename for each preview. A preview contains private text, even when it looks like a screenshot. Shorten labels if an ellipsis hides something important.

## 4. Install on TRMNL

Check [which licence your display needs](../README.md#which-display) before you start. For the Seeed reTerminal E1001, follow the [BYOD setup steps](https://docs.trmnl.com/go/diy/byod) to claim the device and register its MAC address. Select the E1001 device model in your account. The OG dimensions below describe the layout, not the firmware to install.

1. In a TRMNL account with private plugin access, create a **Private Plugin** using **Webhook**. Leave pushed-data sharing off. Use the OG 800 × 480 full-screen layout, framework 3.4.6, dark mode off and **Remove Bleed Margin** on. The template adds its own inset.
2. Paste the contents of [shared.liquid](../templates/shared.liquid) into **Shared** and [full.liquid](../templates/full.liquid) into **Full**. Save both. Do not paste the local HTML or add screen wrappers. An empty preview before the first upload is normal.
3. Copy the plugin webhook URL into `webhook` in your private config. Keep it out of logs and shell history. Only direct HTTPS `/api/custom_plugins/…` endpoints on `trmnl.com` and `usetrmnl.com` are accepted.
4. Review the data boundary below, then send once:

```sh
python dashboard.py --config "$work/config.json" --send
```

5. Check the hosted preview, add the plugin to the device playlist and check the physical screen at its next refresh. A successful readback confirms stored fields, not rendering or a device wake.

**Data boundary:** TRMNL receives the prepared display fields, including event titles and times, household labels, school runs, dinner, collection, weather summary, quote and timestamp. It does not receive the calendar URL, coordinates, attendee lists or full calendar entries. Titles can themselves contain sensitive information. To disconnect, stop the schedule, remove the plugin and revoke any exposed links with their providers.

## 5. Schedule updates

For example, add this line to your user crontab after replacing both paths with absolute paths. Check the account’s webhook limits first. Set the schedule on one computer only.

```cron
*/30 * * * * /path/to/project/.venv/bin/python /path/to/project/dashboard.py --config "$HOME/.wonder-dashboard/config.json" --send
```

Remove that line to stop automatic updates. The footer is the local preparation time. If it stops advancing, check the scheduler, host connectivity and plugin playlist separately.

## Troubleshooting

- **Exit 0:** requested operation succeeded. Without `--send` there is no upload.
- **Exit 2 with a source warning:** the other panels still work. The unavailable source is labelled, not cached. Check the feed URL, timezone or coordinates. Invalid command options also return 2 with usage text.
- **Exit 1:** check JSON, permissions, output filename, HTTPS access and webhook settings. The script suppresses raw exceptions to protect URLs. A payload above 4,999 bytes is rejected.
- **Readback not confirmed:** check the hosted plugin first. A timeout can happen after a successful upload. The script sends once and checks stored fields immediately, then after 10 and 60 seconds. Do not blindly repeat the upload.
- **Preview differs from device:** check the framework version, bleed setting and Full tab. Local Python Liquid and browser fonts can differ from hosted rendering. Half screens and mashups are not supported.
