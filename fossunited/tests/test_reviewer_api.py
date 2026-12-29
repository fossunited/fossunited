from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from fossunited.api.reviewer import get_events_by_open_cfp
from fossunited.tests.factories import (
    FOSSChapterEventFactory,
    FOSSChapterFactory,
    FOSSEventCFPFactory,
    FOSSEventCFPSubmissionFactory,
    UserFactory,
)
from fossunited.tests.factories.user_factory import get_foss_profile_id


class TestReviewerEvents(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.reviewer = self.create_reviewer()
        self.chapter = FOSSChapterFactory.create()

    def tearDown(self):
        frappe.set_user("Administrator")

    def create_reviewer(self):
        user = UserFactory.create("with_foss_website_user_role")
        user.add_roles("CFP Reviewer")
        return user.name

    def create_event(self):
        return FOSSChapterEventFactory.create(
            chapter=self.chapter.name,
            status="Live",
            is_published=1,
            event_start_date=frappe.utils.add_days(frappe.utils.now(), 5),
            event_end_date=frappe.utils.add_days(frappe.utils.now(), 6),
        )

    def create_event_with_proposals(self, reviewed_by):
        """Create an event with one proposal for each list of reviewers."""
        event = self.create_event()
        cfp = FOSSEventCFPFactory.create(event=event.name)
        for reviewers in reviewed_by:
            FOSSEventCFPSubmissionFactory.create(
                linked_cfp=cfp.name,
                reviews=[
                    {
                        "reviewer": reviewer,
                        "email": reviewer,
                        "reviewer_profile": get_foss_profile_id(reviewer),
                        "to_approve": "Yes",
                    }
                    for reviewer in reviewers
                ],
            )
        return event, cfp

    def get_events(self):
        frappe.set_user(self.reviewer)
        try:
            return {event["event"]: event for event in get_events_by_open_cfp()}
        finally:
            frappe.set_user("Administrator")

    def test_counts_only_the_reviewers_own_reviews(self):
        other = self.create_reviewer()
        event, cfp = self.create_event_with_proposals([[self.reviewer, other], [other], []])
        empty_event, _ = self.create_event_with_proposals([])

        events = self.get_events()

        result = events[event.name]
        self.assertEqual(result["cfp"], cfp.name)
        self.assertEqual(result["event_name"], event.event_name)
        self.assertEqual(result["chapter"], self.chapter.name)
        self.assertEqual(result["chapter_name"], self.chapter.chapter_name)
        self.assertEqual(result["chapter_type"], self.chapter.chapter_type)
        self.assertEqual(result["submission_count"], 3)
        self.assertEqual(result["reviewed_count"], 1)
        self.assertEqual(result["not_reviewed_count"], 2)

        self.assertEqual(events[empty_event.name]["submission_count"], 0)
        self.assertEqual(events[empty_event.name]["not_reviewed_count"], 0)

    def test_event_without_a_cfp_is_not_listed(self):
        event = self.create_event()
        self.assertNotIn(event.name, self.get_events())

    def test_event_without_a_chapter_is_listed(self):
        event, _ = self.create_event_with_proposals([[]])
        event.db_set("chapter", None)

        result = self.get_events()[event.name]

        self.assertIsNone(result["chapter_name"])
        self.assertEqual(result["submission_count"], 1)

    def test_only_reviewers_can_list_events(self):
        frappe.set_user(UserFactory.create("with_foss_website_user_role").name)
        with self.assertRaises(frappe.PermissionError):
            get_events_by_open_cfp()

    def query_count(self):
        sql = frappe.db.__class__.sql
        with patch.object(frappe.db.__class__, "sql", autospec=True, side_effect=sql) as spy:
            self.get_events()
        return spy.call_count

    def test_query_count_does_not_grow_with_events(self):
        self.create_event_with_proposals([[self.reviewer]])
        self.get_events()  # fill the caches
        with_one_event = self.query_count()

        for _ in range(3):
            self.create_event_with_proposals([[self.reviewer]])

        self.assertEqual(self.query_count(), with_one_event)
