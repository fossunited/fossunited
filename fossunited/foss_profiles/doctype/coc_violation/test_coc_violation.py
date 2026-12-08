# Copyright (c) 2026, Frappe x FOSSUnited and Contributors
# See license.txt

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, today

from fossunited.doctype_ids import COC_VIOLATION, PROPOSAL, RSVP_RESPONSE
from fossunited.foss_profiles.doctype.coc_violation.coc_violation import (
    check_coc,
    find_violations,
    notify_team,
)
from fossunited.tests.factories import CoCViolationFactory, UserFactory

ENQUEUE_PATH = "fossunited.foss_profiles.doctype.coc_violation.coc_violation.frappe.enqueue"
SENDMAIL_PATH = "fossunited.foss_profiles.doctype.coc_violation.coc_violation.frappe.sendmail"


class TestCoCViolation(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")

    def tearDown(self):
        frappe.db.rollback()

    def test_rejects_invalid_regex(self):
        with self.assertRaises(frappe.ValidationError):
            CoCViolationFactory.create(emails="/[unclosed/")

    def test_rejects_entry_with_nothing_to_match(self):
        with self.assertRaises(frappe.ValidationError):
            CoCViolationFactory.create(emails="# only a note")

    def test_rejects_applies_to_outside_the_allowed_forms(self):
        with self.assertRaises(frappe.ValidationError):
            CoCViolationFactory.create(
                emails="scoped@example.com", applies_to=[{"document_type": "User"}]
            )

    def test_matches_gmail_alias(self):
        violation = CoCViolationFactory.create(emails="other@example.com, john.doe@gmail.com")
        matches = find_violations(["JohnDoe+fossunited@googlemail.com"])
        self.assertEqual([m.name for m in matches], [violation.name])
        self.assertEqual(matches[0].matched_email, "johndoe+fossunited@googlemail.com")
        self.assertEqual(matches[0].matched_by, "john.doe@gmail.com (listed email)")

    def test_matches_regex_with_comma(self):
        violation = CoCViolationFactory.create(emails=r"/^spam\d{1,3}@example\.com$/")
        matches = find_violations(["spam42@example.com"])
        self.assertEqual([m.name for m in matches], [violation.name])
        self.assertEqual(matches[0].matched_by, r"/^spam\d{1,3}@example\.com$/ (regex)")
        self.assertEqual(find_violations(["spam1234@example.com"]), [])

    def test_matches_linked_user(self):
        user = UserFactory.create()
        violation = CoCViolationFactory.create(users=[{"user": user.name}])
        matches = find_violations([user.name])
        self.assertEqual([m.name for m in matches], [violation.name])
        self.assertEqual(matches[0].matched_by, f"{user.name} (linked user)")

    def test_ignores_expired_violation(self):
        CoCViolationFactory.create(
            emails="old@example.com",
            violation_date=add_days(today(), -30),
            valid_till=add_days(today(), -1),
        )
        self.assertEqual(find_violations(["old@example.com"]), [])

    @patch(ENQUEUE_PATH)
    def test_block_throws_and_alerts(self, mock_enqueue):
        CoCViolationFactory.create(emails="blocked@example.com")
        with self.assertRaises(frappe.ValidationError):
            check_coc(["blocked@example.com"], "RSVP for Test Event", scope=RSVP_RESPONSE)
        mock_enqueue.assert_called_once()

    @patch(ENQUEUE_PATH)
    def test_warn_alerts_and_reminds_without_throwing(self, mock_enqueue):
        CoCViolationFactory.create(emails="warned@example.com", status="Warn")
        frappe.local.message_log = []
        check_coc(["warned@example.com"], "RSVP for Test Event", scope=RSVP_RESPONSE)
        mock_enqueue.assert_called_once()
        self.assertIn("Code of Conduct reminder", str(frappe.local.message_log))

    @patch(ENQUEUE_PATH)
    def test_warn_without_reminder_still_alerts(self, mock_enqueue):
        CoCViolationFactory.create(emails="warned@example.com", status="Warn")
        frappe.local.message_log = []
        check_coc(
            ["warned@example.com"], "Ticket transfer", scope=RSVP_RESPONSE, remind_user=False
        )
        mock_enqueue.assert_called_once()
        self.assertEqual(frappe.local.message_log, [])

    def test_notify_team_logs_attempt_on_violation(self):
        violation = CoCViolationFactory.create(emails="logged@example.com")
        notify_team(
            violation.name,
            "RSVP for Test Event",
            "logged@example.com",
            "logged@example.com (listed email)",
        )
        comment = frappe.db.get_value(
            "Comment",
            {"reference_doctype": COC_VIOLATION, "reference_name": str(violation.name)},
            "content",
        )
        self.assertIn("Email used: logged@example.com", comment)

    @patch(SENDMAIL_PATH)
    def test_notify_team_emails_once_a_day_but_logs_every_attempt(self, mock_sendmail):
        violation = CoCViolationFactory.create(emails="spam@example.com")
        frappe.cache.delete_value(f"coc_alert_email:{violation.name}")

        for _attempt in range(3):
            notify_team(
                violation.name,
                "RSVP for Test Event",
                "spam@example.com",
                "spam@example.com (listed email)",
            )

        self.assertEqual(mock_sendmail.call_count, 1)
        self.assertEqual(
            frappe.db.count(
                "Comment",
                {"reference_doctype": COC_VIOLATION, "reference_name": str(violation.name)},
            ),
            3,
        )

    @patch(SENDMAIL_PATH, side_effect=frappe.OutgoingEmailError("mail queue down"))
    def test_failed_alert_frees_the_daily_email_slot(self, mock_sendmail):
        violation = CoCViolationFactory.create(emails="spam@example.com")
        email_sent_key = frappe.cache.make_key(f"coc_alert_email:{violation.name}")
        frappe.cache.delete(email_sent_key)

        with self.assertRaises(frappe.OutgoingEmailError):
            notify_team(
                violation.name,
                "RSVP for Test Event",
                "spam@example.com",
                "spam@example.com (listed email)",
            )
        frappe.db.rollback()

        self.assertFalse(frappe.cache.exists(email_sent_key))

    @patch(ENQUEUE_PATH)
    def test_block_scoped_to_cfp_allows_rsvp_but_still_alerts(self, mock_enqueue):
        CoCViolationFactory.create(
            emails="scoped@example.com", applies_to=[{"document_type": PROPOSAL}]
        )
        frappe.local.message_log = []

        check_coc(["scoped@example.com"], "RSVP for Test Event", scope=RSVP_RESPONSE)

        mock_enqueue.assert_called_once()
        self.assertEqual(frappe.local.message_log, [])

    @patch(ENQUEUE_PATH)
    def test_block_scoped_to_cfp_blocks_cfp(self, mock_enqueue):
        CoCViolationFactory.create(
            emails="scoped@example.com", applies_to=[{"document_type": PROPOSAL}]
        )
        with self.assertRaises(frappe.ValidationError):
            check_coc(["scoped@example.com"], "CFP for Test Event", scope=PROPOSAL)
        mock_enqueue.assert_called_once()

    @patch(ENQUEUE_PATH)
    def test_block_with_empty_applies_to_blocks_every_scope(self, mock_enqueue):
        CoCViolationFactory.create(emails="universal@example.com")
        with self.assertRaises(frappe.ValidationError):
            check_coc(["universal@example.com"], "CFP for Test Event", scope=PROPOSAL)
        mock_enqueue.assert_called_once()

    @patch(ENQUEUE_PATH)
    def test_warn_reminds_regardless_of_applies_to(self, mock_enqueue):
        CoCViolationFactory.create(
            emails="warned-scoped@example.com",
            status="Warn",
            applies_to=[{"document_type": PROPOSAL}],
        )
        frappe.local.message_log = []

        check_coc(["warned-scoped@example.com"], "RSVP for Test Event", scope=RSVP_RESPONSE)

        mock_enqueue.assert_called_once()
        self.assertIn("Code of Conduct reminder", str(frappe.local.message_log))
