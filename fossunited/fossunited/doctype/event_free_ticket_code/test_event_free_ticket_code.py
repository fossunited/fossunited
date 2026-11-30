# Copyright (c) 2025, Frappe x FOSSUnited and Contributors
# See license.txt

from unittest.mock import patch

import frappe
from faker import Faker
from frappe.tests.utils import FrappeTestCase

from fossunited.doctype_ids import CHAPTER, COC_VIOLATION, EVENT, FREE_TICKET_CODE
from fossunited.tests.factories import (
    CoCViolationFactory,
    FOSSChapterEventFactory,
    FOSSChapterFactory,
    FreeTicketCodeFactory,
)

fake = Faker()

ENQUEUE_PATH = "fossunited.foss_profiles.doctype.coc_violation.coc_violation.frappe.enqueue"
NOTIFY_TEAM = "fossunited.foss_profiles.doctype.coc_violation.coc_violation.notify_team"


def coc_alerts(mock_enqueue):
    return [c for c in mock_enqueue.call_args_list if c.args and c.args[0] == NOTIFY_TEAM]


class TestEventFreeTicketCodeController(FrappeTestCase):
    def setUp(self):
        self.chapter = FOSSChapterFactory.create()
        self.event = FOSSChapterEventFactory.create("with_paid_tickets", chapter=self.chapter.name)
        self.coc_violations = []

    def tearDown(self):
        frappe.set_user("Administrator")
        # tearDown commits below, so CoC entries must be deleted here, not in addCleanup.
        for name in self.coc_violations:
            frappe.delete_doc(COC_VIOLATION, name, force=True, ignore_permissions=True)
        frappe.db.delete(FREE_TICKET_CODE, {"event": self.event.name})
        frappe.delete_doc(EVENT, self.event.name, force=True)
        frappe.delete_doc(CHAPTER, self.chapter.name, force=True)
        frappe.db.commit()  # nosemgrep: frappe-manual-commit — tearDown needs commit to flush deletes before next test

    def _coc_violation(self, **fields):
        violation = CoCViolationFactory.create(**fields)
        self.coc_violations.append(violation.name)
        return violation

    @patch(ENQUEUE_PATH)
    def test_coc_blocked_mapped_email_cannot_get_coupon(self, mock_enqueue):
        self._coc_violation(emails="blocked@example.com")

        with self.assertRaises(frappe.ValidationError):
            FreeTicketCodeFactory.create(event=self.event.name, mapped_email="blocked@example.com")

        self.assertFalse(
            frappe.db.exists(
                FREE_TICKET_CODE, {"event": self.event.name, "mapped_email": "blocked@example.com"}
            )
        )
        self.assertEqual(len(coc_alerts(mock_enqueue)), 1)

    @patch(ENQUEUE_PATH)
    def test_coc_warned_mapped_email_still_gets_coupon(self, mock_enqueue):
        self._coc_violation(emails="warned@example.com", status="Warn")

        coupon = FreeTicketCodeFactory.create(
            event=self.event.name, mapped_email="warned@example.com"
        )

        self.assertTrue(frappe.db.exists(FREE_TICKET_CODE, coupon.name))
        self.assertEqual(len(coc_alerts(mock_enqueue)), 1)

    def test_create_coupon_with_required_fields(self):
        coupon = FreeTicketCodeFactory.create(event=self.event.name)

        # Exists in DB and normalized defaults applied
        self.assertTrue(frappe.db.exists(FREE_TICKET_CODE, coupon.name))
        coupon.reload()
        self.assertEqual(int(coupon.max_count), 10)
        # Controller normalizes used_count to 0 on insert
        self.assertEqual(int(coupon.used_count or 0), 0)
        self.assertEqual(int(coupon.is_used or 0), 0)

    def test_defaults_and_normalization(self):
        # Create without passing used_count/is_used explicitly
        coupon = FreeTicketCodeFactory.create(event=self.event.name)
        coupon.reload()
        # After insert the before_insert/validate hooks should normalize
        self.assertEqual(int(coupon.used_count), 0)
        self.assertEqual(int(coupon.is_used), 0)

    def test_invalid_mapped_email_throws_error(self):
        with self.assertRaises(frappe.ValidationError):
            FreeTicketCodeFactory.create(event=self.event.name, mapped_email="not-an-email")

    def test_topping_up_an_exhausted_coupon_clears_is_used(self):
        coupon = FreeTicketCodeFactory.create(event=self.event.name, max_count=2, used_count=2)
        frappe.db.set_value(FREE_TICKET_CODE, coupon.name, "is_used", 1)
        coupon.reload()
        self.assertEqual(int(coupon.is_used), 1)

        coupon.max_count = 5
        coupon.save()

        self.assertEqual(int(coupon.is_used), 0)

    def test_lowering_max_count_below_used_count_sets_is_used(self):
        coupon = FreeTicketCodeFactory.create(event=self.event.name, max_count=5, used_count=3)
        self.assertEqual(int(coupon.is_used), 0)

        coupon.max_count = 2
        coupon.save()

        self.assertEqual(int(coupon.is_used), 1)

    def test_coupon_blocked_for_non_paid_event(self):
        free_event = FOSSChapterEventFactory.create(chapter=self.chapter.name)
        with self.assertRaises(frappe.ValidationError):
            FreeTicketCodeFactory.create(event=free_event.name)
        frappe.delete_doc(EVENT, free_event.name, force=True)

    def test_coupon_blocked_for_past_event(self):
        past_event = FOSSChapterEventFactory.create(
            "with_paid_tickets",
            chapter=self.chapter.name,
            event_start_date=frappe.utils.add_days(frappe.utils.now_datetime(), -2),
            event_end_date=frappe.utils.add_days(frappe.utils.now_datetime(), -1),
        )
        with self.assertRaises(frappe.ValidationError):
            FreeTicketCodeFactory.create(event=past_event.name)
        frappe.delete_doc(EVENT, past_event.name, force=True)
