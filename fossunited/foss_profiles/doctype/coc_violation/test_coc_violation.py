# Copyright (c) 2026, Frappe x FOSSUnited and Contributors
# See license.txt

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, today

from fossunited.doctype_ids import COC_VIOLATION
from fossunited.foss_profiles.doctype.coc_violation.coc_violation import (
    check_coc,
    find_violations,
    notify_team,
)
from fossunited.tests.factories import UserFactory

ENQUEUE_PATH = "fossunited.foss_profiles.doctype.coc_violation.coc_violation.frappe.enqueue"


def make_violation(**fields):
    return frappe.get_doc(
        {
            "doctype": COC_VIOLATION,
            "full_name": "Test Person",
            "violation_date": today(),
            "reason": "Test",
            "status": "Block",
            **fields,
        }
    ).insert()


class TestCoCViolation(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")

    def tearDown(self):
        frappe.db.rollback()

    def test_rejects_invalid_regex(self):
        with self.assertRaises(frappe.ValidationError):
            make_violation(emails="/[unclosed/")

    def test_rejects_entry_with_nothing_to_match(self):
        with self.assertRaises(frappe.ValidationError):
            make_violation(emails="# only a note")

    def test_matches_gmail_alias(self):
        violation = make_violation(emails="other@example.com, john.doe@gmail.com")
        matches = find_violations(["JohnDoe+fossunited@googlemail.com"])
        self.assertEqual([m.name for m in matches], [violation.name])
        self.assertEqual(matches[0].matched_email, "johndoe+fossunited@googlemail.com")
        self.assertEqual(matches[0].matched_by, "john.doe@gmail.com (listed email)")

    def test_matches_regex_with_comma(self):
        violation = make_violation(emails=r"/^spam\d{1,3}@example\.com$/")
        matches = find_violations(["spam42@example.com"])
        self.assertEqual([m.name for m in matches], [violation.name])
        self.assertEqual(matches[0].matched_by, r"/^spam\d{1,3}@example\.com$/ (regex)")
        self.assertEqual(find_violations(["spam1234@example.com"]), [])

    def test_matches_linked_user(self):
        user = UserFactory.create()
        violation = make_violation(users=[{"user": user.name}])
        matches = find_violations([user.name])
        self.assertEqual([m.name for m in matches], [violation.name])
        self.assertEqual(matches[0].matched_by, f"{user.name} (linked user)")

    def test_ignores_expired_violation(self):
        make_violation(
            emails="old@example.com",
            violation_date=add_days(today(), -30),
            valid_till=add_days(today(), -1),
        )
        self.assertEqual(find_violations(["old@example.com"]), [])

    @patch(ENQUEUE_PATH)
    def test_block_throws_and_alerts(self, mock_enqueue):
        make_violation(emails="blocked@example.com")
        with self.assertRaises(frappe.ValidationError):
            check_coc(["blocked@example.com"], "RSVP for Test Event")
        mock_enqueue.assert_called_once()

    @patch(ENQUEUE_PATH)
    def test_warn_alerts_without_throwing(self, mock_enqueue):
        make_violation(emails="warned@example.com", status="Warn")
        check_coc(["warned@example.com"], "RSVP for Test Event")
        mock_enqueue.assert_called_once()

    def test_notify_team_logs_attempt_on_violation(self):
        violation = make_violation(emails="logged@example.com")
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
