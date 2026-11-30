from unittest.mock import MagicMock, patch

import frappe
from faker import Faker
from frappe.tests.utils import FrappeTestCase

from fossunited.api.checkins import checkin_attendee
from fossunited.api.dashboard import create_razorpay_order
from fossunited.api.tickets import get_session_user_tickets
from fossunited.doctype_ids import (
    CHAPTER,
    COC_VIOLATION,
    EVENT,
    EVENT_TICKET,
    RAZORPAY_PAYMENT,
    TICKET_TIER,
)
from fossunited.tests.factories import (
    CoCViolationFactory,
    FOSSChapterEventFactory,
    FOSSChapterFactory,
    FOSSEventTicketFactory,
    RazorpayPaymentFactory,
    UserFactory,
)
from fossunited.tests.factories.razorpay_payment_factory import _make_attendee

fake = Faker()

ENQUEUE_PATH = "fossunited.foss_profiles.doctype.coc_violation.coc_violation.frappe.enqueue"
NOTIFY_TEAM = "fossunited.foss_profiles.doctype.coc_violation.coc_violation.notify_team"


def coc_alerts(mock_enqueue):
    return [c for c in mock_enqueue.call_args_list if c.args and c.args[0] == NOTIFY_TEAM]


class TestFOSSEventTicket(FrappeTestCase):
    def setUp(self):
        self.team_member_user = UserFactory.create("with_foss_website_user_role")
        self.chapter = FOSSChapterFactory.create(
            "with_members", members=[self.team_member_user.name]
        )
        self.event = FOSSChapterEventFactory.create(
            "with_paid_tickets",
            chapter=self.chapter.name,
            tiers=[{"enabled": 1, "title": "Test", "price": 100, "maximum_tickets": 3}],
        )

    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.delete_doc(EVENT, self.event.name, force=True)
        frappe.delete_doc(CHAPTER, self.chapter.name, force=True)

    def test_checkin(self):
        # Given that a ticket is created for an event
        ticket = FOSSEventTicketFactory.create(event=self.event.name)

        # There should be no check-ins for that event
        self.assertFalse(ticket.check_ins)

        # Set the user as a chapter member
        frappe.set_user(self.team_member_user.name)

        # When the user checks in the attendee
        checkin_attendee(self.event.name, ticket.as_dict())

        # Then the check-in data should be saved
        ticket.reload()
        self.assertTrue(ticket.check_ins)

        # When the user tries to check-in the attendee again on the same day
        # Then the user should not be able to check-in the attendee again
        with self.assertRaises(frappe.ValidationError):
            checkin_attendee(self.event.name, ticket.as_dict())

    def test_checkin_as_non_chapter_member(self):
        # Given that a ticket is created for an event
        ticket = FOSSEventTicketFactory.create(event=self.event.name)

        self.assertFalse(ticket.check_ins)

        # Set the user as a non-member
        non_member = UserFactory.create()
        frappe.set_user(non_member.name)

        # When the user checks in the attendee
        # Then the user should not have permission to check-in the attendee
        with self.assertRaises(frappe.PermissionError):
            checkin_attendee(self.event.name, ticket.as_dict())

    def test_create_when_tickets_closed(self):
        # Given a paid event with ticket status as "Closed"
        self.event.tickets_status = "Closed"
        self.event.save()
        # When a ticket is created for this event
        # Then an error must be thrown
        with self.assertRaises(frappe.PermissionError):
            FOSSEventTicketFactory.create(event=self.event.name)

    def test_ticket_creation(self):
        # Given an event
        # When the tickets_status is Live
        self.event.tickets_status = "Live"
        self.event.save()

        # Then a ticket for this event should be created without any problem
        ticket = FOSSEventTicketFactory.create(event=self.event.name)
        ticket.delete(force=True)

    def test_ticket_tier_closing(self):
        # Given an event with a ticket tier
        tier = self.event.tiers[0]

        # Make sure this tier is enabled
        self.assertTrue(tier.enabled)

        # make sure there are 0 tickets of this tier to start with
        self.assertEqual(
            frappe.db.count(
                EVENT_TICKET,
                {
                    "event": self.event.name,
                    "tier": tier.title,
                },
            ),
            0,
        )

        # When maximum number of tickets are created of this tier type
        tickets = []
        for _ in range(tier.maximum_tickets):
            ticket = FOSSEventTicketFactory.create(
                event=self.event.name,
                tier=tier.title,
            )
            tickets.append(ticket)

        self.event.reload()

        # Then the tier should be disabled
        tier = self.event.tiers[0]
        self.assertEqual(tier.enabled, 0)

        for ticket in tickets:
            ticket.delete(force=1)

    def test_add_to_email_group(self):
        # Given an Event with tickets "Live"
        self.event.tickets_status = "Live"
        self.event.save()

        attendee_email = "test4@example.com"
        # When a ticket is created with attendee's email
        ticket = FOSSEventTicketFactory.create(event=self.event.name, email=attendee_email)
        ticket.subscribe_chapter_mailing = 1
        ticket.save()
        # Then the email should be added to an email group linked to event for participants
        email_group = frappe.db.get_value(
            "Email Group",
            {
                "reference_document": self.event.name,
                "document_type": EVENT,
                "group_type": "Event Participants",
            },
        )

        self.assertTrue(
            frappe.db.exists(
                "Email Group Member",
                {"email": attendee_email, "email_group": email_group},
            )
        )
        ticket.delete(force=True)

    def test_remove_from_email_group_on_unsubscribe(self):
        attendee_email = "test4@example.com"

        # Given: Ticket created with subscription ON
        ticket = FOSSEventTicketFactory.create(event=self.event.name, email=attendee_email)
        ticket.subscribe_chapter_mailing = 1
        ticket.save()

        email_group_id = frappe.db.get_value(
            "Email Group",
            {
                "reference_document": self.event.name,
                "document_type": EVENT,
                "group_type": "Event Participants",
            },
            "name",
        )

        self.assertTrue(
            frappe.db.exists(
                "Email Group Member",
                {"email": attendee_email, "email_group": email_group_id},
            )
        )

        # Verify initial membership in Chapter Event Participants group
        chapter_group_id = frappe.db.get_value(
            "Email Group",
            {
                "reference_document": self.chapter.name,
                "document_type": CHAPTER,
                "group_type": "Chapter Event Participants",
            },
            "name",
        )
        self.assertTrue(
            frappe.db.exists(
                "Email Group Member",
                {"email": attendee_email, "email_group": chapter_group_id},
            )
        )

        # When: Ticket is updated to unsubscribe
        ticket.subscribe_chapter_mailing = 0
        ticket.save()

        # Then: Email should be removed from email group
        self.assertFalse(
            frappe.db.exists(
                "Email Group Member",
                {"email": attendee_email, "email_group": email_group_id},
            )
        )

        # Also verify removal from Chapter Event Participants group
        self.assertFalse(
            frappe.db.exists(
                "Email Group Member",
                {"email": attendee_email, "email_group": chapter_group_id},
            )
        )

        ticket.delete(force=True)

    def test_resub_from_email_group(self):
        attendee_email = "test4@example.com"

        # Insert with default subscription
        ticket = FOSSEventTicketFactory.create(event=self.event.name, email=attendee_email)

        ticket.subscribe_chapter_mailing = 0
        ticket.handle_add_to_email_group()
        ticket.save()

        email_group_id = frappe.db.get_value(
            "Email Group",
            {
                "reference_document": self.event.name,
                "document_type": EVENT,
                "group_type": "Event Participants",
            },
            "name",
        )

        self.assertFalse(
            frappe.db.exists(
                "Email Group Member",
                {"email": attendee_email, "email_group": email_group_id},
            )
        )
        ticket.subscribe_chapter_mailing = 1
        ticket.save()
        self.assertTrue(
            frappe.db.exists(
                "Email Group Member",
                {"email": attendee_email, "email_group": email_group_id},
            )
        )

        ticket.delete(force=True)


