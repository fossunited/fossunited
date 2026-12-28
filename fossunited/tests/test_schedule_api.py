import frappe
from frappe.tests.utils import FrappeTestCase

from fossunited.api.schedule import get_event_schedule
from fossunited.tests.factories import FOSSChapterEventFactory


class TestEventScheduleVisibility(FrappeTestCase):
    def setUp(self):
        self.event = FOSSChapterEventFactory.create(
            show_schedule=0,
            event_schedule=[
                {
                    "title": "Opening Note",
                    "category": "Opening Note",
                    "hall": "Main Hall",
                    "scheduled_date": frappe.utils.add_days(frappe.utils.today(), 1),
                    "start_time": "10:00:00",
                    "end_time": "10:30:00",
                }
            ],
        )

    def tearDown(self):
        frappe.db.rollback()

    def test_hidden_schedule_returns_empty(self):
        self.assertEqual(get_event_schedule(self.event.name), {})

    def test_case_variant_doctype_rejected(self):
        with self.assertRaises(frappe.ValidationError):
            get_event_schedule(self.event.name, "foss chapter event")

    def test_shown_schedule_returns_sessions(self):
        self.event.db_set("show_schedule", 1)
        schedule = get_event_schedule(self.event.name)
        sessions = [s for halls in schedule.values() for items in halls.values() for s in items]
        self.assertEqual([s["title"] for s in sessions], ["Opening Note"])


class TestScheduleRowSpeakers(FrappeTestCase):
    def setUp(self):
        self.row = {
            "title": "Invited Talk",
            "category": "Invited Talk",
            "hall": "Main Hall",
            "scheduled_date": frappe.utils.add_days(frappe.utils.today(), 1),
            "start_time": "11:00:00",
            "end_time": "11:30:00",
        }

    def tearDown(self):
        frappe.db.rollback()

    def test_row_speakers_mapped_to_cfp_speaker_shape(self):
        speakers = {
            "speakers": [{"name": "Ada", "organization": "FOSS United", "image": "/a.png"}]
        }
        event = FOSSChapterEventFactory.create(
            show_schedule=1,
            event_schedule=[{**self.row, "speakers": frappe.as_json(speakers)}],
        )
        sessions = [
            s
            for halls in get_event_schedule(event.name).values()
            for items in halls.values()
            for s in items
        ]
        speaker = sessions[0]["cfp_speakers"][0]
        self.assertEqual(speaker["full_name"], "Ada")
        self.assertEqual(speaker["organization"], "FOSS United")
        self.assertEqual(speaker["photo"], "/a.png")

    def test_invalid_speakers_json_rejected_on_save(self):
        with self.assertRaises(frappe.ValidationError):
            FOSSChapterEventFactory.create(
                event_schedule=[{**self.row, "speakers": "{not json"}],
            )

    def test_javascript_image_url_rejected_on_save(self):
        speakers = {"speakers": [{"name": "Ada", "image": "javascript:alert(1)"}]}
        with self.assertRaises(frappe.ValidationError):
            FOSSChapterEventFactory.create(
                event_schedule=[{**self.row, "speakers": frappe.as_json(speakers)}],
            )
