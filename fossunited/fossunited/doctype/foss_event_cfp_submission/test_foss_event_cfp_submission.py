from typing import ClassVar
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_to_date, now_datetime

from fossunited.doctype_ids import COC_VIOLATION, EVENT, EVENT_CFP, PROPOSAL
from fossunited.tests.factories import (
    CoCViolationFactory,
    FOSSChapterEventFactory,
    FOSSChapterFactory,
    FOSSEventCFPFactory,
    FOSSEventCFPSubmissionFactory,
    UserFactory,
)

CoreTeam = "test1@example.com"
Reviewer = "test2@example.com"
Submitter = "test4@example.com"

ENQUEUE_PATH = "fossunited.foss_profiles.doctype.coc_violation.coc_violation.frappe.enqueue"
NOTIFY_TEAM = "fossunited.foss_profiles.doctype.coc_violation.coc_violation.notify_team"


def coc_alerts(mock_enqueue):
    return [c for c in mock_enqueue.call_args_list if c.args and c.args[0] == NOTIFY_TEAM]


def speaker(email):
    return {
        "full_name": "Test Speaker",
        "email": email,
        "designation": "Engineer",
        "organization": "Test Org",
        "bio": "Test bio",
    }


class TestFOSSEventCFPSubmission(FrappeTestCase):
    def setUp(self):
        self.chapter = FOSSChapterFactory.create("with_members", members=[CoreTeam])
        self.event = FOSSChapterEventFactory.create(chapter=self.chapter.name)
        self.cfp = FOSSEventCFPFactory.create(event=self.event.name)
        self.submission = FOSSEventCFPSubmissionFactory.create(
            linked_cfp=self.cfp.name,
            event=self.event.name,
            submitted_by=CoreTeam,
        )
        self._added_cfp_reviewer = not frappe.db.exists(
            "Has Role", {"role": "CFP Reviewer", "parent": Reviewer}
        )
        if self._added_cfp_reviewer:
            frappe.get_doc("User", Reviewer).add_roles("CFP Reviewer")

    def tearDown(self):
        frappe.set_user("Administrator")
        for name in frappe.get_all(PROPOSAL, {"event": self.event.name}, pluck="name"):
            frappe.delete_doc(PROPOSAL, name, force=True)
        self.cfp.delete(force=True)
        self.event.delete(force=True)
        self.chapter.delete(force=True)
        if self._added_cfp_reviewer:
            frappe.get_doc("User", Reviewer).remove_roles("CFP Reviewer")

    # --- helpers ---

    def _email_group_has(self, reference, email, group_type):
        group = frappe.db.get_value(
            "Email Group",
            {"reference_document": reference, "group_type": group_type},
        )
        return bool(frappe.db.exists("Email Group Member", {"email": email, "email_group": group}))

    def _add_review(self, reviewer, to_approve="Yes", remarks=""):
        self.submission.append(
            "reviews",
            {
                "reviewer": reviewer,
                "email": reviewer,
                "to_approve": to_approve,
                "remarks": remarks,
            },
        )
        self.submission.save()
        self.submission.reload()

    # --- deadline auto-close tests ---

    def test_submit_past_deadline_throws(self):
        past_cfp = FOSSEventCFPFactory.create(
            event=self.event.name,
            deadline=add_to_date(now_datetime(), days=-1),
            status="Live",
        )
        frappe.set_user(CoreTeam)
        with self.assertRaises(frappe.PermissionError):
            FOSSEventCFPSubmissionFactory.create(
                linked_cfp=past_cfp.name,
                event=self.event.name,
                submitted_by=CoreTeam,
            )
        # submit path rejects but does not write; status flips only on the next read
        self.assertEqual(frappe.db.get_value(EVENT_CFP, past_cfp.name, "status"), "Live")
        past_cfp.delete(force=True)

    # --- CoC violation tests ---

    def _coc_violation(self, **fields):
        # This class does not roll back between tests, so remove the entry after each one.
        violation = CoCViolationFactory.create(**fields)
        self.addCleanup(
            frappe.delete_doc, COC_VIOLATION, violation.name, force=True, ignore_permissions=True
        )
        return violation

    @patch(ENQUEUE_PATH)
    def test_coc_blocked_co_speaker_cannot_submit(self, mock_enqueue):
        self._coc_violation(emails="blocked@example.com")

        with self.assertRaises(frappe.ValidationError):
            FOSSEventCFPSubmissionFactory.create(
                linked_cfp=self.cfp.name,
                event=self.event.name,
                speakers=[speaker("clean@example.com"), speaker("blocked@example.com")],
            )

        self.assertFalse(
            frappe.db.exists("CFP Submission Speaker", {"email": "blocked@example.com"})
        )
        self.assertEqual(len(coc_alerts(mock_enqueue)), 1)

    @patch(ENQUEUE_PATH)
    def test_coc_warned_speaker_can_submit(self, mock_enqueue):
        self._coc_violation(emails="warned@example.com", status="Warn")

        submission = FOSSEventCFPSubmissionFactory.create(
            linked_cfp=self.cfp.name,
            event=self.event.name,
            speakers=[speaker("warned@example.com")],
        )

        self.assertTrue(frappe.db.exists(PROPOSAL, submission.name))
        self.assertEqual(len(coc_alerts(mock_enqueue)), 1)

    @patch(ENQUEUE_PATH)
    def test_coc_blocked_account_cannot_submit_with_other_speakers(self, mock_enqueue):
        live_cfp = FOSSEventCFPFactory.create(
            event=self.event.name,
            deadline=add_to_date(now_datetime(), days=1),
            status="Live",
        )
        self.addCleanup(live_cfp.delete, force=True)
        self._coc_violation(users=[{"user": Submitter}])

        frappe.set_user(Submitter)
        with self.assertRaises(frappe.ValidationError):
            FOSSEventCFPSubmissionFactory.create(
                linked_cfp=live_cfp.name,
                event=self.event.name,
                submitted_by=Submitter,
                speakers=[speaker("clean@example.com")],
            )

        self.assertEqual(len(coc_alerts(mock_enqueue)), 1)

    @patch(ENQUEUE_PATH)
    def test_coc_blocked_speaker_cannot_be_added_on_edit(self, mock_enqueue):
        self._coc_violation(emails="blocked@example.com")

        self.submission.append("speakers", speaker("blocked@example.com"))
        with self.assertRaises(frappe.ValidationError):
            self.submission.save()

        self.assertEqual(len(coc_alerts(mock_enqueue)), 1)

    @patch(ENQUEUE_PATH)
    def test_coc_edit_without_new_speakers_skips_check(self, mock_enqueue):
        existing_email = self.submission.speakers[0].email
        self._coc_violation(emails=existing_email)

        self.submission.talk_title = "Edited title"
        self.submission.save()

        self.assertEqual(coc_alerts(mock_enqueue), [])

    # --- permission tests ---

    def test_owner_can_edit_l1_field(self):
        frappe.set_user(Submitter)
        sub = FOSSEventCFPSubmissionFactory.create(
            linked_cfp=self.cfp.name,
            event=self.event.name,
            submitted_by=Submitter,
        )
        sub.talk_title = "Updated Title"
        sub.save()
        sub.reload()
        self.assertEqual(sub.talk_title, "Updated Title")
        sub.delete(force=True, ignore_permissions=True)

    def test_owner_cannot_change_status(self):
        # status at L3 — "All" has no L3 write
        frappe.set_user(Submitter)
        sub = FOSSEventCFPSubmissionFactory.create(
            linked_cfp=self.cfp.name,
            event=self.event.name,
            submitted_by=Submitter,
        )
        sub.status = "Approved"
        sub.save()
        sub.reload()
        self.assertNotEqual(sub.status, "Approved")
        sub.delete(force=True, ignore_permissions=True)

    # --- proposer edit-lock tests ---

    def _closed_submission(self, **cfp_overrides):
        """A submission whose CFP is closed to proposer edits, owned by Submitter."""
        cfp = FOSSEventCFPFactory.create(event=self.event.name, **cfp_overrides)
        sub = FOSSEventCFPSubmissionFactory.create(
            linked_cfp=cfp.name,
            event=self.event.name,
            submitted_by=Submitter,
        )
        return cfp, sub

    # (allow_cfp_edit, status, deadline_days_from_now) -> window closed, save must raise
    BLOCKED_CASES: ClassVar = [
        (0, "Closed", 3),  # switch off, status closed
        (0, "Live", -1),  # switch off, past deadline
    ]

    def test_proposer_edit_blocked_when_window_closed(self):
        for allow_cfp_edit, status, deadline_days in self.BLOCKED_CASES:
            with self.subTest(allow_cfp_edit=allow_cfp_edit, status=status):
                frappe.set_user("Administrator")
                _, sub = self._closed_submission(
                    allow_cfp_edit=allow_cfp_edit,
                    status=status,
                    deadline=add_to_date(now_datetime(), days=deadline_days),
                )
                frappe.set_user(Submitter)
                sub.talk_title = "Edited after lock"
                with self.assertRaises(frappe.PermissionError):
                    sub.save()

    # (allow_cfp_edit, status, deadline_days_from_now) -> window open, save must succeed
    OPEN_CASES: ClassVar = [
        (1, "Closed", 3),  # switch on overrides closed status
        (1, "Live", 3),  # naturally open window
    ]

    def test_proposer_edit_allowed_when_window_open(self):
        for allow_cfp_edit, status, deadline_days in self.OPEN_CASES:
            with self.subTest(allow_cfp_edit=allow_cfp_edit, status=status):
                frappe.set_user("Administrator")
                _, sub = self._closed_submission(
                    allow_cfp_edit=allow_cfp_edit,
                    status=status,
                    deadline=add_to_date(now_datetime(), days=deadline_days),
                )
                frappe.set_user(Submitter)
                sub.talk_title = "Edited within window"
                sub.save()  # must not raise
                sub.reload()
                self.assertEqual(sub.talk_title, "Edited within window")

    def test_proposer_can_withdraw_after_close(self):
        _, sub = self._closed_submission(allow_cfp_edit=0, status="Closed")
        frappe.set_user(Submitter)
        sub.is_withdrawn = 1
        sub.save()  # withdraw is not a content change -> allowed
        sub.reload()
        self.assertEqual(sub.status, "Withdrawn")

    def test_reviewer_can_review_after_close(self):
        _, sub = self._closed_submission(
            allow_cfp_edit=0,
            status="Live",
            deadline=add_to_date(now_datetime(), days=-1),
        )
        frappe.set_user(Reviewer)
        sub.append("reviews", {"reviewer": Reviewer, "email": Reviewer, "to_approve": "Yes"})
        sub.save()  # no content change -> allowed
        sub.reload()
        self.assertEqual(len(sub.reviews), 1)

    def test_reviewer_review_after_close_with_unsanitised_description(self):
        # Regression: a stored description that is not sanitise-stable (legacy row)
        # must not trip the edit lock when a reviewer saves the parent on a closed
        # CFP. validate() sanitises talk_description before before_save, so the
        # naive before/after compare would otherwise see a phantom content change.
        _, sub = self._closed_submission(
            allow_cfp_edit=0,
            status="Live",
            deadline=add_to_date(now_datetime(), days=-1),
        )
        frappe.db.set_value(
            PROPOSAL,
            sub.name,
            "talk_description",
            '<p onclick="x()">Hi</p><script>bad()</script>',
            update_modified=False,
        )
        frappe.set_user(Reviewer)
        sub = frappe.get_doc(PROPOSAL, sub.name)
        sub.append("reviews", {"reviewer": Reviewer, "email": Reviewer, "to_approve": "Yes"})
        sub.save()  # must not raise despite the dirty stored description
        sub.reload()
        self.assertEqual(len(sub.reviews), 1)

    def test_system_manager_can_edit_after_close(self):
        _, sub = self._closed_submission(allow_cfp_edit=0, status="Closed")
        frappe.set_user("Administrator")
        sub.talk_title = "Edited by admin"
        sub.save()  # System Manager bypass
        sub.reload()
        self.assertEqual(sub.talk_title, "Edited by admin")

    def test_owner_cannot_write_reviews(self):
        # reviews at L2 — "All" has no L2 write
        frappe.set_user(Submitter)
        sub = FOSSEventCFPSubmissionFactory.create(
            linked_cfp=self.cfp.name,
            event=self.event.name,
            submitted_by=Submitter,
        )
        sub.append("reviews", {"reviewer": Submitter, "email": Submitter, "to_approve": "Yes"})
        sub.save()
        sub.reload()
        self.assertEqual(len(sub.reviews), 0)
        sub.delete(force=True, ignore_permissions=True)

    def test_chapter_team_member_can_read_l1_fields(self):
        frappe.set_user(CoreTeam)
        doc = frappe.get_doc(PROPOSAL, self.submission.name)
        self.assertIsNotNone(doc.talk_title)

    def test_chapter_team_member_l1_write_allowed_server_side_frappe_bug(self):
        # Frappe bug: get_permlevel_access() ignores if_owner at permlevel 1+, so the
        # FOSS Website User role (if_owner) grants CTM effective L1 write server-side.
        # Desk UI enforces read-only via JS. Test documents the known incorrect behaviour.
        # TODO: remove/flip once upstream Frappe fixes if_owner permlevel enforcement.
        frappe.set_user(CoreTeam)
        self.submission.talk_title = "CTM Attempted Edit"
        self.submission.save()
        self.submission.reload()
        self.assertEqual(self.submission.talk_title, "CTM Attempted Edit")

    def test_chapter_team_member_can_change_status(self):
        frappe.set_user(CoreTeam)
        self.submission.status = "Approved"
        self.submission.save()
        self.submission.reload()
        self.assertEqual(self.submission.status, "Approved")

    def test_reviewer_can_add_own_review(self):
        frappe.set_user(Reviewer)
        self.submission.append(
            "reviews",
            {
                "reviewer": Reviewer,
                "email": Reviewer,
                "to_approve": "Yes",
                "remarks": "LGTM",
            },
        )
        self.submission.save()
        self.submission.reload()
        self.assertEqual(len(self.submission.reviews), 1)

    def test_reviewer_cannot_add_review_for_other(self):
        frappe.set_user(Reviewer)
        self.submission.append(
            "reviews",
            {"reviewer": Reviewer, "email": "other@example.com", "to_approve": "Yes"},
        )
        with self.assertRaises(frappe.PermissionError):
            self.submission.save()
        self.submission = frappe.get_doc(PROPOSAL, self.submission.name)
        self.assertEqual(len(self.submission.reviews), 0)

    def test_reviewer_cannot_add_duplicate_review(self):
        frappe.set_user(Reviewer)
        self.submission.append(
            "reviews", {"reviewer": Reviewer, "email": Reviewer, "to_approve": "Yes"}
        )
        self.submission.append(
            "reviews", {"reviewer": Reviewer, "email": Reviewer, "to_approve": "No"}
        )
        with self.assertRaises(frappe.PermissionError):
            self.submission.save()
        self.submission = frappe.get_doc(PROPOSAL, self.submission.name)
        self.assertEqual(len(self.submission.reviews), 0)

    # --- controller tests ---

    def test_withdrawal_sets_status(self):
        frappe.set_user(CoreTeam)
        self.submission.is_withdrawn = 1
        self.submission.save()
        self.assertEqual(self.submission.status, "Withdrawn")

    def test_un_withdrawal_reverts_status(self):
        frappe.set_user(CoreTeam)
        self.submission.is_withdrawn = 1
        self.submission.save()
        self.submission.is_withdrawn = 0
        self.submission.save()
        self.assertEqual(self.submission.status, "Review Pending")

    def test_review_scores_calculated(self):
        frappe.set_user("Administrator")
        for verdict in ["Yes", "Yes", "No", "Maybe"]:
            self.submission.append(
                "reviews",
                {"reviewer": CoreTeam, "email": CoreTeam, "to_approve": verdict},
            )
        self.submission.save()
        scores = self.submission.get_review_scores()
        self.assertEqual(scores["positive"], 2)
        self.assertEqual(scores["negative"], 1)
        self.assertEqual(scores["unsure"], 1)

    def test_score_fields_updated_on_save(self):
        frappe.set_user(CoreTeam)
        self._add_review(CoreTeam, "Yes")
        self.assertGreater(int(self.submission.positive_reviews or 0), 0)

    def test_approved_adds_to_accepted_email_group(self):
        frappe.set_user(CoreTeam)
        self.submission.status = "Approved"
        self.submission.save()
        self.assertGreater(len(self.submission.speakers), 0)
        for speaker in self.submission.speakers:
            self.assertTrue(
                self._email_group_has(self.event.name, speaker.email, "Accepted Proposers")
            )

    def test_rejected_adds_to_rejected_email_group(self):
        frappe.set_user(CoreTeam)
        self.submission.status = "Rejected"
        self.submission.save()
        self.assertGreater(len(self.submission.speakers), 0)
        for speaker in self.submission.speakers:
            self.assertTrue(
                self._email_group_has(self.event.name, speaker.email, "Rejected Proposers")
            )

    def _set_status(self, proposal, *statuses):
        frappe.set_user(CoreTeam)
        for status in statuses:
            proposal.status = status
            proposal.save()

    def _status_groups(self, email):
        groups = ("Accepted Proposers", "Rejected Proposers")
        return {g for g in groups if self._email_group_has(self.event.name, email, g)}

    def _proposal_sharing_speaker(self):
        speaker = self.submission.speakers[0]
        return FOSSEventCFPSubmissionFactory.create(
            linked_cfp=self.cfp.name,
            event=self.event.name,
            submitted_by=CoreTeam,
            speakers=[
                {
                    "full_name": speaker.full_name,
                    "email": speaker.email,
                    "designation": speaker.designation,
                }
            ],
        )

    def test_approved_to_rejected_moves_email_group(self):
        self._set_status(self.submission, "Approved", "Rejected")
        email = self.submission.speakers[0].email
        self.assertEqual(self._status_groups(email), {"Rejected Proposers"})

    def test_approved_to_screening_leaves_accepted_group(self):
        self._set_status(self.submission, "Approved", "Screening")
        self.assertEqual(self._status_groups(self.submission.speakers[0].email), set())

    def test_withdrawing_approved_leaves_accepted_group(self):
        self._set_status(self.submission, "Approved")
        self.submission.is_withdrawn = 1
        self.submission.save()
        self.assertEqual(self._status_groups(self.submission.speakers[0].email), set())

    def test_accepted_wins_when_other_proposal_rejected(self):
        other = self._proposal_sharing_speaker()
        self._set_status(other, "Approved")
        self._set_status(self.submission, "Rejected")
        email = self.submission.speakers[0].email
        self.assertEqual(self._status_groups(email), {"Accepted Proposers"})

    def test_approving_moves_speaker_out_of_rejected(self):
        other = self._proposal_sharing_speaker()
        self._set_status(other, "Rejected")
        self._set_status(self.submission, "Approved")
        email = self.submission.speakers[0].email
        self.assertEqual(self._status_groups(email), {"Accepted Proposers"})

    def test_withdrawal_of_approved_sends_email(self):
        frappe.set_user(CoreTeam)
        self.submission.status = "Approved"
        self.submission.save()
        frappe.db.delete(
            "Email Queue",
            {"reference_doctype": PROPOSAL, "reference_name": self.submission.name},
        )
        self.submission.is_withdrawn = 1
        self.submission.save()
        self.assertTrue(
            frappe.db.exists(
                "Email Queue",
                {"reference_doctype": PROPOSAL, "reference_name": self.submission.name},
            )
        )

    def test_insert_to_closed_cfp_throws(self):
        self.cfp.status = "Closed"
        self.cfp.save()
        try:
            frappe.set_user(CoreTeam)
            with self.assertRaises(frappe.PermissionError):
                FOSSEventCFPSubmissionFactory.create(
                    linked_cfp=self.cfp.name,
                    event=self.event.name,
                    submitted_by=CoreTeam,
                )
        finally:
            self.cfp.status = "Live"
            self.cfp.save()

    def test_invited_talk_blocked_for_website_user(self):
        frappe.set_user("test_website_user@example.com")
        with self.assertRaises(frappe.PermissionError):
            self.submission.session_type = "Invited Talk"
            self.submission.save()