class TestFOSSEventTicketTshirt(FrappeTestCase):
    def setUp(self):
        self.chapter = FOSSChapterFactory.create()
        self.event = FOSSChapterEventFactory.create(
            "with_paid_tickets",
            chapter=self.chapter.name,
            tiers=[
                {
                    "enabled": 1,
                    "title": "Premium",
                    "price": 500,
                    "maximum_tickets": 10,
                    "tshirt_included": 1,
                },
                {"enabled": 1, "title": "Standard", "price": 100, "maximum_tickets": 10},
            ],
            paid_tshirts_available=1,
            t_shirt_price=200,
        )
        tiers = frappe.get_all(
            TICKET_TIER, {"parent": self.event.name, "parenttype": EVENT}, ["name", "title"]
        )
        self.tier_premium = next(t for t in tiers if t.title == "Premium")
        self.tier_standard = next(t for t in tiers if t.title == "Standard")

    def tearDown(self):
        frappe.set_user("Administrator")
        for ticket in frappe.get_all(EVENT_TICKET, {"event": self.event.name}):
            frappe.delete_doc(EVENT_TICKET, ticket.name, force=True)
        frappe.delete_doc(EVENT, self.event.name, force=True)
        frappe.delete_doc(CHAPTER, self.chapter.name, force=True)

    def test_no_tshirt_nulls_tshirt_size(self):
        # Attendee sends wants_tshirt=0 with a stale tshirt_size — backend must null it
        attendee = _make_attendee(
            ticket_type=self.tier_standard.name, wants_tshirt=0, tshirt_size="XL"
        )
        payment = RazorpayPaymentFactory.create(
            "with_multi_tier",
            event=self.event.name,
            tier_counts={self.tier_standard.name: 1},
            attendees=[attendee],
        )
        payment.status = "Captured"
        payment.save()

        ticket = frappe.get_doc(EVENT_TICKET, {"razorpay_payment": payment.name})
        self.assertEqual(ticket.wants_tshirt, 0)
        self.assertFalse(ticket.tshirt_size)

    def test_included_tier_forces_wants_tshirt_on_ticket(self):
        # Tier has tshirt_included=1 — backend forces wants_tshirt=1 even if frontend sends 0
        attendee = _make_attendee(
            ticket_type=self.tier_premium.name, wants_tshirt=0, tshirt_size="M"
        )
        payment = RazorpayPaymentFactory.create(
            "with_multi_tier",
            event=self.event.name,
            tier_counts={self.tier_premium.name: 1},
            attendees=[attendee],
        )
        payment.status = "Captured"
        payment.save()

        ticket = frappe.get_doc(EVENT_TICKET, {"razorpay_payment": payment.name})
        self.assertEqual(ticket.wants_tshirt, 1)
        self.assertEqual(ticket.tshirt_size, "M")

    def test_paid_tshirt_addon_records_size_on_ticket(self):
        # Attendee opts into paid tshirt addon — size must be recorded on ticket
        attendee = _make_attendee(
            ticket_type=self.tier_standard.name, wants_tshirt=1, tshirt_size="L"
        )
        payment = RazorpayPaymentFactory.create(
            "with_multi_tier",
            event=self.event.name,
            tier_counts={self.tier_standard.name: 1},
            attendees=[attendee],
        )
        payment.status = "Captured"
        payment.save()

        ticket = frappe.get_doc(EVENT_TICKET, {"razorpay_payment": payment.name})
        self.assertEqual(ticket.wants_tshirt, 1)
        self.assertEqual(ticket.tshirt_size, "L")


