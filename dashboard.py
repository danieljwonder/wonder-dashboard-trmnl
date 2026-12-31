"""Wonder Dashboard: a read-only household planner for TRMNL OG."""

import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo

import liquid
import recurring_ical_events
from icalendar import Calendar

ROOT = Path(__file__).resolve().parent
CSS = "https://raw.githubusercontent.com/usetrmnl/trmnl-framework/main/public/css/3.4.6/plugins.css"
DIGEST = "3136fb2569c544a17a8ddce196c0058b53f46c3e1e0c1458c87441bc0ffb6f4a"
DAY = timedelta(days=1)


def short(text, size):
    text = " ".join(str(text).split())
    return text if len(text) <= size else text[: size - 1] + "…"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url, body=None):
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username is not None:
        raise ValueError("Expected HTTPS")
    headers = {"User-Agent": "WonderTRMNL/0.1"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    with build_opener(NoRedirect()).open(Request(url, body, headers), timeout=12) as r:
        limit = 21000000 if url == CSS else 4000000
        data = r.read(limit + 1)
        if len(data) > limit:
            raise ValueError("Response too large")
        return data


def agenda(raw, now):
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    events = recurring_ical_events.of(Calendar.from_ical(raw)).between(
        start, start + 31 * DAY
    )
    rows, meal = [], None
    for event in events:
        if event.get("STATUS") == "CANCELLED":
            continue
        dt = event.decoded("DTSTART")
        timed = isinstance(dt, datetime)
        if not timed:
            dt = datetime.combine(dt, datetime.min.time())
        dt = dt.astimezone(now.tzinfo) if dt.tzinfo else dt.replace(tzinfo=now.tzinfo)
        title = str(event.get("SUMMARY", "Busy"))
        if title.lower().startswith("dinner:"):
            if dt.date() == now.date():
                meal = title[7:].strip()
        elif dt >= (now if timed else start):
            rows.append((dt, title, timed))
    return sorted(rows)[:5], meal


def condition(code):
    if code <= 3:
        return ["Clear", "Fair", "Part cloudy", "Cloudy"][code]
    if code in (45, 48):
        return "Fog"
    if code in (85, 86) or 71 <= code <= 77:
        return "Snow"
    return "Storms" if code >= 95 else "Rain"


def forecast(coords, now):
    params = dict(
        latitude=float(coords[0]),
        longitude=float(coords[1]),
        timezone=str(now.tzinfo),
        current="temperature_2m,weather_code",
        hourly="temperature_2m",
        timeformat="unixtime",
        daily="temperature_2m_min,temperature_2m_max,weather_code",
        forecast_days=4,
        past_days=1,
    )
    data = json.loads(
        fetch("https://api.open-meteo.com/v1/forecast?" + urlencode(params))
    )
    current, daily, hours = (data[k] for k in ("current", "daily", "hourly"))
    if abs(current["time"] - now.timestamp()) > 5400:
        raise ValueError("Old forecast")
    evening = now.replace(hour=18, minute=0, second=0, microsecond=0) - DAY * (
        now.hour < 8
    )
    morning = evening + timedelta(hours=14)
    series = dict(zip(hours["time"], hours["temperature_2m"], strict=True))
    low = min(
        series[t]
        for t in range(int(evening.timestamp()), int(morning.timestamp()), 3600)
    )
    days = []
    for i, stamp in enumerate(daily["time"]):
        dt = datetime.fromtimestamp(stamp, now.tzinfo)
        if dt.date() > now.date():
            days.append(
                dict(
                    day=dt.strftime("%a"),
                    high=round(daily["temperature_2m_max"][i]),
                    low=round(daily["temperature_2m_min"][i]),
                    summary=condition(daily["weather_code"][i]),
                )
            )
    if len(days) != 3:
        raise ValueError("Incomplete forecast")
    return dict(
        temp=round(current["temperature_2m"]),
        summary=condition(current["weather_code"]),
        freshness="Model forecast · Open-Meteo",
        overnight=f"Overnight low {round(low)}°",
        advisory=low <= 3,
        forecast=days,
    )


def model(c, now, demo=False):
    today = now.date()
    target = today + DAY * (now.hour >= 18)
    plan = c["exceptions"].get(
        str(target), c["runs"].get(target.strftime("%a"), "No school run")
    )
    school = dict(note=short(plan, 25), legs=[])
    if isinstance(plan, list):
        school["note"] = "Date override" if str(target) in c["exceptions"] else ""
        for label, (clock, who) in zip(("Drop", "Pickup"), plan, strict=True):
            school["legs"].append(
                dict(
                    label=("Tomorrow " if target != today else "") + label,
                    time=short(clock, 5),
                    adult=short(who, 8),
                )
            )
    first = date.fromisoformat(c["collection"]["first"])
    week = max(0, ((today - first).days + 6) // 7)
    cycle = c["collection"]["cycle"]
    bins = dict(
        when=(first + week * 7 * DAY).strftime("Collection · %a %d %b"),
        what=short(cycle[week % len(cycle)], 22),
    )
    rows, meal, issues = [], None, []
    weather = dict(
        temp="–",
        summary="Weather off",
        freshness="",
        overnight="No overnight data",
        advisory=False,
        forecast=[],
    )
    if demo:
        rows = [
            (now + timedelta(days=d, hours=h), name, True)
            for d, h, name in [
                (0, 8, "Library visit"),
                (1, 2, "Bike repair"),
                (2, 9, "Choir practice"),
                (4, 10, "Pizza night"),
                (5, 1, "Farmers’ market"),
            ]
        ]
        weather.update(
            temp=12,
            summary="Partly cloudy",
            freshness="Illustrative forecast",
            overnight="Overnight low 5°",
            forecast=[
                dict(day=day, high=hi, low=lo, summary=desc)
                for day, hi, lo, desc in [
                    ("Tue", 14, 7, "Rain"),
                    ("Wed", 15, 6, "Fair"),
                    ("Thu", 17, 8, "Clear"),
                ]
            ],
        )
    else:
        if c.get("calendar_url"):
            try:
                rows, meal = agenda(fetch(c["calendar_url"]), now)
            except Exception:
                issues.append("Calendar unavailable")
        if c.get("weather") is not None:
            try:
                weather = forecast(c["weather"], now)
            except Exception:
                weather["summary"] = "Weather unavailable"
                issues.append("Weather unavailable")
    events = [
        dict(
            day=dt.strftime("%a"),
            date=dt.strftime("%d %b"),
            today=dt.date() == today,
            name=short(title, 40),
            time=dt.strftime("%H:%M") if timed else "All day",
        )
        for dt, title, timed in rows
    ]
    quotes = c.get("quotes") or [""]
    return dict(
        date=now.strftime("%A %d %B"),
        town=short(c["town"], 20),
        school=school,
        bins=bins,
        tonight=short(c["dinners"].get(str(today)) or meal or "No meal planned", 45),
        events=events,
        calendar_stale="Calendar unavailable" in issues,
        weather=weather,
        source="Demo" if demo else "Prepared locally",
        warning=" · ".join(issues),
        quote=short(quotes[today.toordinal() % len(quotes)], 65),
        updated=now.strftime("%d %b %H:%M"),
    )


def private(path):
    path = Path(path).expanduser().resolve()
    if path.is_relative_to(ROOT) or any((p / ".git").exists() for p in path.parents):
        raise ValueError("Outside Git only")
    if path.parent.stat().st_mode & 0o077 or (
        path.exists() and path.stat().st_mode & 0o077
    ):
        raise ValueError("Private permissions required")
    return path


def preview(m, css):
    if hashlib.sha256(css).hexdigest() != DIGEST:
        raise ValueError("Unexpected CSS")
    markup = "".join(
        liquid.Environment(loader=liquid.FileSystemLoader(ROOT / "templates"))
        .get_template(name)
        .render(m)
        for name in ("shared.liquid", "full.liquid")
    )
    # The preview uses system fonts; omit the framework's remote font declarations.
    styles = re.sub(r"@font-face\s*\{[^}]*\}", "", css.decode())
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" '
        "content=\"default-src 'none';style-src 'unsafe-inline'\"><title>Wonder Dashboard</title><style>"
        + styles
        + 'html,body{margin:0;width:800px;height:480px;background:white}</style><body class="trmnl">'
        '<div class="screen screen--og screen--no-bleed"><div class="view view--full">'
        + markup
        + "</div></div></body></html>"
    )


def publish(url, m, body):
    if not re.fullmatch(
        r"https://(?:use)?trmnl\.com/api/custom_plugins/[a-zA-Z0-9_-]+", url
    ):
        raise ValueError("Invalid webhook")
    try:
        fetch(url, body)
    except Exception:
        pass  # A lost response does not imply a lost write. Never repeat the POST.
    for delay in (0, 10, 50):
        time.sleep(delay)
        try:
            if json.loads(fetch(url)).get("merge_variables") == m:
                return
        except Exception:
            continue
    raise RuntimeError("Readback not confirmed")


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config")
    parser.add_argument("--css", help="Offline framework stylesheet")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview", help="New HTML file in a private directory")
    mode.add_argument("--send", action="store_true")
    args = parser.parse_args()
    if args.send and not args.config:
        parser.error("Sending requires --config")
    c = json.loads(
        (private(args.config) if args.config else ROOT / "example.json").read_text()
    )
    zone = ZoneInfo(c["timezone"])
    now = (
        datetime.now(zone) if args.config else datetime(2027, 3, 15, 8, 0, tzinfo=zone)
    )
    m = model(c, now, not args.config)
    body = json.dumps(
        {"merge_variables": m}, ensure_ascii=False, separators=(",", ":")
    ).encode()
    if len(body) > 4999:
        raise ValueError("Display data too large")
    if args.preview:
        html = preview(m, Path(args.css).read_bytes() if args.css else fetch(CSS))
        with private(args.preview).open("x") as out:
            out.write(html)
        print("Local preview created.")
    elif args.send:
        publish(c["webhook"], m, body)
        print("TRMNL stored the display fields.")
    else:
        print("Dry run:", len(body), "bytes. Nothing sent to TRMNL.")
    if m["warning"]:
        print(m["warning"], file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        sys.exit(
            "Dashboard failed: "
            + type(exc).__name__
            + ". Check configuration, permissions and connectivity."
        )
