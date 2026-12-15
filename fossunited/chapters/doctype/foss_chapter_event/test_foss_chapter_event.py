from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_to_date, now_datetime

from fossunited.doctype_ids import (
    CAMPAIGN,
    CHAPTER,
    EMAIL_GROUP,
    EMAIL_MEMBER,
    EVENT,
    EVENT_CFP,
    EVENT_VOLUNTEER,
    FOSS_UNITED_TEAM,
    PROPOSAL,
    USER_PROFILE,
)
from fossunited.tests.factories import (
    FOSSChapterEventFactory,
    FOSSChapterFactory,
    FOSSEventCFPFactory,
    FOSSEventCFPSubmissionFactory,
    FOSSUnitedTeamFactory,
    UserFactory,
    get_foss_profile_id,
)
from fossunited.utils.notifications import send_event_feedback_request

ENQUEUE_PATH = "fossunited.chapters.doctype.foss_chapter_event.foss_chapter_event.frappe.enqueue"
NEWSLETTER_SEND_PATH = "newsletter.newsletter.doctype.newsletter.newsletter.Newsletter.send_emails"


class TestFOSSChapterEvent(FrappeTestCase):
    def setUp(self):
        self.chapter = FOSSChapterFactory.create("with_members")
        self.event = FOSSChapterEventFactory.create(chapter=self.chapter.name)

    def tearDown(self):
        frappe.delete_doc(EVENT, self.event.name, force=True)
        frappe.delete_doc(CHAPTER, self.chapter.name, force=True)

    def test_members_are_added_to_event(self):
        for member in self.chapter.chapter_members:
            self.assertTrue(
                frappe.db.exists(
                    EVENT_VOLUNTEER,
                    {
                        "parent": self.event.name,
                        "member": member.chapter_member,
                    },
                )
            )

    def test_staff_resolved_against_event_date_not_today(self):
        """Staff split must use the event's own date, not today. A member who
        only became staff after this past event ran should show as a plain
        volunteer for it, even though they ARE staff as of today.

        joined_on is placed between the event date and today on purpose: a
        buggy "resolve against today" implementation would wrongly say
        is_staff=True here (joined_on is before today), while the correct
        "resolve against the event's date" implementation says False
        (joined_on is after the event). If both dates were in the future (as
        the factory's own default event is), the two implementations can't
        be told apart -- this needs a genuinely past event.
        """
        past_event = FOSSChapterEventFactory.create("with_past_dates", chapter=self.chapter.name)
        past_event.reload()
        staff_profile = past_event.event_members[0].member
        team_row = FOSSUnitedTeamFactory.create(
            foss_user_profile=staff_profile,
            org_role="Full-Time",
            joined_on=frappe.utils.add_days(frappe.utils.today(), -3),
        )
        try:
            context = frappe._dict()
            past_event.get_context(context)

            staff_profiles = {m["route"] for m in context.staff}
            volunteer_profiles = {m["route"] for m in context.volunteers}
            member_route = frappe.db.get_value(USER_PROFILE, staff_profile, "route")

            self.assertNotIn(member_route, staff_profiles)
            self.assertIn(member_route, volunteer_profiles)
        finally:
            frappe.delete_doc(FOSS_UNITED_TEAM, team_row.name, force=True)
            frappe.delete_doc(EVENT, past_event.name, force=True)

    def test_unique_event_slug(self):
        """Slugs must be unique within a chapter but reusable across chapters."""
        existing_permalink = self.event.event_permalink

        # Same chapter, same slug → should fail
        with self.assertRaises(frappe.exceptions.ValidationError):
            FOSSChapterEventFactory.create(
                chapter=self.chapter.name, event_permalink=existing_permalink
            )

        # Different chapter, same slug → should succeed
        other_chapter = FOSSChapterFactory.create()
        try:
            FOSSChapterEventFactory.create(
                chapter=other_chapter.name, event_permalink=existing_permalink
            )
            # Same chapter, different slug → should succeed
            FOSSChapterEventFactory.create(chapter=self.chapter.name)
        finally:
            frappe.delete_doc(CHAPTER, other_chapter.name, force=True)

    def test_email_groups_are_created_on_event_insert(self):
        expected_group_types = [
            "Event Participants",
            "CFP Proposers",
            "Accepted Proposers",
            "Rejected Proposers",
        ]

        for group_type in expected_group_types:
            self.assertTrue(
                frappe.db.exists(
                    "Email Group",
                    {
                        "group_type": group_type,
                        "reference_document": self.event.name,
                        "document_type": EVENT,
                    },
                ),
                msg=f"Email Group '{group_type}' not created for event {self.event.name}",
            )

        frappe.db.delete(
            "Email Group",
            {
                "reference_document": self.event.name,
                "document_type": EVENT,
            },
        )

    def test_map_link_extracts_coordinates(self):
        map_link = "https://maps.google.com/?q=12.9716,77.5946"
        event = FOSSChapterEventFactory.create(
            "with_map_link", chapter=self.chapter.name, map_link=map_link
        )

        self.assertIsNotNone(event.map_coordinate)
        self.assertEqual(event.map_coordinate, "12.9716,77.5946")
        frappe.delete_doc(EVENT, event.name, force=True)

    def test_map_link_updates_coordinates(self):
        event = FOSSChapterEventFactory.create(
            "with_map_link",
            chapter=self.chapter.name,
            map_link="https://osmapp.org/node/abcdedfg/#69/12.9716/77.5946",
        )
        initial_coordinate = event.map_coordinate

        event = frappe.get_doc(EVENT, event.name)
        event.map_link = "https://maps.google.com/?q=69.007,420.911"
        event.save()

        self.assertEqual(initial_coordinate, "12.9716,77.5946")
        self.assertEqual(event.map_coordinate, "69.007,420.911")
        frappe.delete_doc(EVENT, event.name, force=True)

    def test_event_without_map_link_has_no_coordinates(self):
        event = FOSSChapterEventFactory.create(chapter=self.chapter.name)
        self.assertIsNone(event.map_coordinate)
        frappe.delete_doc(EVENT, event.name, force=True)

    def test_invalid_map_link_sets_none(self):
        event = FOSSChapterEventFactory.create(
            "with_map_link",
            chapter=self.chapter.name,
            map_link="https://invalid-url.com",
        )
        self.assertIsNone(event.map_coordinate)
        frappe.delete_doc(EVENT, event.name, force=True)

    def test_get_speakers_merges_by_identity_and_handles_edge_cases(self):
        """One speaker can have 2+ approved talks for this event -- get_speakers() must
        show one card per person: merge by linked profile first, else by email+name
        together (a reused email alone must NOT merge two different people), drop
        speakers from non-approved submissions entirely, and hide the whole list
        when the CFP form has anonymise_proposals."""
        cfp = FOSSEventCFPFactory.create(event=self.event.name, anonymise_proposals=0)
        linked_user = UserFactory.create(first_name="Don", last_name="Quixote")
        profile_id = get_foss_profile_id(linked_user.name)

        def speaker(full_name, email, profile=None):
            row = {"full_name": full_name, "email": email, "designation": "Speaker"}
            if profile:
                row["linked_user"] = profile
            return row

        def submit(speaker_row, status="Approved"):
            return FOSSEventCFPSubmissionFactory.create(
                linked_cfp=cfp.name,
                event=self.event.name,
                status=status,
                speakers=[speaker_row],
            )

        submissions = [
            # Same linked profile across two talks -> one card, two talks.
            submit(speaker("Don Quixote", "don@test.com", profile_id)),
            submit(speaker("Don Quixote", "don@test.com", profile_id)),
            # No profile, but same email AND same name across two talks -> one card, two talks.
            submit(speaker("Bob Volunteer", "shared@test.com")),
            submit(speaker("Bob Volunteer", "shared@test.com")),
            # Shared email, DIFFERENT name, no profile -> must stay its own card
            # (regression guard: a reused email alone is not a safe identity key).
            submit(speaker("Charlie Other", "shared@test.com")),
            # Rejected submission -> must not appear at all.
            submit(speaker("Dave Hidden", "dave@test.com"), status="Rejected"),
        ]

        try:
            speakers = {s["full_name"]: s for s in self.event.get_speakers()}

            self.assertEqual(len(speakers), 3)
            self.assertEqual(len(speakers["Don Quixote"]["talks"]), 2)
            self.assertEqual(len(speakers["Bob Volunteer"]["talks"]), 2)
            self.assertEqual(len(speakers["Charlie Other"]["talks"]), 1)
            self.assertNotIn("Dave Hidden", speakers)

            frappe.db.set_value(EVENT_CFP, cfp.name, "anonymise_proposals", 1)
            self.assertEqual(self.event.get_speakers(), [])
        finally:
            for submission in submissions:
                frappe.delete_doc(PROPOSAL, submission.name, force=True)
            frappe.delete_doc(EVENT_CFP, cfp.name, force=True)
            frappe.delete_doc(USER_PROFILE, profile_id, force=True)
            frappe.delete_doc("User", linked_user.name, force=True)

    def test_cfp_status_block_hides_past_deadline_even_if_status_still_live(self):
        """status="Live" is only flipped to "Closed" lazily, by the dashboard CFP
        route. A page that reads the raw status field (like this one) must also
        check the deadline itself, or it shows a stale "open for submissions"
        badge after the deadline has passed but before that lazy flip ran."""
        cfp = FOSSEventCFPFactory.create(
            event=self.event.name,
            status="Live",
            deadline=add_to_date(now_datetime(), days=-1),
        )
        try:
            self.assertFalse(self.event.get_cfp_status_block()["is_published"])
        finally:
            frappe.delete_doc(EVENT_CFP, cfp.name, force=True)