class TestGetSessionUserTickets(FrappeTestCase):
    """
    Covers the "My Tickets" ownership-matching logic in
    fossunited.api.tickets.get_session_user_tickets / _ticket_belongs_to_user:
    a ticket matches by attendee email always, or - only when it was never
    transferred away - by whoever bought it (owner or Razorpay payment
    email). `is_attendee` on the response tells the frontend which case it
    was, so "My Tickets" can label tickets bought for someone else.
    """

    def setUp(self):
        self.chapter = FOSSChapterFactory.create()
        self.event = FOSSChapterEventFactory.create("with_paid_tickets", chapter=self.chapter.name)

    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.delete_doc(EVENT, self.event.name, force=True)
        frappe.delete_doc(CHAPTER, self.chapter.name, force=True)

    def test_email_match_is_marked_as_attendee(self):
        my_email = fake.email()
        FOSSEventTicketFactory.create(event=self.event.name, email=my_email)

        frappe.set_user(my_email)
        tickets = get_session_user_tickets()
        frappe.set_user("Administrator")

        self.assertEqual(len(tickets), 1)
        self.assertTrue(tickets[0].is_attendee)

    def test_buyer_only_match_is_marked_as_not_attendee(self):
        """Bought for someone else: the ticket's `owner` (Frappe's own
        creator field) is forced to the buyer, but `email` stays the
        attendee's - matches via owner, not email."""
        buyer_email = fake.email()
        ticket = FOSSEventTicketFactory.create(event=self.event.name, email=fake.email())
        frappe.db.set_value(EVENT_TICKET, ticket.name, "owner", buyer_email)

        frappe.set_user(buyer_email)
        tickets = get_session_user_tickets()
        frappe.set_user("Administrator")

        self.assertEqual(len(tickets), 1)
        self.assertFalse(tickets[0].is_attendee)

    def test_transferred_ticket_no_longer_shows_for_original_buyer(self):
        """Once a ticket moves on via transfer, the buyer's owner-match no
        longer applies - only the new attendee's email match does."""
        buyer_email = fake.email()
        ticket = FOSSEventTicketFactory.create(event=self.event.name, email=fake.email())
        frappe.db.set_value(EVENT_TICKET, ticket.name, "owner", buyer_email)
        frappe.db.set_value(EVENT_TICKET, ticket.name, "is_transfer_ticket", 1)

        frappe.set_user(buyer_email)
        tickets = get_session_user_tickets()
        frappe.set_user("Administrator")

        self.assertEqual(tickets, [])


