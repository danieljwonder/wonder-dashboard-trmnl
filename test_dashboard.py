import json
import unittest
from unittest.mock import patch

import dashboard as d


class Dashboard(unittest.TestCase):
    def setUp(self):
        self.c = json.loads((d.ROOT / "example.json").read_text())
        self.now = d.datetime(2027, 3, 15, 8, tzinfo=d.ZoneInfo("Europe/London"))

    def test_rollover(self):
        for hour, expected in [(17, "Drop"), (18, "Tomorrow Drop")]:
            m = d.model(self.c, self.now.replace(hour=hour))
            self.assertEqual(m["school"]["legs"][0]["label"], expected)
            self.assertEqual(m["tonight"], self.c["dinners"]["2027-03-15"])

    def test_exception(self):
        self.c["exceptions"]["2027-03-16"] = "Closed"
        self.assertEqual(
            d.model(self.c, self.now.replace(hour=18))["school"]["note"], "Closed"
        )

    def test_rotation(self):
        today = d.model(self.c, self.now)
        self.assertNotEqual(today["quote"], d.model(self.c, self.now + d.DAY)["quote"])
        self.assertEqual(today["bins"]["what"], "Recycling")
        self.assertEqual(
            d.model(self.c, self.now + 3 * d.DAY)["bins"]["what"], "General waste"
        )

    def test_calendar(self):
        raw = b"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:one
DTSTART:20270315T100000Z
RRULE:FREQ=DAILY;COUNT=10
SUMMARY:Walk
LOCATION:Not for display
END:VEVENT
BEGIN:VEVENT
UID:two
DTSTART;VALUE=DATE:20270315
SUMMARY:Dinner: Soup
END:VEVENT
END:VCALENDAR"""
        self.c.update(calendar_url="https://example.invalid/feed", dinners={})
        with patch.object(d, "fetch", return_value=raw):
            m = d.model(self.c, self.now)
        self.assertEqual(len(m["events"]), 5)
        self.assertEqual(m["tonight"], "Soup")
        self.assertNotIn("Not for display", str(m))
        self.assertNotIn("example.invalid", str(m))

    def test_failures(self):
        self.c.update(weather=[0, 0], calendar_url="https://example.invalid/feed")
        with patch.object(d, "fetch", side_effect=TimeoutError("private")):
            m = d.model(self.c, self.now)
        self.assertTrue(m["calendar_stale"])
        self.assertIn("Weather unavailable", m["warning"])
        self.assertNotIn("private", str(m))

    def test_overnight_dst(self):
        now = self.now.replace(day=27, hour=20)
        days = [int((now.replace(hour=0) + i * d.DAY).timestamp()) for i in range(4)]
        start = int(now.replace(hour=18).timestamp())
        times = list(range(start, start + 13 * 3600, 3600))
        data = dict(
            current=dict(time=now.timestamp(), temperature_2m=7, weather_code=2),
            daily=dict(
                time=days,
                temperature_2m_min=[1] * 4,
                temperature_2m_max=[12] * 4,
                weather_code=[0] * 4,
            ),
            hourly=dict(time=times, temperature_2m=[8] * 12 + [2]),
        )
        with patch.object(d, "fetch", return_value=json.dumps(data)):
            self.assertTrue(d.forecast([0, 0], now)["advisory"])
        times.pop()
        data["hourly"]["temperature_2m"].pop()
        with (
            patch.object(d, "fetch", return_value=json.dumps(data)),
            self.assertRaises(KeyError),
        ):
            d.forecast([0, 0], now)

    def test_escape(self):
        self.c["town"] = "<img>"
        template = d.liquid.Environment(
            loader=d.liquid.FileSystemLoader(d.ROOT / "templates")
        ).get_template("full.liquid")
        self.assertIn("&lt;img&gt;", template.render(d.model(self.c, self.now)))

    def test_path(self):
        with self.assertRaises(ValueError):
            d.private(d.ROOT / "example.json")

    def test_webhook_guard(self):
        with self.assertRaises(ValueError):
            d.publish("https://example.invalid/api/custom_plugins/demo", {}, b"")

    def test_lost_response(self):
        url = "https://trmnl.com/api/custom_plugins/" + "demo"
        with (
            patch.object(
                d,
                "fetch",
                side_effect=[TimeoutError(), b"{}", b'{"merge_variables":{"a":1}}'],
            ) as f,
            patch.object(d.time, "sleep"),
        ):
            d.publish(url, {"a": 1}, b"demo")
            self.assertEqual([len(c.args) for c in f.call_args_list], [2, 1, 1])