class TestCFPHasPermission(FrappeTestCase):
    """CTM chapter-scoped has_permission checks."""

    def setUp(self):
        self.ctm = UserFactory.create("with_foss_website_user_role")
        frappe.get_doc("User", self.ctm.name).add_roles("Chapter Team Member")

        self.reviewer = UserFactory.create("with_foss_website_user_role")
        frappe.get_doc("User", self.reviewer.name).add_roles("CFP Reviewer")

        self.chapter_a = FOSSChapterFactory.create("with_members", members=[self.ctm.name])
        self.chapter_b = FOSSChapterFactory.create()

        self.event_a = FOSSChapterEventFactory.create(chapter=self.chapter_a.name)
        self.cfp_a = FOSSEventCFPFactory.create(event=self.event_a.name)
        self.sub_a = FOSSEventCFPSubmissionFactory.create(
            linked_cfp=self.cfp_a.name, event=self.event_a.name, submitted_by=Submitter
        )

        self.event_b = FOSSChapterEventFactory.create(chapter=self.chapter_b.name)
        self.cfp_b = FOSSEventCFPFactory.create(event=self.event_b.name)
        self.sub_b = FOSSEventCFPSubmissionFactory.create(
            linked_cfp=self.cfp_b.name, event=self.event_b.name, submitted_by=Submitter
        )

    def tearDown(self):
        frappe.set_user("Administrator")
        for name in [self.sub_a.name, self.sub_b.name]:
            frappe.delete_doc(PROPOSAL, name, force=True)
        for cfp in [self.cfp_a, self.cfp_b]:
            cfp.delete(force=True)
        for event_name in [self.event_a.name, self.event_b.name]:
            frappe.delete_doc(EVENT, event_name, force=True)
        self.chapter_a.delete(force=True)
        self.chapter_b.delete(force=True)
        frappe.get_doc("User", self.ctm.name).remove_roles("Chapter Team Member")
        frappe.get_doc("User", self.reviewer.name).remove_roles("CFP Reviewer")

    def test_submitter_can_read(self):
        doc = frappe.get_doc(PROPOSAL, self.sub_a.name)
        self.assertTrue(doc.has_permission("read", user=Submitter))

    def test_ctm_same_chapter_can_read(self):
        doc = frappe.get_doc(PROPOSAL, self.sub_a.name)
        self.assertTrue(doc.has_permission("read", user=self.ctm.name))

    def test_ctm_other_chapter_denied(self):
        doc = frappe.get_doc(PROPOSAL, self.sub_b.name)
        self.assertFalse(doc.has_permission("read", user=self.ctm.name))

    def test_cfp_reviewer_can_read_any(self):
        doc = frappe.get_doc(PROPOSAL, self.sub_b.name)
        self.assertTrue(doc.has_permission("read", user=self.reviewer.name))
