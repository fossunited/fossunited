import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, now_datetime

from fossunited.chapters.doctype.foss_event_rsvp.foss_event_rsvp import create_rsvp
from fossunited.doctype_ids import RSVP_RESPONSE
from fossunited.tests.factories.foss_chapter_event_factory import FOSSChapterEventFactory
from fossunited.tests.factories.foss_chapter_factory import FOSSChapterFactory
from fossunited.tests.factories.foss_event_rsvp_factory import FOSSEventRSVPFactory
from fossunited.tests.factories.foss_event_rsvp_submission_factory import (
    FOSSEventRSVPSubmissionFactory,
)


class TestRSVPResponseUniqueness(FrappeTestCase):
    """One response per form and email, even when two requests arrive together (#1418)."""

    def setUp(self):
        self.chapter = FOSSChapterFactory.create()
        self.event = FOSSChapterEventFactory.create(
            chapter=self.chapter.name,
            event_start_date=add_days(now_datetime(), -1),
            event_end_date=add_days(now_datetime(), 3),
        )
        self.rsvp = FOSSEventRSVPFactory.create(event=self.event.name)

    def _responses(self, email):
        return frappe.db.count(
            RSVP_RESPONSE, {"linked_rsvp": self.rsvp.name, "email": email}
        )

    def test_the_unique_index_exists(self):
        indexes = frappe.db.sql(
            """
            select index_name, non_unique,
                group_concat(column_name order by seq_in_index) as columns
            from information_schema.statistics
            where table_schema = database()
                and table_name = 'tabFOSS Event RSVP Submission'
            group by index_name, non_unique
            """,
            as_dict=True,
        )
        unique_columns = [row.columns for row in indexes if not int(row.non_unique)]
        self.assertIn(
            "linked_rsvp,email",
            unique_columns,
            "the unique index on (linked_rsvp, email) is missing",
        )

    def test_a_second_response_for_the_same_email_is_refused(self):
        FOSSEventRSVPSubmissionFactory.create(
            linked_rsvp=self.rsvp.name, email="duplicate@example.com"
        )
        with self.assertRaises(frappe.ValidationError):
            FOSSEventRSVPSubmissionFactory.create(
                linked_rsvp=self.rsvp.name, email="duplicate@example.com"
            )
        self.assertEqual(self._responses("duplicate@example.com"), 1)

    def test_the_database_refuses_a_duplicate_written_past_the_validation(self):
        """A second request that passed before_insert still cannot land.

        db_insert() skips validate and before_insert, which is what a racing
        create_rsvp() call amounts to: it already passed deny_if_duplicate()
        before the first row was committed.
        """
        first = FOSSEventRSVPSubmissionFactory.create(
            linked_rsvp=self.rsvp.name, email="race@example.com"
        )
        duplicate = frappe.get_doc(
            {
                "doctype": RSVP_RESPONSE,
                "linked_rsvp": self.rsvp.name,
                "event": first.event,
                "chapter": first.chapter,
                "name1": "Second Request",
                "email": "race@example.com",
                "im_a": "FOSS Enthusiast",
                "status": "Accepted",
                "accept_coc": 1,
            }
        )
        with self.assertRaises(Exception) as caught:
            duplicate.db_insert()
        self.assertIn("Duplicate entry", str(caught.exception))
        self.assertEqual(self._responses("race@example.com"), 1)

    def test_create_rsvp_reports_the_duplicate_instead_of_failing(self):
        fields = {
            "linked_rsvp": self.rsvp.name,
            "name1": "Guest",
            "email": "guest@example.com",
            "im_a": "FOSS Enthusiast",
            "accept_coc": 1,
        }
        create_rsvp(frappe.as_json(fields))

        with self.assertRaises(frappe.ValidationError) as caught:
            create_rsvp(frappe.as_json(fields))
        self.assertIn("Already RSVP'd", str(caught.exception))
        self.assertEqual(self._responses("guest@example.com"), 1)

    def test_the_same_email_can_respond_to_a_different_form(self):
        other_rsvp = FOSSEventRSVPFactory.create(event=self.event.name)
        FOSSEventRSVPSubmissionFactory.create(
            linked_rsvp=self.rsvp.name, email="twice@example.com"
        )
        FOSSEventRSVPSubmissionFactory.create(
            linked_rsvp=other_rsvp.name, email="twice@example.com"
        )
        self.assertEqual(
            frappe.db.count(RSVP_RESPONSE, {"email": "twice@example.com"}), 2
        )