class TestFeedbackEmail(FrappeTestCase):
    def setUp(self):
        self.chapter = FOSSChapterFactory.create()
        self.event = FOSSChapterEventFactory.create("with_past_dates", chapter=self.chapter.name)

    def tearDown(self):
        frappe.delete_doc(EVENT, self.event.name, force=True)
        frappe.delete_doc(CHAPTER, self.chapter.name, force=True)

    def _add_to_email_group(self, group_type, email):
        group = frappe.db.get_value(
            EMAIL_GROUP,
            {"reference_document": self.event.name, "group_type": group_type},
            "name",
        )
        frappe.get_doc({"doctype": EMAIL_MEMBER, "email_group": group, "email": email}).insert(
            ignore_permissions=True
        )

    @patch(ENQUEUE_PATH)
    def test_concluding_past_event_enqueues_feedback(self, mock_enqueue):
        event = frappe.get_doc(EVENT, self.event.name)
        event.status = "Concluded"
        event.save()

        mock_enqueue.assert_called_once_with(
            "fossunited.utils.notifications.send_event_feedback_request",
            event_id=self.event.name,
            queue="long",
            enqueue_after_commit=True,
        )

    @patch(ENQUEUE_PATH)
    def test_conclude_events_scheduler_enqueues_feedback(self, mock_enqueue):
        from fossunited.scheduled_tasks import conclude_events

        conclude_events()

        matching = [
            c for c in mock_enqueue.call_args_list if c.kwargs.get("event_id") == self.event.name
        ]
        self.assertEqual(len(matching), 1)
        self.assertEqual(
            matching[0].args[0],
            "fossunited.utils.notifications.send_event_feedback_request",
        )

    @patch(ENQUEUE_PATH)
    def test_no_enqueue_if_feedback_already_sent(self, mock_enqueue):
        frappe.db.set_value(EVENT, self.event.name, "feedback_sent", 1)
        event = frappe.get_doc(EVENT, self.event.name)
        event.status = "Concluded"
        event.save()

        mock_enqueue.assert_not_called()

    @patch(NEWSLETTER_SEND_PATH)
    def test_creates_campaign_when_participants_exist(self, mock_send):
        self._add_to_email_group("Event Participants", "participant@test.com")

        send_event_feedback_request(self.event.name)

        mock_send.assert_called_once()
        self.assertTrue(frappe.db.exists(CAMPAIGN, {"reference_document": self.event.name}))

    @patch(NEWSLETTER_SEND_PATH)
    def test_feedback_sent_flag_set_after_send(self, mock_send):
        self._add_to_email_group("Event Participants", "flag@test.com")

        send_event_feedback_request(self.event.name)

        self.assertEqual(frappe.db.get_value(EVENT, self.event.name, "feedback_sent"), 1)

    @patch(NEWSLETTER_SEND_PATH)
    def test_no_send_if_no_participants(self, mock_send):
        # Email groups exist but empty → total_subscribers = 0 → bail early
        send_event_feedback_request(self.event.name)

        mock_send.assert_not_called()
        self.assertFalse(frappe.db.exists(CAMPAIGN, {"reference_document": self.event.name}))