class TestTicketOrderCoC(FrappeTestCase):
    def setUp(self):
        self.chapter = FOSSChapterFactory.create()
        self.event = FOSSChapterEventFactory.create(
            "with_paid_tickets",
            chapter=self.chapter.name,
            tiers=[{"enabled": 1, "title": "Test", "price": 100, "maximum_tickets": 10}],
        )
        self.tier = frappe.get_value(TICKET_TIER, {"parent": self.event.name, "parenttype": EVENT})
        self.razorpay = MagicMock()
        self.razorpay.order.create.return_value = {"id": "order_test"}
        self.razorpay.auth = ["rzp_test_key", "secret"]

    def tearDown(self):
        frappe.set_user("Administrator")
        for payment in frappe.get_all(RAZORPAY_PAYMENT, {"document_name": self.event.name}):
            frappe.delete_doc(RAZORPAY_PAYMENT, payment.name, force=True)
        frappe.delete_doc(EVENT, self.event.name, force=True)
        frappe.delete_doc(CHAPTER, self.chapter.name, force=True)

    def _coc_violation(self, **fields):
        # This class does not roll back between tests, so remove the entry after each one.
        violation = CoCViolationFactory.create(**fields)
        self.addCleanup(
            frappe.delete_doc, COC_VIOLATION, violation.name, force=True, ignore_permissions=True
        )
        return violation

    def _order(self, buyer_email, attendee_emails):
        attendees = [
            _make_attendee(email=email, ticket_type=self.tier) for email in attendee_emails
        ]
        with patch("fossunited.api.dashboard.get_razorpay_client", return_value=self.razorpay):
            return create_razorpay_order(
                checkout_info={"amount": 100 * len(attendees), "email": buyer_email},
                meta_data={
                    "event": self.event.name,
                    "tier_counts": {self.tier: len(attendees)},
                    "attendees": attendees,
                    "num_seats": len(attendees),
                },
                ref_doctype=EVENT,
                ref_docname=self.event.name,
            )

    @patch(ENQUEUE_PATH)
    def test_blocked_attendee_never_reaches_razorpay(self, mock_enqueue):
        self._coc_violation(emails="blocked@example.com")

        with self.assertRaises(frappe.ValidationError):
            self._order("buyer@example.com", ["clean@example.com", "blocked@example.com"])

        self.razorpay.order.create.assert_not_called()
        self.assertFalse(frappe.db.exists(RAZORPAY_PAYMENT, {"document_name": self.event.name}))
        self.assertEqual(len(coc_alerts(mock_enqueue)), 1)

    @patch(ENQUEUE_PATH)
    def test_blocked_buyer_never_reaches_razorpay(self, mock_enqueue):
        self._coc_violation(emails="blocked@example.com")

        with self.assertRaises(frappe.ValidationError):
            self._order("blocked@example.com", ["clean@example.com"])

        self.razorpay.order.create.assert_not_called()
        self.assertEqual(len(coc_alerts(mock_enqueue)), 1)

    @patch(ENQUEUE_PATH)
    def test_warned_attendee_can_order(self, mock_enqueue):
        self._coc_violation(emails="warned@example.com", status="Warn")

        result = self._order("buyer@example.com", ["warned@example.com"])

        self.assertEqual(result["order_id"], "order_test")
        self.assertEqual(len(coc_alerts(mock_enqueue)), 1)
