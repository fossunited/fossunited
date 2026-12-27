from datetime import date

import frappe
from frappe.tests.utils import FrappeTestCase
from ics import Calendar
from ics.utils import unescape_string

from fossunited.api.schedule import _format_content


class TestScheduleIcs(FrappeTestCase):
    def test_calendar_description_stays_on_one_line(self):
        """A line break in the description must not start a new calendar property."""
        meta = {
            "Location": "Tech Hub, Pune",
            "Description": "First line\r\nATTACH:https://example.invalid; second line",
        }
        session = frappe._dict(
            title="Opening",
            scheduled_date=date(2030, 1, 5),
            start_time="10:00",
            end_time="11:00",
            hall="Main Hall",
            category="Talk",
            speakers_list=[],
        )

        content = _format_content("ics", frappe._dict(event_name="Meetup"), [session], meta)

        lines = content.splitlines()
        self.assertFalse([line for line in lines if line.startswith(("Description", "ATTACH"))])
        [description] = [line for line in lines if line.startswith("X-WR-CALDESC:")]
        self.assertEqual(
            unescape_string(description.removeprefix("X-WR-CALDESC:")),
            "Location: Tech Hub, Pune\nDescription: First line\r\n"
            "ATTACH:https://example.invalid; second line",
        )
        self.assertEqual(len(Calendar(content).events), 1)
